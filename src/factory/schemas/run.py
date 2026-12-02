"""Run (one end-to-end factory job) and human gate decision schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import Field, model_validator

from factory.schemas.artifact import ArtifactRead
from factory.schemas.common import FactoryModel, GateDecisionType, ReadModel, RunMode, RunStatus
from factory.schemas.studio import StudioAnalysis
from factory.schemas.task import TaskRead
from factory.tools.themes import ThemeConfig

PROJECT_NAME_PATTERN = r"^[a-z0-9][a-z0-9_-]{1,98}[a-z0-9]$"


class RunCreate(FactoryModel):
    project_name: str = Field(pattern=PROJECT_NAME_PATTERN, description="Slug, e.g. 'todo-api'")
    prompt: str = Field(min_length=1, max_length=500_000)
    mode: RunMode = RunMode.BUILD_NEW
    workspace_profile: str | None = Field(
        default=None,
        max_length=64,
        description="Optional workspace profile slug (e.g. 'static-web', 'dynamic-web', 'backend-api', 'mobile-app', 'repo-refactor').",
    )
    source_path: str | None = Field(
        default=None,
        max_length=500,
        description="Local directory path or Git URL (required for ingest_existing mode)",
    )
    target_dir: str | None = Field(
        default=None,
        max_length=500,
        description="Optional custom working directory name or relative path inside workspaces/",
    )
    theme_config: ThemeConfig | None = Field(
        default=None,
        description="Optional visual theme preset, surface style, corner style, and custom hex colors.",
    )
    studio_config: dict[str, Any] | None = Field(
        default=None,
        description="Optional Project Studio configuration (build_new mode only).",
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
    workspace_profile: str | None = None
    owner_user_id: str | None = None
    source_path: str | None = None
    target_dir: str | None = None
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


class PromptAnalyzeRequest(FactoryModel):
    project_name: str = Field(default="my-project", min_length=1, max_length=100)
    prompt: str = Field(min_length=1, max_length=500_000)
    mode: RunMode = RunMode.BUILD_NEW
    source_path: str | None = Field(default=None, max_length=500)
    answers: dict[str, str] = Field(default_factory=dict)
    studio_config: dict[str, Any] | None = Field(
        default=None,
        description="Optional Project Studio configuration (build_new mode only).",
    )


class ClarifyingQuestionRead(FactoryModel):
    id: str
    key: str | None = None
    question: str
    why: str
    options: list[str] = Field(default_factory=list)
    recommended: str | None = None


class StackRecommendationRead(FactoryModel):
    app_type: str
    architecture_tier: str
    frontend: str
    backend: str
    database: str
    auth_mode: str = "none"


class PromptAnalyzeResponse(FactoryModel):
    is_sufficient: bool
    readiness_score: int
    understanding: str
    recommended_approach: str
    stack: StackRecommendationRead
    missing_details: list[str] = Field(default_factory=list)
    questions: list[ClarifyingQuestionRead] = Field(default_factory=list)
    refined_prompt: str
    repo_scanned: bool = False
    studio: StudioAnalysis | None = None


class UploadedFileItem(FactoryModel):
    path: str = Field(min_length=1, max_length=500)
    content: str = Field(max_length=500_000)


class UploadSourceRequest(FactoryModel):
    folder_name: str = Field(default="uploaded-app", min_length=1, max_length=120)
    files: list[UploadedFileItem] = Field(min_length=1, max_length=400)


class UploadSourceResponse(FactoryModel):
    source_path: str
    file_count: int
    skipped_count: int = 0


class BrowseSourceEntry(FactoryModel):
    name: str
    path: str
    has_source_subdir: bool = False


class WorkspaceFileEntry(FactoryModel):
    path: str
    content: str


class RunFilesResponse(FactoryModel):
    run_id: UUID
    workspace_path: str
    files: list[WorkspaceFileEntry] = Field(default_factory=list)
    truncated: bool = False


class GitHubPushRequest(FactoryModel):
    repo_url: str = Field(
        min_length=1, max_length=500, description="Remote Git/GitHub repository URL"
    )
    branch: str = Field(default="main", min_length=1, max_length=100)
    token: str | None = Field(default=None, max_length=300, description="Personal Access Token")
    force: bool = Field(default=False, description="Whether to force push")



class GitHubPushResponse(FactoryModel):
    success: bool
    repo_url: str
    branch: str
    commit_hash: str
    message: str


class PreviewStatusResponse(FactoryModel):
    available: bool
    entry_path: str | None = None


class RollbackRequest(FactoryModel):
    task_id: UUID | None = Field(default=None, description="Task ID to roll back to")
    commit_hash: str | None = Field(
        default=None, description="Direct Git commit hash to roll back to"
    )


class RollbackResponse(FactoryModel):
    success: bool
    run_id: UUID
    target_task_id: UUID | None = None
    commit_hash: str
    rolled_back_tasks_count: int
    message: str


class CheckpointItem(FactoryModel):
    hash: str
    short_hash: str
    message: str
    timestamp: str | None = None
    is_current: bool = False


class CheckpointsResponse(FactoryModel):
    run_id: UUID
    checkpoints: list[CheckpointItem] = Field(default_factory=list)


class ScreenshotAttachment(FactoryModel):
    """Base64-encoded screenshot attached to an iterate/rework request."""

    filename: str = Field(default="screenshot.png", max_length=200)
    mime_type: str = Field(default="image/png", max_length=64)
    data_base64: str = Field(min_length=16, max_length=10_000_000)


class IterateRunRequest(FactoryModel):
    instruction: str = Field(
        min_length=3,
        max_length=50_000,
        description="Follow-up feature, upgrade, or bug-fix instruction for this workspace",
    )
    target_files: list[str] | None = Field(
        default=None,
        description="Optional list of relative file paths to prioritize for editing",
    )
    screenshots: list[ScreenshotAttachment] | None = Field(
        default=None,
        max_length=4,
        description="Optional UI screenshots (PNG/JPG/WebP base64) for VisualReworkAgent analysis",
    )



