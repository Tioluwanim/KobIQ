"""persist intelligence events, pipeline runs and Twin snapshots

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _ts() -> sa.DateTime:
    return sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "intelligence_raw_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("source_id", sa.String(length=96), nullable=False),
        sa.Column("source_kind", sa.String(length=32), nullable=False),
        sa.Column("source_record_id", sa.String(length=160), nullable=True),
        sa.Column("occurred_at", _ts(), nullable=True),
        sa.Column("collected_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.Column("schema_version", sa.String(length=32), nullable=False),
        sa.Column("payload_hash", sa.String(length=64), nullable=False),
        sa.Column("capture_key", sa.String(length=64), nullable=False),
        sa.Column(
            "verification_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "retention_mode",
            sa.String(length=48),
            server_default="source_reference_only",
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "source_id",
            "capture_key",
            name="uq_intelligence_raw_events_user_source_capture",
        ),
    )
    op.create_index(
        "ix_intelligence_raw_events_user_collected",
        "intelligence_raw_events",
        ["user_id", "collected_at"],
    )

    op.create_table(
        "intelligence_financial_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("raw_event_id", sa.Uuid(), nullable=True),
        sa.Column("source_id", sa.String(length=96), nullable=False),
        sa.Column("source_kind", sa.String(length=32), nullable=False),
        sa.Column("source_record_id", sa.String(length=160), nullable=True),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("direction", sa.String(length=16), nullable=True),
        sa.Column("amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("occurred_at", _ts(), nullable=True),
        sa.Column("recorded_at", _ts(), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.String(length=16), nullable=True),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=32), nullable=False),
        sa.Column(
            "provenance",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("updated_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('INCOME', 'EXPENSE', 'TRANSFER', 'PAYMENT', 'REFUND', "
            "'REVERSAL', 'SAVINGS_CONTRIBUTION', 'COMMITMENT', 'RECURRING_EXPENSE', 'OTHER')",
            name="ck_intelligence_financial_events_event_type_valid",
        ),
        sa.CheckConstraint(
            "direction IS NULL OR direction IN ('INFLOW', 'OUTFLOW', 'TRANSFER')",
            name="ck_intelligence_financial_events_direction_valid",
        ),
        sa.CheckConstraint(
            "amount IS NULL OR amount >= 0",
            name="ck_intelligence_financial_events_amount_not_negative",
        ),
        sa.CheckConstraint(
            "amount IS NULL OR currency IS NOT NULL",
            name="ck_intelligence_financial_events_amount_requires_currency",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["raw_event_id"], ["intelligence_raw_events.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "source_id",
            "idempotency_key",
            name="uq_intelligence_financial_events_user_source_idempotency",
        ),
    )
    op.create_index(
        "ix_intelligence_events_user_type_occurred",
        "intelligence_financial_events",
        ["user_id", "event_type", "occurred_at"],
    )
    op.create_index(
        "ix_intelligence_events_user_source_record",
        "intelligence_financial_events",
        ["user_id", "source_id", "source_record_id"],
    )

    op.create_table(
        "intelligence_pipeline_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_id", sa.Uuid(), nullable=True),
        sa.Column("source_id", sa.String(length=96), nullable=False),
        sa.Column("trigger", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="RUNNING", nullable=False),
        sa.Column("events_seen", sa.Integer(), server_default="0", nullable=False),
        sa.Column("events_upserted", sa.Integer(), server_default="0", nullable=False),
        sa.Column("events_deleted", sa.Integer(), server_default="0", nullable=False),
        sa.Column("error_type", sa.String(length=128), nullable=True),
        sa.Column("started_at", _ts(), nullable=False),
        sa.Column("completed_at", _ts(), nullable=True),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('RUNNING', 'SUCCEEDED', 'FAILED')",
            name="ck_intelligence_pipeline_runs_status_valid",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["durable_jobs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_intelligence_pipeline_runs_user_started",
        "intelligence_pipeline_runs",
        ["user_id", "started_at"],
    )

    op.create_table(
        "intelligence_twin_snapshots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_version", sa.Integer(), nullable=False),
        sa.Column("feature_version", sa.String(length=64), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("engine_version", sa.String(length=64), nullable=False),
        sa.Column("as_of", _ts(), nullable=False),
        sa.Column("snapshot_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "source_references",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "data_quality",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "snapshot_hash",
            name="uq_intelligence_twin_snapshots_user_hash",
        ),
    )
    op.create_index(
        "ix_intelligence_twin_snapshots_user_created",
        "intelligence_twin_snapshots",
        ["user_id", "created_at"],
    )

    op.create_table(
        "intelligence_guardian_assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=True),
        sa.Column("assessment_type", sa.String(length=16), nullable=False),
        sa.Column("classification", sa.String(length=24), nullable=False),
        sa.Column("rules_version", sa.String(length=64), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("result", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("assessed_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.Column("acknowledged_at", _ts(), nullable=True),
        sa.Column("resolved_at", _ts(), nullable=True),
        sa.CheckConstraint(
            "assessment_type IN ('PURCHASE', 'EVENT')",
            name="ck_intelligence_guardian_assessments_assessment_type_valid",
        ),
        sa.CheckConstraint(
            "event_id IS NULL OR assessment_type = 'EVENT'",
            name="ck_intelligence_guardian_assessments_event_type_consistent",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["event_id"], ["intelligence_financial_events.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_intelligence_guardian_assessments_user_id_idempotency_key",
        ),
    )
    op.create_index(
        "ix_intelligence_guardian_user_assessed",
        "intelligence_guardian_assessments",
        ["user_id", "assessed_at"],
    )

    op.create_table(
        "intelligence_simulation_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("simulation_name", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="HYPOTHETICAL", nullable=False),
        sa.Column("engine_version", sa.String(length=64), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column(
            "request",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "result",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("created_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "status = 'HYPOTHETICAL'",
            name="ck_intelligence_simulation_runs_status_hypothetical",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_intelligence_simulation_runs_user_id_idempotency_key",
        ),
    )
    op.create_index(
        "ix_intelligence_simulations_user_created",
        "intelligence_simulation_runs",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_intelligence_simulations_user_created",
        table_name="intelligence_simulation_runs",
    )
    op.drop_table("intelligence_simulation_runs")
    op.drop_index(
        "ix_intelligence_guardian_user_assessed",
        table_name="intelligence_guardian_assessments",
    )
    op.drop_table("intelligence_guardian_assessments")
    op.drop_index(
        "ix_intelligence_twin_snapshots_user_created",
        table_name="intelligence_twin_snapshots",
    )
    op.drop_table("intelligence_twin_snapshots")
    op.drop_index(
        "ix_intelligence_pipeline_runs_user_started",
        table_name="intelligence_pipeline_runs",
    )
    op.drop_table("intelligence_pipeline_runs")
    op.drop_index(
        "ix_intelligence_events_user_source_record",
        table_name="intelligence_financial_events",
    )
    op.drop_index(
        "ix_intelligence_events_user_type_occurred",
        table_name="intelligence_financial_events",
    )
    op.drop_table("intelligence_financial_events")
    op.drop_index(
        "ix_intelligence_raw_events_user_collected",
        table_name="intelligence_raw_events",
    )
    op.drop_table("intelligence_raw_events")
