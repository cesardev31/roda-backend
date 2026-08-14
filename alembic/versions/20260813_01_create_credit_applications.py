"""create credit applications

Revision ID: 20260813_01
Revises:
Create Date: 2026-08-13
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "20260813_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "credit_applications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("vehicle_type", sa.String(30), nullable=False),
        sa.Column("vehicle_value", sa.Numeric(14, 2), nullable=False),
        sa.Column("down_payment", sa.Numeric(14, 2), nullable=False),
        sa.Column("term_months", sa.Integer(), nullable=False),
        sa.Column("monthly_interest_rate", sa.Numeric(8, 6), nullable=False),
        sa.Column("financed_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("monthly_payment", sa.Numeric(14, 2), nullable=False),
        sa.Column("total_interest", sa.Numeric(14, 2), nullable=False),
        sa.Column("total_payment", sa.Numeric(14, 2), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_credit_applications_email", "credit_applications", ["email"])
    op.create_index("ix_credit_applications_created_at", "credit_applications", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_credit_applications_created_at", table_name="credit_applications")
    op.drop_index("ix_credit_applications_email", table_name="credit_applications")
    op.drop_table("credit_applications")

