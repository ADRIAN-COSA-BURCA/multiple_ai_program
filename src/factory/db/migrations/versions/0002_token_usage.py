"""Add token usage and estimated cost tracking to runs and tasks.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table in ("runs", "tasks"):
        op.add_column(
            table,
            sa.Column("prompt_tokens", sa.Integer(), server_default="0", nullable=False),
        )
        op.add_column(
            table,
            sa.Column("completion_tokens", sa.Integer(), server_default="0", nullable=False),
        )
        op.add_column(
            table,
            sa.Column(
                "estimated_cost_usd",
                sa.Numeric(12, 6),
                server_default="0.000000",
                nullable=False,
            ),
        )


def downgrade() -> None:
    for table in ("tasks", "runs"):
        op.drop_column(table, "estimated_cost_usd")
        op.drop_column(table, "completion_tokens")
        op.drop_column(table, "prompt_tokens")
