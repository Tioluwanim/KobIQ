"""Persistent payment and reconciliation records."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class PaymentOrder(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "payment_orders"
    __table_args__ = (
        CheckConstraint("currency = 'NGN'", name="payment_currency_ngn"),
        CheckConstraint("amount >= 0", name="payment_amount_nonnegative"),
        UniqueConstraint("provider_reference", name="uq_payment_provider_reference"),
        UniqueConstraint("user_id", "idempotency_key", name="uq_payment_user_idempotency"),
        Index("ix_payment_orders_status", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    order_type: Mapped[str] = mapped_column(String(32))
    amount: Mapped[Decimal] = mapped_column(Numeric(11, 2))
    currency: Mapped[str] = mapped_column(String(3), default="NGN")
    customer_reference: Mapped[str] = mapped_column(String(64), unique=True)
    provider_reference: Mapped[str | None] = mapped_column(String(64))
    provider_name: Mapped[str] = mapped_column(String(32), default="novac")
    description: Mapped[str] = mapped_column(String(255))
    metadata_json: Mapped[dict[str, object]] = mapped_column("metadata", JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="CREATED")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failure_reason: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str] = mapped_column(String(64))


class PaymentEvent(UUIDPrimaryKeyMixin, Base):
    """Immutable provider and application event history."""

    __tablename__ = "payment_events"
    __table_args__ = (
        UniqueConstraint(
            "provider_name",
            "provider_reference",
            "event_type",
            "notify_type",
            "status",
            name="uq_payment_event_dedup",
        ),
        Index("ix_payment_events_order", "order_id", "created_at"),
    )

    order_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("payment_orders.id", ondelete="SET NULL"), index=True
    )
    provider_name: Mapped[str] = mapped_column(String(32), default="novac")
    provider_reference: Mapped[str | None] = mapped_column(String(64), index=True)
    event_type: Mapped[str] = mapped_column(String(32))
    notify_type: Mapped[str | None] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32))
    payload_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DurableJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "durable_jobs"
    __table_args__ = (
        UniqueConstraint("job_type", "deduplication_key", name="uq_durable_job_dedup"),
        Index("ix_durable_jobs_claim", "status", "available_at", "locked_until"),
    )

    job_type: Mapped[str] = mapped_column(String(64))
    deduplication_key: Mapped[str] = mapped_column(String(128))
    payload: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="PENDING")
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(default=0)
    max_attempts: Mapped[int] = mapped_column(default=8)
    last_error: Mapped[str | None] = mapped_column(Text)


class ReceivingAccount(TimestampMixin, Base):
    """One durable reservation per student, never a spendable balance."""

    __tablename__ = "receiving_accounts"
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    bank_code: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32))
    bank_name: Mapped[str | None] = mapped_column(String(160))
    account_name: Mapped[str | None] = mapped_column(String(160))
    account_number: Mapped[str | None] = mapped_column(String(10))
