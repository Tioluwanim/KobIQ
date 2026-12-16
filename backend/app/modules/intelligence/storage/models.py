"""Persistent intelligence projections; source-of-truth records remain in their modules."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base, UUIDPrimaryKeyMixin


class IntelligenceRawEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "intelligence_raw_events"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "source_id",
            "capture_key",
            name="uq_intelligence_raw_events_user_source_capture",
        ),
        Index("ix_intelligence_raw_events_user_collected", "user_id", "collected_at"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    source_id: Mapped[str] = mapped_column(String(96))
    source_kind: Mapped[str] = mapped_column(String(32))
    source_record_id: Mapped[str | None] = mapped_column(String(160))
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    schema_version: Mapped[str] = mapped_column(String(32))
    payload_hash: Mapped[str] = mapped_column(String(64))
    capture_key: Mapped[str] = mapped_column(String(64))
    verification_metadata: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict)
    retention_mode: Mapped[str] = mapped_column(String(48), default="source_reference_only")


class IntelligenceFinancialEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "intelligence_financial_events"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "source_id",
            "idempotency_key",
            name="uq_intelligence_financial_events_user_source_idempotency",
        ),
        CheckConstraint(
            "event_type IN ('INCOME', 'EXPENSE', 'TRANSFER', 'PAYMENT', 'REFUND', "
            "'REVERSAL', 'SAVINGS_CONTRIBUTION', 'COMMITMENT', 'RECURRING_EXPENSE', 'OTHER')",
            name="event_type_valid",
        ),
        CheckConstraint(
            "direction IS NULL OR direction IN ('INFLOW', 'OUTFLOW', 'TRANSFER')",
            name="direction_valid",
        ),
        CheckConstraint("amount IS NULL OR amount >= 0", name="amount_not_negative"),
        CheckConstraint("amount IS NULL OR currency IS NOT NULL", name="amount_requires_currency"),
        Index("ix_intelligence_events_user_type_occurred", "user_id", "event_type", "occurred_at"),
        Index(
            "ix_intelligence_events_user_source_record",
            "user_id",
            "source_id",
            "source_record_id",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    raw_event_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("intelligence_raw_events.id", ondelete="SET NULL")
    )
    source_id: Mapped[str] = mapped_column(String(96))
    source_kind: Mapped[str] = mapped_column(String(32))
    source_record_id: Mapped[str | None] = mapped_column(String(160))
    event_type: Mapped[str] = mapped_column(String(32))
    direction: Mapped[str | None] = mapped_column(String(16))
    amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency: Mapped[str | None] = mapped_column(String(3))
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32))
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    verification_status: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[str | None] = mapped_column(String(16))
    idempotency_key: Mapped[str] = mapped_column(String(64))
    schema_version: Mapped[str] = mapped_column(String(32))
    provenance: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class IntelligencePipelineRun(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "intelligence_pipeline_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('RUNNING', 'SUCCEEDED', 'FAILED')",
            name="status_valid",
        ),
        Index("ix_intelligence_pipeline_runs_user_started", "user_id", "started_at"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    job_id: Mapped[UUID | None] = mapped_column(ForeignKey("durable_jobs.id", ondelete="SET NULL"))
    source_id: Mapped[str] = mapped_column(String(96))
    trigger: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(16), default="RUNNING")
    events_seen: Mapped[int] = mapped_column(Integer, default=0)
    events_upserted: Mapped[int] = mapped_column(Integer, default=0)
    events_deleted: Mapped[int] = mapped_column(Integer, default=0)
    error_type: Mapped[str | None] = mapped_column(String(128))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metadata_json: Mapped[dict[str, object]] = mapped_column("metadata", JSONB, default=dict)


class IntelligenceTwinSnapshot(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "intelligence_twin_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "snapshot_hash",
            name="uq_intelligence_twin_snapshots_user_hash",
        ),
        Index("ix_intelligence_twin_snapshots_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    snapshot_version: Mapped[int] = mapped_column(Integer)
    feature_version: Mapped[str] = mapped_column(String(64))
    model_version: Mapped[str] = mapped_column(String(64))
    engine_version: Mapped[str] = mapped_column(String(64))
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    snapshot_hash: Mapped[str] = mapped_column(String(64))
    source_references: Mapped[list[dict[str, object]]] = mapped_column(JSONB, default=list)
    data_quality: Mapped[dict[str, object]] = mapped_column(JSONB, default=dict)
    snapshot: Mapped[dict[str, object]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IntelligenceGuardianAssessment(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "intelligence_guardian_assessments"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_intelligence_guardian_assessments_user_id_idempotency_key",
        ),
        CheckConstraint(
            "assessment_type IN ('PURCHASE', 'EVENT')",
            name="assessment_type_valid",
        ),
        CheckConstraint(
            "event_id IS NULL OR assessment_type = 'EVENT'",
            name="event_type_consistent",
        ),
        Index("ix_intelligence_guardian_user_assessed", "user_id", "assessed_at"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    event_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("intelligence_financial_events.id", ondelete="CASCADE")
    )
    assessment_type: Mapped[str] = mapped_column(String(16))
    classification: Mapped[str] = mapped_column(String(24))
    rules_version: Mapped[str] = mapped_column(String(64))
    idempotency_key: Mapped[str] = mapped_column(String(64))
    result: Mapped[dict[str, object]] = mapped_column(JSONB)
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class IntelligenceSimulationRun(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "intelligence_simulation_runs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_intelligence_simulation_runs_user_id_idempotency_key",
        ),
        CheckConstraint("status = 'HYPOTHETICAL'", name="status_hypothetical"),
        Index("ix_intelligence_simulations_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    simulation_name: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(16), default="HYPOTHETICAL")
    engine_version: Mapped[str] = mapped_column(String(64))
    idempotency_key: Mapped[str] = mapped_column(String(64))
    request: Mapped[dict[str, object]] = mapped_column(JSONB)
    result: Mapped[dict[str, object]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CopilotConversation(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "copilot_conversations"
    __table_args__ = (Index("ix_copilot_conversations_user_created", "user_id", "created_at"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120), default="New conversation")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class CopilotMessage(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "copilot_messages"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant', 'system')", name="copilot_role_valid"),
        Index("ix_copilot_messages_conversation_created", "conversation_id", "created_at"),
    )

    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("copilot_conversations.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(String(96))
    provider: Mapped[str] = mapped_column(String(32), default="groq")
    usage_json: Mapped[dict[str, object]] = mapped_column("usage", JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
