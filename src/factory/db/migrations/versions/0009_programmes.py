"""Add programmes and programme_stages tables (Enterprise Stage E3).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MYSQL_KWARGS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    is_mysql = bind.dialect.name == "mysql"
    table_kwargs = MYSQL_KWARGS if is_mysql else {}

    if "programmes" not in tables:
        op.create_table(
            "programmes",
            sa.Column("id", sa.CHAR(length=36), primary_key=True),
            sa.Column("name", sa.String(length=160), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("workspace_slug", sa.String(length=120), nullable=False),
            sa.Column(
                "owner_user_id",
                sa.CHAR(length=36),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
            sa.Column(
                "master_plan_md",
                sa.Text().with_variant(mysql.MEDIUMTEXT, "mysql"),
                nullable=False,
            ),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("workspace_slug", name="uq_programmes_workspace_slug"),
            **table_kwargs,
        )
        op.create_index("ix_programmes_name", "programmes", ["name"])
        op.create_index("ix_programmes_owner_user_id", "programmes", ["owner_user_id"])
        op.create_index("ix_programmes_status", "programmes", ["status"])

    if "programme_stages" not in tables:
        op.create_table(
            "programme_stages",
            sa.Column("id", sa.CHAR(length=36), primary_key=True),
            sa.Column(
                "programme_id",
                sa.CHAR(length=36),
                sa.ForeignKey("programmes.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("stage_number", sa.Integer(), nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("goal", sa.Text(), nullable=False),
            sa.Column("expected_outputs_json", sa.JSON(), nullable=False),
            sa.Column("gate_checks_json", sa.JSON(), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
            sa.Column(
                "run_id",
                sa.CHAR(length=36),
                sa.ForeignKey("runs.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("summary", sa.Text(), nullable=True),
            sa.Column("approved_by", sa.String(length=120), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint(
                "programme_id", "stage_number", name="uq_programme_stage_number"
            ),
            **table_kwargs,
        )
        op.create_index(
            "ix_programme_stages_programme_id", "programme_stages", ["programme_id"]
        )
        op.create_index("ix_programme_stages_status", "programme_stages", ["status"])
        op.create_index("ix_programme_stages_run_id", "programme_stages", ["run_id"])


def downgrade() -> None:
    op.drop_table("programme_stages")
    op.drop_table("programmes")
