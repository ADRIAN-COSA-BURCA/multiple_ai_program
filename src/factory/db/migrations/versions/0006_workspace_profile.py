"""Add workspace_profile column and index to runs table for multi-workspace architecture.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "runs" not in inspector.get_table_names():
        return
    cols = {col["name"] for col in inspector.get_columns("runs")}
    if "workspace_profile" not in cols:
        op.add_column(
            "runs",
            sa.Column("workspace_profile", sa.String(length=64), nullable=True),
        )
    indexes = {idx["name"] for idx in inspector.get_indexes("runs")}
    if "ix_runs_workspace_profile" not in indexes:
        op.create_index("ix_runs_workspace_profile", "runs", ["workspace_profile"], unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "runs" not in inspector.get_table_names():
        return
    indexes = {idx["name"] for idx in inspector.get_indexes("runs")}
    if "ix_runs_workspace_profile" in indexes:
        op.drop_index("ix_runs_workspace_profile", table_name="runs")
    cols = {col["name"] for col in inspector.get_columns("runs")}
    if "workspace_profile" in cols:
        op.drop_column("runs", "workspace_profile")
