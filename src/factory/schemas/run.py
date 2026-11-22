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


class ApplyFixesRequest(FactoryModel):
    """Optional scope restriction when applying an approved fix plan."""

    scope_files: list[str] | None = Field(
        default=None,
        max_length=25,
        description="Optional explicit relative file paths allowed to be modified.",
    )


class TestSuiteVerdictRead(FactoryModel):
    verdict: str
    passed: bool
    exit_code: int
    command: str
    duration_seconds: float
    timed_out: bool = False
    skipped: bool = False
    not_run_reason: str | None = None
    summary: str = ""
    passed_count: int = 0
    failed_count: int = 0
    error_count: int = 0
    skipped_count: int = 0
    isolated: bool = True
    output: str = ""


class DiffLineRead(FactoryModel):
    line_type: str
    marker: str
    old_lineno: int | None = None
    new_lineno: int | None = None
    content: str


class DiffHunkRead(FactoryModel):
    header: str
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[DiffLineRead] = Field(default_factory=list)


class DiffFileRead(FactoryModel):
    path: str
    status: str
    additions: int
    deletions: int
    is_test: bool
    patch: str
    hunks: list[DiffHunkRead] = Field(default_factory=list)


class RunDiffRead(FactoryModel):
    run_id: UUID
    mode: RunMode
    has_working_copy: bool
    baseline_commit: str | None = None
    working_commit: str | None = None
    original_unchanged: bool = True
    verification_status: str = "not_applied"
    repair_attempts: int = 0
    max_repair_attempts: int = 2
    test_report_artifact_id: UUID | None = None
    baseline_test: TestSuiteVerdictRead | None = None
    final_test: TestSuiteVerdictRead | None = None
    error: str | None = None
    files: list[DiffFileRead] = Field(default_factory=list)
    total_additions: int = 0
    total_deletions: int = 0
    any_test_files_changed: bool = False
    patch: str = ""
    truncated: bool = False
