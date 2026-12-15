"""Deterministic Personal Financial Digital Twin snapshot.

The snapshot is derived from existing KobIQ records and deterministic engine
calculations. No LLM and no external side effects.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.financial_profiles import service as profile_service
from app.modules.financial_profiles.domain import Kind
from app.modules.intelligence import engine
from app.modules.intelligence.context.financial_context import load_financial_context
from app.modules.intelligence.provenance.evidence import (
    ClaimStatus,
    ConfidenceLevel,
    Evidence,
    SourceKind,
    SourceRef,
    TrustLevel,
    confidence_from_freshness,
)
from app.modules.intelligence.twin.behaviour.model import recurring_signals

MODEL_VERSION = "twin-deterministic-v1"
ENGINE_VERSION = "finance-engine-v1"


def _money(value: Decimal | None) -> str | None:
    return None if value is None else str(value)


def _source_ref(source_id: str, kind: SourceKind, label: str, trust: TrustLevel) -> SourceRef:
    return SourceRef(source_id=source_id, kind=kind, label=label, trust=trust)


async def build_twin_snapshot(session: AsyncSession, user_id: UUID) -> dict[str, Any]:
    ctx = await load_financial_context(session, user_id)
    today = profile_service.lagos_today()
    entries = await profile_service.entries_for(session, user_id)
    prefs = await profile_service.get_preferences(session, user_id)
    declared = frozenset(prefs.declared_none)

    month = today.month
    year = today.year
    summary = engine.month_summary(entries, year, month, declared, today)
    breakdown = engine.spending_breakdown(entries, summary.first_day, summary.last_day)
    upcoming = engine.upcoming_commitments(entries, today, today + timedelta(days=30))
    upcoming_total = engine.total(
        entries,
        Kind.COMMITMENT,
        today,
        today + timedelta(days=30),
        Kind.COMMITMENT in declared,
        today,
    )

    balance_age = ctx.data_quality.get("balance_age_days")
    balance_stale = balance_age is not None and balance_age > 30
    balance_partial = balance_age is not None and balance_age > 7
    balance_conf = confidence_from_freshness(
        has_data=ctx.balance is not None, stale=balance_stale, partial=balance_partial
    )

    has_records = ctx.data_quality["record_count"] > 0
    record_conf = confidence_from_freshness(
        has_data=has_records,
        stale=ctx.data_quality["stale_record_count"] > 0
        and ctx.data_quality["stale_record_count"] == ctx.data_quality["record_count"],
        partial=ctx.data_quality["stale_record_count"] > 0
        or ctx.data_quality["estimated_record_count"] > 0,
    )

    evidence = [
        Evidence(
            claim="User-reported financial records were used for deterministic calculations.",
            status=ClaimStatus.USER_REPORTED if has_records else ClaimStatus.UNKNOWN,
            confidence=record_conf,
            sources=(
                _source_ref(
                    "user.financial_records",
                    SourceKind.USER,
                    "KobIQ financial records",
                    TrustLevel.AUTHORITATIVE,
                ),
            ),
            notes=(
                f"record_count={ctx.data_quality['record_count']}",
                f"stale_record_count={ctx.data_quality['stale_record_count']}",
                f"estimated_record_count={ctx.data_quality['estimated_record_count']}",
            ),
        ).as_dict(),
        Evidence(
            claim=(
                "Latest user balance snapshot (if present) is treated as "
                "reported cash/balance context."
            ),
            status=ClaimStatus.USER_REPORTED if ctx.balance else ClaimStatus.UNKNOWN,
            confidence=balance_conf,
            sources=(
                _source_ref(
                    "user.balance_snapshot",
                    SourceKind.USER,
                    "KobIQ balance snapshots",
                    TrustLevel.AUTHORITATIVE,
                ),
            ),
            notes=(
                "No balance snapshot recorded." if not ctx.balance else f"age_days={balance_age}",
            ),
        ).as_dict(),
        Evidence(
            claim=(
                "Confirmed KobIQ payment/savings records are platform-observed facts when present."
            ),
            status=ClaimStatus.OBSERVED
            if (ctx.payments["order_count"] > 0 or ctx.savings["plan_count"] > 0)
            else ClaimStatus.UNKNOWN,
            confidence=ConfidenceLevel.HIGH
            if (ctx.payments["order_count"] > 0 or ctx.savings["plan_count"] > 0)
            else ConfidenceLevel.UNKNOWN,
            sources=(
                _source_ref(
                    "platform.payments",
                    SourceKind.PLATFORM,
                    "KobIQ payments",
                    TrustLevel.AUTHORITATIVE,
                ),
                _source_ref(
                    "platform.savings",
                    SourceKind.PLATFORM,
                    "KobIQ savings",
                    TrustLevel.AUTHORITATIVE,
                ),
            ),
        ).as_dict(),
    ]

    # uncertainty/missingness
    missing = list(ctx.data_quality["missing_core_inputs"])
    assumptions = [
        "Calculations use only records available in KobIQ.",
        "Missing information is unknown, not zero (unless user declared none for a category).",
        "Estimated/outdated income is not relied on for affordability safety checks.",
        "Projections are not confirmed financial events.",
    ]

    snapshot = {
        "snapshot_version": 1,
        "model_version": MODEL_VERSION,
        "engine_version": ENGINE_VERSION,
        "user_id": str(user_id),
        "generated_at": ctx.as_of.isoformat(),
        "as_of_date": today.isoformat(),
        "financial_state": {
            "balance": ctx.balance,
            "monthly_summary": {
                "month": f"{year}-{month:02d}",
                "currency": "NGN",
                "income": {
                    "amount": _money(summary.income.amount),
                    "basis": summary.income.basis.value,
                    "includes_estimates": summary.income.includes_estimates,
                    "includes_outdated": summary.income.includes_outdated,
                },
                "expenses": {
                    "amount": _money(summary.expenses.amount),
                    "basis": summary.expenses.basis.value,
                    "includes_estimates": summary.expenses.includes_estimates,
                    "includes_outdated": summary.expenses.includes_outdated,
                },
                "commitments": {
                    "amount": _money(summary.commitments.amount),
                    "basis": summary.commitments.basis.value,
                    "includes_estimates": summary.commitments.includes_estimates,
                    "includes_outdated": summary.commitments.includes_outdated,
                },
                "net": _money(summary.net),
                "available_to_save": _money(summary.available_to_save),
                "missing": [k.value for k in summary.missing],
            },
            "spending_breakdown": [
                {"category": row.category, "amount": str(row.amount), "percent": str(row.percent)}
                for row in breakdown
            ],
            "upcoming_commitments": {
                "from_date": today.isoformat(),
                "to_date": (today + timedelta(days=30)).isoformat(),
                "total": _money(upcoming_total.amount),
                "basis": upcoming_total.basis.value,
                "items": [
                    {
                        "due": item.due.isoformat(),
                        "name": item.name,
                        "category": item.category,
                        "amount": str(item.amount),
                        "estimated": item.estimated,
                        "outdated": item.outdated,
                    }
                    for item in upcoming[:20]
                ],
                "count": len(upcoming),
            },
        },
        "behaviour": {
            "record_count": ctx.data_quality["record_count"],
            "category_count": len(breakdown),
            "has_recurring_signals": any(r["frequency"] != "one_off" for r in ctx.records),
            "signals": [
                {
                    "kind": signal.kind,
                    "category": signal.category,
                    "status": signal.status,
                    "evidence": signal.evidence,
                }
                for signal in recurring_signals(entries, today)
            ],
            "notes": [
                (
                    "Behavioural metrics are derived from categorized "
                    "records with deterministic rules."
                ),
            ],
        },
        "commitments_and_goals": {
            "savings": ctx.savings,
            "declared_none": [k.value for k in prefs.declared_none],
            "minimum_buffer": str(prefs.minimum_buffer)
            if prefs.minimum_buffer is not None
            else None,
        },
        "user_context": {
            "preferences": ctx.preferences,
            "profile_fields_available": {
                "income_records": any(r["kind"] == "income" for r in ctx.records),
                "expense_records": any(r["kind"] == "expense" for r in ctx.records),
                "commitment_records": any(r["kind"] == "commitment" for r in ctx.records),
                "balance_snapshot": ctx.balance is not None,
            },
        },
        "environmental_context": {
            "status": "not_connected",
            "signals": [],
            "bank_context": ctx.bank,
            "note": (
                "No external/news/community connectors configured. "
                "Twin uses user/platform data and optional connected-bank summaries when consented."
            ),
        },
        "uncertainty": {
            "missing_inputs": missing,
            "confidence": {
                "records": record_conf.value,
                "balance": balance_conf.value,
                "overall": (
                    ConfidenceLevel.UNKNOWN.value
                    if not ctx.data_quality["has_any_data"]
                    else ConfidenceLevel.LOW.value
                    if (balance_stale or not ctx.balance or missing)
                    else ConfidenceLevel.MODERATE.value
                    if (
                        ctx.data_quality["stale_record_count"] > 0
                        or ctx.data_quality["estimated_record_count"] > 0
                    )
                    else ConfidenceLevel.HIGH.value
                ),
            },
            "assumptions": assumptions,
        },
        "data_quality": ctx.data_quality,
        "provenance": {
            "sources_used": [
                {"source_id": "user.financial_records", "kind": "user"},
                {"source_id": "user.balance_snapshot", "kind": "user"},
                {
                    "source_id": "platform.payments",
                    "kind": "platform",
                    "used": ctx.payments["order_count"] > 0,
                },
                {
                    "source_id": "platform.savings",
                    "kind": "platform",
                    "used": ctx.savings["plan_count"] > 0,
                },
                {
                    "source_id": "bank.transactions",
                    "kind": "bank",
                    "used": bool(ctx.bank.get("connected")),
                    "reason": (
                        None
                        if ctx.bank.get("connected")
                        else "no consented connected bank data"
                    ),
                },
            ],
            "evidence": evidence,
        },
    }
    return snapshot
