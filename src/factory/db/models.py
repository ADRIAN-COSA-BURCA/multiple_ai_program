"""ORM models: runs, tasks, artifacts, gate_decisions."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    JSON,
    BigInteger,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from factory.db.base import Base, CreatedAtMixin, IdMixin, TimestampMixin

MYSQL_TABLE_ARGS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_0900_ai_ci"}


class Run(IdMixin, TimestampMixin, Base):
    __tablename__ = "runs"
    __table_args__ = (MYSQL_TABLE_ARGS,)

    project_name: Mapped[str] = mapped_column(String(100), index=True)
    mode: Mapped[str] = mapped_column(String(32), default="build_new")
    prompt: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)

    tasks: Mapped[list["Task"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    artifacts: Mapped[list["Artifact"]] = relationship(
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
