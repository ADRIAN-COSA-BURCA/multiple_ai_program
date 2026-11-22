"""Run (one end-to-end factory job) and human gate decision schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field, model_validator

from factory.schemas.artifact import ArtifactRead
from factory.schemas.common import FactoryModel, GateDecisionType, ReadModel, RunMode, RunStatus
from factory.schemas.task import TaskRead

PROJECT_NAME_PATTERN = r"^[a-z0-9][a-z0-9_-]{1,98}[a-z0-9]$"


class RunCreate(FactoryModel):
    project_name: str = Field(pattern=PROJECT_NAME_PATTERN, description="Slug, e.g. 'todo-api'")
    prompt: str = Field(min_length=1, max_length=20_000)
    mode: RunMode = RunMode.BUILD_NEW
    source_path: str | None = Field(
        default=None,
        max_length=500,
        description="Local directory path or Git URL (required for ingest_existing mode)",
    )

    @model_validator(mode="after")
    def _validate_source_for_mode(self) -> "RunCreate":
        if self.mode is RunMode.INGEST_EXISTING and not self.source_path:
            raise ValueError("source_path is required when mode is 'ingest_existing'")
        return self


class RunRead(ReadModel):
    project_name: str
    prompt: str
    mode: RunMode
    source_path: str | None = None
    status: RunStatus
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: Decimal = Decimal("0.000000")
    updated_at: datetime


class GateDecisionCreate(FactoryModel):
    run_id: UUID
    task_id: UUID | None = None
    gate_name: str = Field(min_length=1, max_length=100)
    decision: GateDecisionType
    comment: str | None = Field(default=None, max_length=5_000)
    decided_by: str = Field(default="human", min_length=1, max_length=100)


class GateDecisionSubmit(FactoryModel):
    """Request body for POST /runs/{run_id}/gates where run_id comes from the path."""

    task_id: UUID | None = None
    gate_name: str = Field(min_length=1, max_length=100)
    decision: GateDecisionType
    comment: str | None = Field(default=None, max_length=5_000)
    decided_by: str = Field(default="human", min_length=1, max_length=100)


class GateDecisionRead(ReadModel):
    run_id: UUID
    task_id: UUID | None
    gate_name: str
    decision: GateDecisionType
    comment: str | None
    decided_by: str


class RunDetailRead(RunRead):
    tasks: list[TaskRead] = Field(default_factory=list)
    artifacts: list[ArtifactRead] = Field(default_factory=list)
    gate_decisions: list[GateDecisionRead] = Field(default_factory=list)
