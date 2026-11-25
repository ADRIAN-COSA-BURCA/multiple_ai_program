"""Add structured metadata_json column to vault_entries for Vault v2 indexing.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "vault_entries" not in inspector.get_table_names():
        return
    cols = {col["name"] for col in inspector.get_columns("vault_entries")}
    if "metadata_json" not in cols:
        op.add_column("vault_entries", sa.Column("metadata_json", sa.JSON(), nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "vault_entries" not in inspector.get_table_names():
        return
    cols = {col["name"] for col in inspector.get_columns("vault_entries")}
    if "metadata_json" in cols:
        op.drop_column("vault_entries", "metadata_json")
