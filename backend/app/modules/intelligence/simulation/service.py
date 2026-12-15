"""Deterministic scenario simulation.

Simulations operate on an in-memory copy of entries and never persist changes.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.financial_profiles import service as profile_service
from app.modules.financial_profiles.domain import Frequency, Kind
from app.modules.intelligence import engine
from app.modules.intelligence.twin.state.model import build_twin_snapshot


def _parse_kind(value: str) -> Kind:
    return Kind(value)


def _parse_frequency(value: str) -> Frequency:
    return Frequency(value)


def _entry_from_change(change: dict[str, Any], default_start: date) -> engine.Entry:
    return engine.Entry(
        kind=_parse_kind(change["kind"]),
        name=str(change.get("name") or change["kind"]),
        category=str(change.get("category") or "simulation"),
        amount=Decimal(str(change["amount"])),
        frequency=_parse_frequency(change.get("frequency", "one_off")),
        start=date.fromisoformat(change["start_date"])
        if change.get("start_date")
        else default_start,
        end=date.fromisoformat(change["end_date"]) if change.get("end_date") else None,
        estimated=bool(change.get("estimated", False)),
        outdated=False,
    )


def _apply_changes(
    entries: list[engine.Entry], changes: list[dict[str, Any]], *, today: date
) -> tuple[list[engine.Entry], list[dict[str, Any]]]:
    out = list(entries)
    applied: list[dict[str, Any]] = []
    for change in changes:
        ctype = change.get("type")
        if ctype == "add_record":
            e = _entry_from_change(change, today)
            out.append(e)
            applied.append(
                {
                    "type": ctype,
                    "status": "applied",
                    "name": e.name,
                    "kind": e.kind.value,
                    "amount": str(e.amount),
                }
            )
        elif ctype == "remove_matching_records":
            name = str(change.get("name") or "").strip().lower()
            kind = change.get("kind")
            before = len(out)
            out = [
                e
                for e in out
                if not ((not name or e.name.lower() == name) and (not kind or e.kind.value == kind))
            ]
            applied.append(
                {
                    "type": ctype,
                    "status": "applied",
                    "removed": before - len(out),
                    "name": name or None,
                    "kind": kind,
                }
            )
        elif ctype == "scale_category_spend":
            category = str(change.get("category") or "").strip().lower()
            factor = Decimal(str(change.get("factor", "1")))
            if not category:
                applied.append({"type": ctype, "status": "rejected", "reason": "category required"})
                continue
            changed = 0
            new_out = []
            for e in out:
                if e.kind == Kind.EXPENSE and e.category.lower() == category:
                    new_out.append(replace(e, amount=(e.amount * factor).quantize(Decimal("0.01"))))
                    changed += 1
                else:
                    new_out.append(e)
            out = new_out
            applied.append(
                {
                    "type": ctype,
                    "status": "applied",
                    "category": category,
                    "factor": str(factor),
                    "records_changed": changed,
                }
            )
        elif ctype == "one_off_expense":
            e = engine.Entry(
                kind=Kind.EXPENSE,
                name=str(change.get("name") or "Simulated expense"),
                category=str(change.get("category") or "simulation"),
                amount=Decimal(str(change["amount"])),
                frequency=Frequency.ONE_OFF,
                start=date.fromisoformat(change["date"]) if change.get("date") else today,
            )
            out.append(e)
            applied.append(
                {
                    "type": ctype,
                    "status": "applied",
                    "name": e.name,
                    "amount": str(e.amount),
                    "date": e.start.isoformat(),
                }
            )
        elif ctype == "one_off_income":
            e = engine.Entry(
                kind=Kind.INCOME,
                name=str(change.get("name") or "Simulated income"),
                category=str(change.get("category") or "simulation"),
                amount=Decimal(str(change["amount"])),
                frequency=Frequency.ONE_OFF,
                start=date.fromisoformat(change["date"]) if change.get("date") else today,
                estimated=bool(change.get("estimated", False)),
            )
            out.append(e)
            applied.append(
                {
                    "type": ctype,
                    "status": "applied",
                    "name": e.name,
                    "amount": str(e.amount),
                    "date": e.start.isoformat(),
                    "estimated": e.estimated,
                }
            )
        else:
            applied.append(
                {"type": ctype, "status": "rejected", "reason": "unsupported_change_type"}
            )
    return out, applied


def _month_projection(
    entries: list[engine.Entry], *, today: date, declared: frozenset[Kind]
) -> dict[str, Any]:
    s = engine.month_summary(entries, today.year, today.month, declared, today)
    return {
        "month": f"{today.year}-{today.month:02d}",
        "income": None if s.income.amount is None else str(s.income.amount),
        "expenses": None if s.expenses.amount is None else str(s.expenses.amount),
        "commitments": None if s.commitments.amount is None else str(s.commitments.amount),
        "net": None if s.net is None else str(s.net),
        "available_to_save": None if s.available_to_save is None else str(s.available_to_save),
        "missing": [k.value for k in s.missing],
    }


async def run_simulation(
    session: AsyncSession,
    *,
    user_id: UUID,
    name: str,
    changes: list[dict[str, Any]],
    horizon_days: int = 30,
    purchase_amount: Decimal | None = None,
    purchase_date: date | None = None,
) -> dict[str, Any]:
    today = profile_service.lagos_today()
    base_entries = await profile_service.entries_for(session, user_id)
    prefs = await profile_service.get_preferences(session, user_id)
    declared = frozenset(prefs.declared_none)
    balance = await profile_service.latest_balance(session, user_id)

    sim_entries, applied = _apply_changes(base_entries, changes, today=today)
    baseline_month = _month_projection(base_entries, today=today, declared=declared)
    simulated_month = _month_projection(sim_entries, today=today, declared=declared)

    # affordability comparison context (optional)
    when = purchase_date or today
    base_aff = engine.affordability(
        base_entries,
        balance=balance.amount if balance else None,
        balance_as_of=balance.as_of if balance else None,
        amount=purchase_amount or Decimal("0"),
        purchase_date=when,
        today=today,
        declared_none=declared,
        buffer=prefs.minimum_buffer,
        horizon_days=horizon_days,
    )
    sim_aff = engine.affordability(
        sim_entries,
        balance=balance.amount if balance else None,
        balance_as_of=balance.as_of if balance else None,
        amount=purchase_amount or Decimal("0"),
        purchase_date=when,
        today=today,
        declared_none=declared,
        buffer=prefs.minimum_buffer,
        horizon_days=horizon_days,
    )

    def aff_view(r: engine.Affordability) -> dict[str, Any]:
        return {
            "verdict": r.verdict.value,
            "lowest_balance": None if r.lowest_balance is None else str(r.lowest_balance),
            "lowest_on": r.lowest_on.isoformat() if r.lowest_on else None,
            "missing": r.missing,
            "warnings": r.warnings,
        }

    def diff_num(a: str | None, b: str | None) -> str | None:
        if a is None or b is None:
            return None
        return str(Decimal(b) - Decimal(a))

    baseline_snap = await build_twin_snapshot(session, user_id)
    result = {
        "simulation_id": str(uuid4()),
        "name": name,
        "status": "completed",
        "created_at": baseline_snap["generated_at"],
        "horizon_days_requested": horizon_days,
        "horizon_days_used": horizon_days,
        "baseline": {
            "as_of_date": today.isoformat(),
            "monthly_projection": baseline_month,
            "affordability_context": aff_view(base_aff),
        },
        "scenario": {
            "changes_requested": changes,
            "changes_applied": applied,
        },
        "simulated": {
            "monthly_projection": simulated_month,
            "affordability_context": aff_view(sim_aff),
        },
        "comparison": {
            "monthly_net_delta": diff_num(baseline_month["net"], simulated_month["net"]),
            "monthly_available_to_save_delta": diff_num(
                baseline_month["available_to_save"], simulated_month["available_to_save"]
            ),
            "lowest_balance_delta": diff_num(
                None if base_aff.lowest_balance is None else str(base_aff.lowest_balance),
                None if sim_aff.lowest_balance is None else str(sim_aff.lowest_balance),
            ),
            "verdict_changed": base_aff.verdict.value != sim_aff.verdict.value,
        },
        "assumptions": baseline_snap["uncertainty"]["assumptions"]
        + [
            "Simulation uses an in-memory copy of records and does not modify real records.",
            "Unsupported change types are rejected and reported.",
        ],
        "uncertainty": baseline_snap["uncertainty"],
        "evidence": baseline_snap["provenance"]["evidence"],
        "notes": [
            "No real financial records were modified.",
            "No payments were initiated.",
        ],
    }
    return result
