from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

_SOURCES = "source IN ('user', 'novac', 'system')"
_STATUSES = (
    "verification_status IN ('USER_REPORTED', 'NOVAC_VERIFIED', 'ESTIMATED', 'NEEDS_UPDATE')"
)


class Provenance:
    """Where a figure came from and how far it can be trusted."""

    source: Mapped[str] = mapped_column(String(16), default="user")
    verification_status: Mapped[str] = mapped_column(String(16))


class FinancialRecord(UUIDPrimaryKeyMixin, TimestampMixin, Provenance, Base):
    __tablename__ = "financial_records"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint("kind IN ('income', 'expense', 'commitment')", name="kind_valid"),
        CheckConstraint(
            "frequency IN ('one_off', 'daily', 'weekly', 'monthly', 'yearly')",
            name="frequency_valid",
        ),
        CheckConstraint("end_date IS NULL OR end_date >= start_date", name="dates_ordered"),
        CheckConstraint("currency = 'NGN'", name="currency_supported"),
        CheckConstraint(_SOURCES, name="source_valid"),
        CheckConstraint(_STATUSES, name="status_valid"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16))
    name: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(32))
    amount: Mapped[Decimal] = mapped_column(Numeric(11, 2))
    currency: Mapped[str] = mapped_column(String(3), default="NGN")
    frequency: Mapped[str] = mapped_column(String(16))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    confirmed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class BalanceSnapshot(UUIDPrimaryKeyMixin, Provenance, Base):
    """Money the user says they have on a date. KobIQ does not hold it."""

    __tablename__ = "balance_snapshots"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="amount_not_negative"),
        CheckConstraint(_SOURCES, name="source_valid"),
        CheckConstraint(_STATUSES, name="status_valid"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(11, 2))
    as_of: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp()
    )


class FinancialPreferences(TimestampMixin, Base):
    __tablename__ = "financial_preferences"
    __table_args__ = (CheckConstraint("minimum_buffer >= 0", name="buffer_not_negative"),)

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    minimum_buffer: Mapped[Decimal | None] = mapped_column(Numeric(11, 2))
    # Kinds the user has said they have none of, so that "none" differs from "unknown".
    declared_none: Mapped[list[str]] = mapped_column(ARRAY(String(16)), default=list)
