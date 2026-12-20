"""Add specialist_profiles, adaptive_decisions, and specialist_metrics tables (AAIE Stage 2).

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MYSQL_KWARGS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    is_mysql = bind.dialect.name == "mysql"
    table_kwargs = MYSQL_KWARGS if is_mysql else {}

    if "specialist_profiles" not in tables:
        op.create_table(
            "specialist_profiles",
            sa.Column("id", sa.CHAR(length=36), primary_key=True),
            sa.Column("profile_key", sa.String(length=80), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("name", sa.String(length=160), nullable=False),
            sa.Column("domain", sa.String(length=40), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("capabilities_json", sa.JSON(), nullable=False),
            sa.Column("stack_tags_json", sa.JSON(), nullable=False),
            sa.Column("languages_json", sa.JSON(), nullable=False),
            sa.Column("extensions_json", sa.JSON(), nullable=False),
            sa.Column("compatible_roles_json", sa.JSON(), nullable=False),
            sa.Column("file_scope_json", sa.JSON(), nullable=False),
            sa.Column("build_instructions", sa.Text(), nullable=False),
            sa.Column("inspection_checklist", sa.Text(), nullable=False),
            sa.Column("security_rules", sa.Text(), nullable=False),
            sa.Column("scope", sa.String(length=24), nullable=False, server_default="project"),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="candidate"),
            sa.Column("validation_evidence_json", sa.JSON(), nullable=True),
            sa.Column(
                "source_run_id",
                sa.CHAR(length=36),
                sa.ForeignKey("runs.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("created_by", sa.String(length=120), nullable=False, server_default="system"),
            sa.Column("approved_by", sa.String(length=120), nullable=True),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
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
            sa.UniqueConstraint("profile_key", "version", name="uq_specialist_profiles_key_version"),
            **table_kwargs,
        )
        op.create_index(
            "ix_specialist_profiles_profile_key", "specialist_profiles", ["profile_key"]
        )
        op.create_index("ix_specialist_profiles_domain", "specialist_profiles", ["domain"])
        op.create_index("ix_specialist_profiles_scope", "specialist_profiles", ["scope"])
        op.create_index("ix_specialist_profiles_status", "specialist_profiles", ["status"])
        op.create_index(
            "ix_specialist_profiles_source_run_id", "specialist_profiles", ["source_run_id"]
        )

    if "adaptive_decisions" not in tables:
        op.create_table(
            "adaptive_decisions",
            sa.Column("id", sa.CHAR(length=36), primary_key=True),
            sa.Column(
                "run_id",
                sa.CHAR(length=36),
                sa.ForeignKey("runs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "task_id",
                sa.CHAR(length=36),
                sa.ForeignKey("tasks.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("decision_type", sa.String(length=64), nullable=False),
            sa.Column(
                "diagnosis_category", sa.String(length=32), nullable=False, server_default="covered"
            ),
            sa.Column("matched_candidates_json", sa.JSON(), nullable=False),
            sa.Column("selected_profile_key", sa.String(length=80), nullable=True),
            sa.Column("failure_category", sa.String(length=64), nullable=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
            **table_kwargs,
        )
        op.create_index("ix_adaptive_decisions_run_id", "adaptive_decisions", ["run_id"])
        op.create_index("ix_adaptive_decisions_task_id", "adaptive_decisions", ["task_id"])
        op.create_index(
            "ix_adaptive_decisions_decision_type", "adaptive_decisions", ["decision_type"]
        )

    if "specialist_metrics" not in tables:
        op.create_table(
            "specialist_metrics",
            sa.Column("id", sa.CHAR(length=36), primary_key=True),
            sa.Column(
                "profile_id",
                sa.CHAR(length=36),
                sa.ForeignKey("specialist_profiles.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("profile_key", sa.String(length=80), nullable=False),
            sa.Column(
                "run_id",
                sa.CHAR(length=36),
                sa.ForeignKey("runs.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "task_id",
                sa.CHAR(length=36),
                sa.ForeignKey("tasks.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("verified_passed", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("security_findings", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("prompt_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("completion_tokens", sa.Integer(), nullable=False, server_default="0"),
            sa.Column(
                "estimated_cost_usd",
                sa.Numeric(precision=12, scale=6),
                nullable=False,
                server_default="0.000000",
            ),
            sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.func.now(),
            ),
            **table_kwargs,
        )
        op.create_index("ix_specialist_metrics_profile_id", "specialist_metrics", ["profile_id"])
        op.create_index("ix_specialist_metrics_profile_key", "specialist_metrics", ["profile_key"])
        op.create_index("ix_specialist_metrics_run_id", "specialist_metrics", ["run_id"])
        op.create_index("ix_specialist_metrics_task_id", "specialist_metrics", ["task_id"])


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())
    if "specialist_metrics" in tables:
        op.drop_table("specialist_metrics")
    if "adaptive_decisions" in tables:
        op.drop_table("adaptive_decisions")
    if "specialist_profiles" in tables:
        op.drop_table("specialist_profiles")
