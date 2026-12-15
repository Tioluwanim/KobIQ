from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.financial_profiles import service as profile_service
from app.modules.financial_profiles.domain import Kind
from app.modules.financial_profiles.models import (
    FinancialRecord,
)
from app.modules.payments.models import PaymentOrder
from app.modules.savings.models import SavingsContribution, SavingsPlan


@dataclass(frozen=True)
class FinancialContext:
    user_id: UUID
    as_of: datetime
    records: list[dict[str, Any]]
    balance: dict[str, Any] | None
    preferences: dict[str, Any]
    savings: dict[str, Any]
    payments: dict[str, Any]
    data_quality: dict[str, Any]


async def load_financial_context(session: AsyncSession, user_id: UUID) -> FinancialContext:
    now = datetime.now(UTC)
    record_rows = list(
        await session.scalars(
            select(FinancialRecord)
            .where(FinancialRecord.user_id == user_id)
            .order_by(FinancialRecord.start_date.desc(), FinancialRecord.id)
        )
    )
    records = []
    stale_count = 0
    estimated_count = 0
    for r in record_rows:
        status = profile_service.effective_status(r)
        stale = status == "NEEDS_UPDATE"
        estimated = status == "ESTIMATED"
        stale_count += 1 if stale else 0
        estimated_count += 1 if estimated else 0
        records.append(
            {
                "id": str(r.id),
                "kind": r.kind,
                "name": r.name,
                "category": r.category,
                "amount": str(r.amount),
                "currency": r.currency,
                "frequency": r.frequency,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat() if r.end_date else None,
                "source": r.source,
                "verification_status": status,
                "confirmed_at": r.confirmed_at.isoformat() if r.confirmed_at else None,
            }
        )

    balance_row = await profile_service.latest_balance(session, user_id)
    balance = None
    balance_age_days = None
    if balance_row:
        balance_age_days = (profile_service.lagos_today() - balance_row.as_of).days
        balance = {
            "amount": str(balance_row.amount),
            "currency": "NGN",
            "as_of": balance_row.as_of.isoformat(),
            "source": balance_row.source,
            "verification_status": balance_row.verification_status,
            "age_days": balance_age_days,
        }

    prefs = await profile_service.get_preferences(session, user_id)
    preferences = {
        "minimum_buffer": str(prefs.minimum_buffer) if prefs.minimum_buffer is not None else None,
        "declared_none": [k.value for k in prefs.declared_none],
    }

    plan_count = (
        await session.scalar(
            select(func.count()).select_from(SavingsPlan).where(SavingsPlan.user_id == user_id)
        )
        or 0
    )
    contrib_count = (
        await session.scalar(
            select(func.count())
            .select_from(SavingsContribution)
            .where(
                SavingsContribution.user_id == user_id,
                SavingsContribution.voided_at.is_(None),
            )
        )
        or 0
    )
    confirmed_contrib_total = (
        await session.scalar(
            select(func.coalesce(func.sum(SavingsContribution.amount), 0)).where(
                SavingsContribution.user_id == user_id,
                SavingsContribution.evidence == "PAYMENT_CONFIRMED",
                SavingsContribution.voided_at.is_(None),
            )
        )
        or 0
    )
    savings = {
        "plan_count": int(plan_count),
        "contribution_count": int(contrib_count),
        "confirmed_contribution_total": str(confirmed_contrib_total),
        "currency": "NGN",
    }

    pay_count = (
        await session.scalar(
            select(func.count()).select_from(PaymentOrder).where(PaymentOrder.user_id == user_id)
        )
        or 0
    )
    succeeded_count = (
        await session.scalar(
            select(func.count())
            .select_from(PaymentOrder)
            .where(PaymentOrder.user_id == user_id, PaymentOrder.status == "SUCCEEDED")
        )
        or 0
    )
    payments = {
        "order_count": int(pay_count),
        "succeeded_count": int(succeeded_count),
        "provider": "novac",
    }

    missing = []
    by_kind = {k.value: False for k in Kind}
    for r in record_rows:
        by_kind[r.kind] = True
    for k in Kind:
        if not by_kind[k.value] and k not in prefs.declared_none:
            missing.append(k.value)
    if balance_row is None:
        missing.append("balance")

    data_quality = {
        "record_count": len(records),
        "stale_record_count": stale_count,
        "estimated_record_count": estimated_count,
        "balance_present": balance_row is not None,
        "balance_age_days": balance_age_days,
        "missing_core_inputs": missing,
        "has_any_data": bool(records or balance_row or plan_count or pay_count),
    }
    return FinancialContext(
        user_id=user_id,
        as_of=now,
        records=records,
        balance=balance,
        preferences=preferences,
        savings=savings,
        payments=payments,
        data_quality=data_quality,
    )
