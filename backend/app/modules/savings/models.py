from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SavingsPlan(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A goal, optionally with a schedule. There is deliberately no balance column:
    totals are always derived from the contribution history."""

    __tablename__ = "savings_plans"
    __table_args__ = (
        CheckConstraint("target_amount > 0", name="target_positive"),
        CheckConstraint("planned_amount IS NULL OR planned_amount > 0", name="planned_positive"),
        CheckConstraint("(planned_amount IS NULL) = (cadence IS NULL)", name="schedule_complete"),
        CheckConstraint("cadence IN ('daily', 'weekly', 'monthly')", name="cadence_valid"),
        CheckConstraint(
            "status IN ('ACTIVE', 'PAUSED', 'COMPLETED', 'CANCELLED')", name="status_valid"
        ),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    target_amount: Mapped[Decimal] = mapped_column(Numeric(11, 2))
    target_date: Mapped[date] = mapped_column(Date)
    planned_amount: Mapped[Decimal | None] = mapped_column(Numeric(11, 2))
    cadence: Mapped[str | None] = mapped_column(String(16))
    # Restarted when the schedule changes or resumes, so paused time is not counted as missed.
    schedule_from: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")


class SavingsContribution(UUIDPrimaryKeyMixin, Base):
    """History. Rows are never deleted; a mistaken self-report is voided."""

    __tablename__ = "savings_contributions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint(
            "evidence IN ('USER_REPORTED', 'PAYMENT_CONFIRMED')", name="evidence_valid"
        ),
        # "Confirmed" without a payment behind it is impossible at the database level.
        CheckConstraint(
            "(evidence = 'PAYMENT_CONFIRMED') = (payment_reference IS NOT NULL)",
            name="confirmed_has_reference",
        ),
        UniqueConstraint("user_id", "idempotency_key"),
        UniqueConstraint("payment_reference"),
    )

    plan_id: Mapped[UUID] = mapped_column(
        ForeignKey("savings_plans.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(11, 2))
    contributed_on: Mapped[date] = mapped_column(Date)
    evidence: Mapped[str] = mapped_column(String(32))
    note: Mapped[str | None] = mapped_column(String(100))
    payment_reference: Mapped[str | None] = mapped_column(String(64))
    idempotency_key: Mapped[str | None] = mapped_column(String(64))
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )
