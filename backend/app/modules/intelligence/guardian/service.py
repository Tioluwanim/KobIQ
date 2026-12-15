"""Guardian decision support.

Uses deterministic affordability engine + twin context. No money movement.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.financial_profiles import service as profile_service
from app.modules.financial_profiles.domain import Kind
from app.modules.intelligence import engine
from app.modules.intelligence.twin.state.model import build_twin_snapshot


def _guardian_verdict(result: engine.Affordability) -> str:
    if result.verdict is engine.Verdict.UNKNOWN:
        return "UNKNOWN"
    if result.verdict is engine.Verdict.AFFORDABLE:
        # PROCEED when affordable and no caution warnings; otherwise CAUTION.
        caution_flags = {
            "balance_is_old",
            "includes_estimated_costs",
            "some_records_need_updating",
            "better_if_unconfirmed_income_arrives",
        }
        return "CAUTION" if any(w in caution_flags for w in result.warnings) else "PROCEED"
    if result.verdict is engine.Verdict.TIGHT:
        return "CAUTION"
    return "PROTECT"


def _reasons(result: engine.Affordability) -> list[str]:
    reasons: list[str] = []
    if result.verdict is engine.Verdict.UNKNOWN:
        reasons.append(
            "Key financial information is missing, so affordability cannot be confirmed."
        )
    if result.verdict is engine.Verdict.NOT_AFFORDABLE:
        reasons.append("The projected balance goes below zero within the checked horizon.")
    if result.verdict is engine.Verdict.TIGHT:
        reasons.append("The purchase is possible on paper but leaves too little buffer for safety.")
    if result.verdict is engine.Verdict.AFFORDABLE:
        reasons.append("Projected balance stays within the safe range across the checked horizon.")
    for m in result.missing:
        reasons.append(f"Missing input: {m}.")
    for w in result.warnings:
        reasons.append(f"Warning: {w.replace('_', ' ')}.")
    return reasons


async def assess_purchase(
    session: AsyncSession,
    *,
    user_id: UUID,
    amount: Decimal,
    purchase_date: date | None = None,
    horizon_days: int = 30,
) -> dict[str, Any]:
    today = profile_service.lagos_today()
    when = purchase_date or today
    entries = await profile_service.entries_for(session, user_id)
    preferences = await profile_service.get_preferences(session, user_id)
    balance = await profile_service.latest_balance(session, user_id)

    result = engine.affordability(
        entries,
        balance=balance.amount if balance else None,
        balance_as_of=balance.as_of if balance else None,
        amount=amount,
        purchase_date=when,
        today=today,
        declared_none=frozenset(preferences.declared_none),
        buffer=preferences.minimum_buffer,
        horizon_days=horizon_days,
    )
    verdict = _guardian_verdict(result)

    # supporting context (commitments due soon) - deterministic
    upcoming = engine.upcoming_commitments(entries, when, when + timedelta(days=horizon_days))
    upcoming_total = engine.total(
        entries,
        Kind.COMMITMENT,
        when,
        when + timedelta(days=horizon_days),
        Kind.COMMITMENT in preferences.declared_none,
        today,
    )

    snapshot = await build_twin_snapshot(session, user_id)
    response = {
        "decision": verdict,
        "engine_verdict": result.verdict.value,
        "amount": str(amount),
        "currency": "NGN",
        "purchase_date": when.isoformat(),
        "checked_until": result.checked_until.isoformat(),
        "horizon_days_requested": horizon_days,
        "horizon_days_used": horizon_days,
        "projected": {
            "lowest_balance": None if result.lowest_balance is None else str(result.lowest_balance),
            "lowest_on": result.lowest_on.isoformat() if result.lowest_on else None,
            "buffer": None if result.buffer is None else str(result.buffer),
        },
        "upcoming_commitments": {
            "total": None if upcoming_total.amount is None else str(upcoming_total.amount),
            "basis": upcoming_total.basis.value,
            "count": len(upcoming),
            "items": [
                {
                    "due": i.due.isoformat(),
                    "name": i.name,
                    "category": i.category,
                    "amount": str(i.amount),
                    "estimated": i.estimated,
                    "outdated": i.outdated,
                }
                for i in upcoming[:10]
            ],
        },
        "missing_information": result.missing,
        "warnings": result.warnings,
        "reasons": _reasons(result),
        "assumptions": snapshot["uncertainty"]["assumptions"],
        "evidence": snapshot["provenance"]["evidence"],
        "data_quality": snapshot["data_quality"],
    }
    return response
