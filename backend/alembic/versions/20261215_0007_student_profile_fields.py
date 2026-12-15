"""add persistent optional student profile fields

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-15
"""

import sqlalchemy as sa

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("institution", sa.String(length=160), nullable=True))
    op.add_column("users", sa.Column("study_level", sa.String(length=40), nullable=True))
    op.add_column("users", sa.Column("financial_aim", sa.String(length=160), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "financial_aim")
    op.drop_column("users", "study_level")
    op.drop_column("users", "institution")
