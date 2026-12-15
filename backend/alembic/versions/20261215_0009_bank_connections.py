"""add bank connection tables

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _ts():
    return sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "bank_connections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mono"),
        sa.Column("provider_customer_ref", sa.String(length=128), nullable=True),
        sa.Column("provider_account_id", sa.String(length=128), nullable=True),
        sa.Column("institution_name", sa.String(length=120), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("data_status", sa.String(length=32), nullable=False, server_default="UNKNOWN"),
        sa.Column("consent_status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("last_sync_at", _ts(), nullable=True),
        sa.Column("last_sync_attempt_at", _ts(), nullable=True),
        sa.Column("disconnected_at", _ts(), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("created_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider", "provider_account_id", name="uq_bank_connection_provider_account"
        ),
    )
    op.create_index("ix_bank_connections_user_id", "bank_connections", ["user_id"])
    op.create_index(
        "ix_bank_connections_provider_account_id", "bank_connections", ["provider_account_id"]
    )
    op.create_index(
        "ix_bank_connections_user_status", "bank_connections", ["user_id", "status"]
    )

    op.create_table(
        "bank_accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("connection_id", sa.Uuid(), nullable=False),
        sa.Column("provider_account_id", sa.String(length=128), nullable=False),
        sa.Column("institution_name", sa.String(length=120), nullable=True),
        sa.Column("account_name", sa.String(length=160), nullable=True),
        sa.Column("account_number_masked", sa.String(length=32), nullable=True),
        sa.Column("account_type", sa.String(length=64), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="NGN"),
        sa.Column("balance_available", sa.Numeric(14, 2), nullable=True),
        sa.Column("balance_ledger", sa.Numeric(14, 2), nullable=True),
        sa.Column("data_status", sa.String(length=32), nullable=False, server_default="UNKNOWN"),
        sa.Column("created_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["connection_id"], ["bank_connections.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "connection_id", "provider_account_id", name="uq_bank_account_connection_provider"
        ),
    )
    op.create_index("ix_bank_accounts_connection_id", "bank_accounts", ["connection_id"])

    op.create_table(
        "bank_transactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("bank_account_id", sa.Uuid(), nullable=False),
        sa.Column("provider_transaction_id", sa.String(length=128), nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="NGN"),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("narration", sa.Text(), nullable=True),
        sa.Column("transaction_at", _ts(), nullable=False),
        sa.Column("posted_at", _ts(), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=True),
        sa.Column("balance_after", sa.Numeric(14, 2), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="MONO"),
        sa.Column(
            "raw_metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("currency = 'NGN'", name="bank_tx_currency_ngn"),
        sa.ForeignKeyConstraint(["bank_account_id"], ["bank_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "bank_account_id", "provider_transaction_id", name="uq_bank_tx_provider"
        ),
    )
    op.create_index(
        "ix_bank_transactions_bank_account_id", "bank_transactions", ["bank_account_id"]
    )
    op.create_index(
        "ix_bank_transactions_transaction_at", "bank_transactions", ["transaction_at"]
    )
    op.create_index(
        "ix_bank_transactions_account_date",
        "bank_transactions",
        ["bank_account_id", "transaction_at"],
    )

    op.create_table(
        "bank_consents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("connection_id", sa.Uuid(), nullable=True),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="mono"),
        sa.Column("consent_version", sa.String(length=32), nullable=False, server_default="v1"),
        sa.Column(
            "scopes",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("purpose", sa.String(length=255), nullable=False),
        sa.Column("granted_at", _ts(), nullable=False),
        sa.Column("revoked_at", _ts(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="GRANTED"),
        sa.Column("created_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["connection_id"], ["bank_connections.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bank_consents_user_id", "bank_consents", ["user_id"])
    op.create_index("ix_bank_consents_connection_id", "bank_consents", ["connection_id"])

    op.create_table(
        "bank_sync_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("connection_id", sa.Uuid(), nullable=False),
        sa.Column(
            "job_type", sa.String(length=32), nullable=False, server_default="SYNC_TRANSACTIONS"
        ),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("provider_job_ref", sa.String(length=128), nullable=True),
        sa.Column("error_sanitized", sa.String(length=255), nullable=True),
        sa.Column("started_at", _ts(), nullable=True),
        sa.Column("finished_at", _ts(), nullable=True),
        sa.Column("created_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", _ts(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["connection_id"], ["bank_connections.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bank_sync_jobs_connection_id", "bank_sync_jobs", ["connection_id"])
    op.create_index("ix_bank_sync_jobs_status", "bank_sync_jobs", ["status", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_bank_sync_jobs_status", table_name="bank_sync_jobs")
    op.drop_index("ix_bank_sync_jobs_connection_id", table_name="bank_sync_jobs")
    op.drop_table("bank_sync_jobs")
    op.drop_index("ix_bank_consents_connection_id", table_name="bank_consents")
    op.drop_index("ix_bank_consents_user_id", table_name="bank_consents")
    op.drop_table("bank_consents")
    op.drop_index("ix_bank_transactions_account_date", table_name="bank_transactions")
    op.drop_index("ix_bank_transactions_transaction_at", table_name="bank_transactions")
    op.drop_index("ix_bank_transactions_bank_account_id", table_name="bank_transactions")
    op.drop_table("bank_transactions")
    op.drop_index("ix_bank_accounts_connection_id", table_name="bank_accounts")
    op.drop_table("bank_accounts")
    op.drop_index("ix_bank_connections_user_status", table_name="bank_connections")
    op.drop_index("ix_bank_connections_provider_account_id", table_name="bank_connections")
    op.drop_index("ix_bank_connections_user_id", table_name="bank_connections")
    op.drop_table("bank_connections")
