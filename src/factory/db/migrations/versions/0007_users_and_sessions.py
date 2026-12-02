"""Add users, user_sessions tables and runs.owner_user_id for Phase 4 Auth & RBAC.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MYSQL_KWARGS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    is_mysql = bind.dialect.name == "mysql"
    table_kwargs = MYSQL_KWARGS if is_mysql else {}

    if "users" not in tables:
        op.create_table(
            "users",
            sa.Column("id", sa.CHAR(length=36), primary_key=True),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("display_name", sa.String(length=120), nullable=False),
            sa.Column("password_hash", sa.String(length=255), nullable=False),
            sa.Column("role", sa.String(length=32), nullable=False, server_default="user"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column(
                "must_change_password", sa.Boolean(), nullable=False, server_default=sa.false()
            ),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
            **table_kwargs,
        )
        op.create_index("ix_users_email", "users", ["email"], unique=True)
        op.create_index("ix_users_role", "users", ["role"], unique=False)
        op.create_index("ix_users_is_active", "users", ["is_active"], unique=False)

    if "user_sessions" not in tables:
        op.create_table(
            "user_sessions",
            sa.Column("id", sa.CHAR(length=36), primary_key=True),
            sa.Column(
                "user_id",
                sa.CHAR(length=36),
                sa.ForeignKey("users.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("token_hash", sa.CHAR(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("user_agent", sa.String(length=300), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
            **table_kwargs,
        )
        op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"], unique=False)
        op.create_index("ix_user_sessions_token_hash", "user_sessions", ["token_hash"], unique=True)
        op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"], unique=False)

    if "runs" in tables:
        cols = {col["name"] for col in inspector.get_columns("runs")}
        if "owner_user_id" not in cols:
            op.add_column("runs", sa.Column("owner_user_id", sa.CHAR(length=36), nullable=True))
        indexes = {idx["name"] for idx in inspector.get_indexes("runs")}
        if "ix_runs_owner_user_id" not in indexes:
            op.create_index("ix_runs_owner_user_id", "runs", ["owner_user_id"], unique=False)
        if is_mysql:
            fks = {fk["name"] for fk in inspector.get_foreign_keys("runs")}
            if "fk_runs_owner_user_id_users" not in fks:
                op.create_foreign_key(
                    "fk_runs_owner_user_id_users",
                    "runs",
                    "users",
                    ["owner_user_id"],
                    ["id"],
                    ondelete="SET NULL",
                )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    is_mysql = bind.dialect.name == "mysql"

    if "runs" in tables:
        if is_mysql:
            fks = {fk["name"] for fk in inspector.get_foreign_keys("runs")}
            if "fk_runs_owner_user_id_users" in fks:
                op.drop_constraint("fk_runs_owner_user_id_users", "runs", type_="foreignkey")
        indexes = {idx["name"] for idx in inspector.get_indexes("runs")}
        if "ix_runs_owner_user_id" in indexes:
            op.drop_index("ix_runs_owner_user_id", table_name="runs")
        cols = {col["name"] for col in inspector.get_columns("runs")}
        if "owner_user_id" in cols:
            op.drop_column("runs", "owner_user_id")

    if "user_sessions" in tables:
        op.drop_table("user_sessions")
    if "users" in tables:
        op.drop_table("users")
