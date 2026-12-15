"""Unified user-owned financial activity feed."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.api.dependencies import SessionDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.financial_profiles.models import BalanceSnapshot, FinancialRecord
from app.modules.payments.models import PaymentOrder
from app.modules.savings.models import SavingsContribution
from app.shared.pagination import Limit, Offset, Page

router = APIRouter(prefix="/activity", tags=["activity"])


class ActivityItem(BaseModel):
    event_id: UUID
    event_type: str
    description: str
    amount: str | None
    currency: str
    status: str
    timestamp: datetime
    related_reference: str | None


@router.get("", response_model=Page[ActivityItem])
async def activity(
    principal: PrincipalDep,
    session: SessionDep,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ActivityItem]:
    rows: list[ActivityItem] = []

    payments = await session.scalars(
        select(PaymentOrder).where(PaymentOrder.user_id == principal.user.id)
    )
    for order in payments:
        rows.append(
            ActivityItem(
                event_id=order.id,
                event_type="PAYMENT",
                description=order.description,
                amount=str(order.amount),
                currency=order.currency,
                status=order.status,
                timestamp=order.updated_at,
                related_reference=order.provider_reference or order.customer_reference,
            )
        )

    contributions = await session.scalars(
        select(SavingsContribution).where(SavingsContribution.user_id == principal.user.id)
    )
    for contribution in contributions:
        if contribution.voided_at:
            status = "VOIDED"
        elif contribution.evidence == "PAYMENT_CONFIRMED":
            status = "PAYMENT_CONFIRMED"
        else:
            status = "USER_REPORTED"
        rows.append(
            ActivityItem(
                event_id=contribution.id,
                event_type="SAVINGS_CONTRIBUTION",
                description="Savings contribution",
                amount=str(contribution.amount),
                currency="NGN",
                status=status,
                timestamp=contribution.created_at,
                related_reference=contribution.payment_reference,
            )
        )

    records = await session.scalars(
        select(FinancialRecord).where(FinancialRecord.user_id == principal.user.id)
    )
    for record in records:
        rows.append(
            ActivityItem(
                event_id=record.id,
                event_type=f"FINANCIAL_{record.kind.upper()}",
                description=record.name,
                amount=str(record.amount),
                currency=record.currency,
                status=record.verification_status,
                timestamp=record.confirmed_at,
                related_reference=None,
            )
        )

    balances = await session.scalars(
        select(BalanceSnapshot).where(BalanceSnapshot.user_id == principal.user.id)
    )
    for balance in balances:
        rows.append(
            ActivityItem(
                event_id=balance.id,
                event_type="BALANCE_SNAPSHOT",
                description="User-reported balance snapshot",
                amount=str(balance.amount),
                currency="NGN",
                status=balance.verification_status,
                timestamp=balance.created_at,
                related_reference=None,
            )
        )

    rows.sort(key=lambda item: item.timestamp, reverse=True)
    total = len(rows)
    return Page(items=rows[offset : offset + limit], total=total, limit=limit, offset=offset)
