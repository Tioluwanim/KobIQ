"""One owner-scoped timeline, not an additive bank ledger."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import String, case, cast, func, literal, or_, select, union_all

from app.api.dependencies import SessionDep
from app.modules.auth.dependencies import PrincipalDep
from app.modules.bank_connections.models import BankAccount, BankConnection
from app.modules.bank_connections.models import BankTransaction as Tx
from app.modules.financial_profiles.models import BalanceSnapshot as Balance
from app.modules.financial_profiles.models import FinancialRecord as Record
from app.modules.payments.models import PaymentOrder as Order
from app.modules.savings.models import SavingsContribution as Saving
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
    source: str
    direction: str | None
    bank_observed: bool


def timeline(owner: UUID):
    # Never match on narration, date or amount alone. A shared reference is
    # corroboration only; it cannot change the verification state of an order.
    match = (
        (Order.user_id == owner)
        & (Order.provider_reference == Tx.raw_metadata["reference"].astext)
        & (Order.amount == Tx.amount)
        & (Order.currency == Tx.currency)
        & (Tx.direction == "DEBIT")
        & (Order.status == "SUCCEEDED")
    )
    bank = (
        select(Tx)
        .join(BankAccount, BankAccount.id == Tx.bank_account_id)
        .join(BankConnection, BankConnection.id == BankAccount.connection_id)
        .where(
            BankConnection.user_id == owner,
            BankConnection.status == "CONNECTED",
            BankConnection.consent_status == "GRANTED",
        )
    )
    observed = (
        bank.with_only_columns(Tx.id, maintain_column_froms=True)
        .where(match)
        .correlate(Order)
        .exists()
    )
    matched = select(Order.id).where(match).correlate(Tx).exists()
    payments = select(
        Order.id.label("event_id"),
        literal("PAYMENT").label("event_type"),
        Order.description,
        Order.amount,
        Order.currency,
        Order.status,
        Order.updated_at.label("timestamp"),
        func.coalesce(Order.provider_reference, Order.customer_reference).label(
            "related_reference"
        ),
        literal("NOVAC").label("source"),
        case((Order.status == "SUCCEEDED", "DEBIT")).label("direction"),
        observed.label("bank_observed"),
    ).where(Order.user_id == owner)
    imports = bank.with_only_columns(
        Tx.id,
        literal("BANK_TRANSACTION"),
        func.coalesce(Tx.narration, "Bank transaction"),
        Tx.amount,
        Tx.currency,
        literal("IMPORTED"),
        Tx.transaction_at,
        Tx.provider_transaction_id,
        literal("MONO"),
        Tx.direction,
        literal(False),
        maintain_column_froms=True,
    ).where(~matched)
    savings = select(
        Saving.id,
        literal("SAVINGS_CONTRIBUTION"),
        literal("Savings contribution"),
        Saving.amount,
        literal("NGN"),
        case((Saving.voided_at.is_not(None), "VOIDED"), else_=Saving.evidence),
        Saving.created_at,
        Saving.payment_reference,
        literal("SAVINGS"),
        literal(None),
        literal(False),
    ).where(Saving.user_id == owner)
    records = select(
        Record.id,
        literal("FINANCIAL_") + func.upper(Record.kind),
        Record.name,
        Record.amount,
        Record.currency,
        Record.verification_status,
        Record.confirmed_at,
        literal(None),
        literal("RECORD"),
        literal(None),
        literal(False),
    ).where(Record.user_id == owner)
    balances = select(
        Balance.id,
        literal("BALANCE_SNAPSHOT"),
        literal("Reported balance snapshot"),
        Balance.amount,
        literal("NGN"),
        Balance.verification_status,
        Balance.created_at,
        literal(None),
        literal("SNAPSHOT"),
        literal(None),
        literal(False),
    ).where(Balance.user_id == owner)
    return union_all(payments, imports, savings, records, balances).subquery()


@router.get("", response_model=Page[ActivityItem])
async def activity(
    principal: PrincipalDep,
    session: SessionDep,
    limit: Limit = 50,
    offset: Offset = 0,
    q: str = Query("", max_length=100),
    source: str = Query("", pattern="^(NOVAC|MONO|SAVINGS|RECORD|SNAPSHOT)?$"),
) -> Page[ActivityItem]:
    feed = timeline(principal.user.id)
    c = feed.c
    query = select(feed)
    if source:
        query = query.where(c.source == source)
    if q.strip():
        query = query.where(
            or_(
                *(
                    cast(field, String).icontains(q.strip(), autoescape=True)
                    for field in [
                        c.description,
                        c.related_reference,
                        c.status,
                        c.event_type,
                        c.direction,
                        c.source,
                    ]
                )
            )
        )
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.execute(
        query.order_by(c.timestamp.desc(), c.source, c.event_id).limit(limit).offset(offset)
    )
    return Page(
        items=[
            ActivityItem.model_validate({**row, "amount": str(row["amount"])})
            for row in rows.mappings()
        ],
        total=total or 0,
        limit=limit,
        offset=offset,
    )
