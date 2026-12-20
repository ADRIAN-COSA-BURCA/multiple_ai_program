"""ORM models: runs, tasks, artifacts, gate_decisions."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CHAR,
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from factory.db.base import Base, CreatedAtMixin, IdMixin, TimestampMixin

MYSQL_TABLE_ARGS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}


class Run(IdMixin, TimestampMixin, Base):
    __tablename__ = "runs"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    project_name: Mapped[str] = mapped_column(String(100), index=True)
    mode: Mapped[str] = mapped_column(String(32), default="build_new")
    workspace_profile: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    owner_user_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    target_dir: Mapped[str | None] = mapped_column(String(500), nullable=True)
    prompt: Mapped[str] = mapped_column(Text().with_variant(mysql.MEDIUMTEXT, "mysql"))
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), default=Decimal("0.000000"))

    tasks: Mapped[list["Task"]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="Task.sequence"
    )
    artifacts: Mapped[list["Artifact"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )
    gate_decisions: Mapped[list["GateDecision"]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class Task(IdMixin, TimestampMixin, Base):
    __tablename__ = "tasks"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    run_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("runs.id", ondelete="CASCADE"), index=True
    )
    agent_role: Mapped[str] = mapped_column(String(50))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    sequence: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    depends_on: Mapped[list[str]] = mapped_column(JSON, default=list)
    result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), default=Decimal("0.000000"))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped[Run] = relationship(back_populates="tasks")


class Artifact(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "artifacts"
    __table_args__ = (
        UniqueConstraint("run_id", "name", "version", name="uq_artifacts_run_name_version"),
        MYSQL_TABLE_ARGS,
    )

    run_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("runs.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    artifact_type: Mapped[str] = mapped_column(String(32))
    version: Mapped[int] = mapped_column(Integer, default=1)
    path: Mapped[str] = mapped_column(String(500))
    content_sha256: Mapped[str] = mapped_column(CHAR(64))
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)

    run: Mapped[Run] = relationship(back_populates="artifacts")


class GateDecision(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "gate_decisions"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    run_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("runs.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True
    )
    gate_name: Mapped[str] = mapped_column(String(100))
    decision: Mapped[str] = mapped_column(String(32))
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_by: Mapped[str] = mapped_column(String(100), default="human")

    run: Mapped[Run] = relationship(back_populates="gate_decisions")


class VaultEntry(IdMixin, TimestampMixin, Base):
    """Reusable, zero-token code module, UI component, or asset bundle."""

    __tablename__ = "vault_entries"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(50), index=True)
    language: Mapped[str] = mapped_column(String(50), index=True)
    tags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    description: Mapped[str] = mapped_column(Text)
    interface_contract: Mapped[str] = mapped_column(Text)
    files: Mapped[dict[str, str]] = mapped_column(JSON)
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    is_builtin: Mapped[bool] = mapped_column(default=False)
    is_active: Mapped[bool] = mapped_column(default=True)


class User(IdMixin, TimestampMixin, Base):
    """Platform operator or provisioned user account (Phase 4 Auth & RBAC)."""

    __tablename__ = "users"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default="user", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)

    sessions: Mapped[list["UserSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserSession(IdMixin, CreatedAtMixin, Base):
    """Server-side opaque session tokens (SHA-256 hashed) for HttpOnly cookie auth."""

    __tablename__ = "user_sessions"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    user_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(CHAR(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(300), nullable=True)

    user: Mapped[User] = relationship(back_populates="sessions")


class SpecialistProfileRecord(IdMixin, TimestampMixin, Base):
    """Versioned declarative dynamic specialist profile (AAIE Stage 2)."""

    __tablename__ = "specialist_profiles"
    __table_args__ = (
        UniqueConstraint("profile_key", "version", name="uq_specialist_profiles_key_version"),
        MYSQL_TABLE_ARGS,
    )

    profile_key: Mapped[str] = mapped_column(String(80), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    name: Mapped[str] = mapped_column(String(160))
    domain: Mapped[str] = mapped_column(String(40), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    capabilities_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    stack_tags_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    languages_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    extensions_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    compatible_roles_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    file_scope_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    build_instructions: Mapped[str] = mapped_column(Text, default="")
    inspection_checklist: Mapped[str] = mapped_column(Text, default="")
    security_rules: Mapped[str] = mapped_column(Text, default="")
    scope: Mapped[str] = mapped_column(String(24), default="project", index=True)
    status: Mapped[str] = mapped_column(String(24), default="candidate", index=True)
    validation_evidence_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source_run_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("runs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by: Mapped[str] = mapped_column(String(120), default="system")
    approved_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AdaptiveDecision(IdMixin, CreatedAtMixin, Base):
    """Audit trail explaining why AAIE selected, escalated, or proposed a specialist."""

    __tablename__ = "adaptive_decisions"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    run_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("runs.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    decision_type: Mapped[str] = mapped_column(String(64), index=True)
    diagnosis_category: Mapped[str] = mapped_column(String(32), default="covered")
    matched_candidates_json: Mapped[list[dict]] = mapped_column(JSON, default=list)
    selected_profile_key: Mapped[str | None] = mapped_column(String(80), nullable=True)
    failure_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="")


class SpecialistMetric(IdMixin, CreatedAtMixin, Base):
    """Append-only verified outcome metrics per specialist profile invocation."""

    __tablename__ = "specialist_metrics"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    profile_id: Mapped[str | None] = mapped_column(
        CHAR(36),
        ForeignKey("specialist_profiles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    profile_key: Mapped[str] = mapped_column(String(80), index=True)
    run_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("runs.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    verified_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    security_findings: Mapped[int] = mapped_column(Integer, default=0)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_cost_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), default=Decimal("0.000000")
    )
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)


class Programme(IdMixin, TimestampMixin, Base):
    """Multi-stage enterprise delivery programme sharing one workspace repository (Stage E3)."""

    __tablename__ = "programmes"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    name: Mapped[str] = mapped_column(String(160), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    workspace_slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    owner_user_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="draft", index=True)
    master_plan_md: Mapped[str] = mapped_column(
        Text().with_variant(mysql.MEDIUMTEXT, "mysql"), default=""
    )

    stages: Mapped[list["ProgrammeStage"]] = relationship(
        back_populates="programme",
        cascade="all, delete-orphan",
        order_by="ProgrammeStage.stage_number",
    )


class ProgrammeStage(IdMixin, TimestampMixin, Base):
    """One ordered stage within a Programme, linked to a Run and a 5-gate checklist."""

    __tablename__ = "programme_stages"
    __table_args__ = (
        UniqueConstraint("programme_id", "stage_number", name="uq_programme_stage_number"),
        MYSQL_TABLE_ARGS,
    )

    programme_id: Mapped[str] = mapped_column(
        CHAR(36), ForeignKey("programmes.id", ondelete="CASCADE"), index=True
    )
    stage_number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    goal: Mapped[str] = mapped_column(Text, default="")
    expected_outputs_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    gate_checks_json: Mapped[dict[str, bool]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    run_id: Mapped[str | None] = mapped_column(
        CHAR(36), ForeignKey("runs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    programme: Mapped[Programme] = relationship(back_populates="stages")
