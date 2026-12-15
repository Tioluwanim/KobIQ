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


class BankConnection(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_connections"
    __table_args__ = (
        UniqueConstraint(
            "provider", "provider_account_id", name="uq_bank_connection_provider_account"
        ),
        Index("ix_bank_connections_user_status", "user_id", "status"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(32), default="mono")
    provider_customer_ref: Mapped[str | None] = mapped_column(String(128))
    provider_account_id: Mapped[str | None] = mapped_column(String(128), index=True)
    institution_name: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(32), default="PENDING")
    data_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN")
    consent_status: Mapped[str] = mapped_column(String(32), default="PENDING")
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_sync_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    disconnected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failure_reason: Mapped[str | None] = mapped_column(Text)


class BankAccount(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_accounts"
    __table_args__ = (
        UniqueConstraint(
            "connection_id", "provider_account_id", name="uq_bank_account_connection_provider"
        ),
    )

    connection_id: Mapped[UUID] = mapped_column(
        ForeignKey("bank_connections.id", ondelete="CASCADE"), index=True
    )
    provider_account_id: Mapped[str] = mapped_column(String(128))
    institution_name: Mapped[str | None] = mapped_column(String(120))
    account_name: Mapped[str | None] = mapped_column(String(160))
    account_number_masked: Mapped[str | None] = mapped_column(String(32))
    account_type: Mapped[str | None] = mapped_column(String(64))
    currency: Mapped[str] = mapped_column(String(3), default="NGN")
    balance_available: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    balance_ledger: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    data_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN")


class BankTransaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_transactions"
    __table_args__ = (
        UniqueConstraint(
            "bank_account_id", "provider_transaction_id", name="uq_bank_tx_provider"
        ),
        Index("ix_bank_transactions_account_date", "bank_account_id", "transaction_at"),
        CheckConstraint("currency = 'NGN'", name="bank_tx_currency_ngn"),
    )

    bank_account_id: Mapped[UUID] = mapped_column(
        ForeignKey("bank_accounts.id", ondelete="CASCADE"), index=True
    )
    provider_transaction_id: Mapped[str] = mapped_column(String(128))
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(String(3), default="NGN")
    direction: Mapped[str] = mapped_column(String(16))
    narration: Mapped[str | None] = mapped_column(Text)
    transaction_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    category: Mapped[str | None] = mapped_column(String(64))
    balance_after: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    source: Mapped[str] = mapped_column(String(16), default="MONO")
    raw_metadata: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict)


class BankConsent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_consents"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    connection_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("bank_connections.id", ondelete="SET NULL"), index=True
    )
    provider: Mapped[str] = mapped_column(String(32), default="mono")
    consent_version: Mapped[str] = mapped_column(String(32), default="v1")
    scopes: Mapped[list[str]] = mapped_column(JSONB, default=list)
    purpose: Mapped[str] = mapped_column(String(255))
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), default="GRANTED")


class BankSyncJob(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bank_sync_jobs"
    __table_args__ = (Index("ix_bank_sync_jobs_status", "status", "created_at"),)

    connection_id: Mapped[UUID] = mapped_column(
        ForeignKey("bank_connections.id", ondelete="CASCADE"), index=True
    )
    job_type: Mapped[str] = mapped_column(String(32), default="SYNC_TRANSACTIONS")
    status: Mapped[str] = mapped_column(String(32), default="PENDING")
    attempts: Mapped[int] = mapped_column(default=0)
    provider_job_ref: Mapped[str | None] = mapped_column(String(128))
    error_sanitized: Mapped[str | None] = mapped_column(String(255))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
