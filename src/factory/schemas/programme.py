"""Pydantic schemas for Stage E3 Multi-Stage Programme Mode."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

DEFAULT_GATE_CHECKS: dict[str, bool] = {
    "artifacts_verified": False,
    "tests_passed": False,
    "contracts_synced": False,
    "security_reviewed": False,
    "human_approved": False,
}


class StageDraft(BaseModel):
    stage_number: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=200)
    goal: str = ""
    expected_outputs: list[str] = Field(default_factory=list)


class ParsePlanRequest(BaseModel):
    markdown: str = Field(min_length=1)


class ParsePlanResponse(BaseModel):
    stages: list[StageDraft]


class ProgrammeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = ""
    master_plan_md: str = ""
    stages: list[StageDraft] = Field(default_factory=list)


class ProgrammeStageCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    goal: str = ""
    expected_outputs: list[str] = Field(default_factory=list)


class StageApproveRequest(BaseModel):
    gate_checks: dict[str, bool] = Field(default_factory=dict)
    summary: str | None = None


class StageLaunchRequest(BaseModel):
    workspace_profile: str | None = "dynamic-web"
    auto_start: bool = False


class ProgrammeStageRead(BaseModel):
    id: str
    programme_id: str
    stage_number: int
    title: str
    goal: str
    expected_outputs: list[str]
    gate_checks: dict[str, bool]
    auto_gate_evidence: dict[str, str] = Field(default_factory=dict)
    git_tag: str | None = None
    tests_passed_count: int | None = None
    baseline_tests_expected: int | None = None
    regression_detected: bool = False
    regression_warning: str | None = None
    status: str
    run_id: str | None
    run_status: str | None = None
    summary: str | None
    approved_by: str | None
    approved_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ProgrammeSummaryRead(BaseModel):
    id: str
    name: str
    description: str
    workspace_slug: str
    status: str
    total_stages: int
    approved_stages: int
    created_at: datetime
    updated_at: datetime


class ProgrammeDetailRead(ProgrammeSummaryRead):
    master_plan_md: str
    stages: list[ProgrammeStageRead]


class StageLaunchResponse(BaseModel):
    stage: ProgrammeStageRead
    run_id: str
    target_dir: str
    mode: str
    auto_started: bool = False


class StageRollbackResponse(BaseModel):
    programme: ProgrammeDetailRead
    rolled_back_to_stage: int
    git_tag: str | None = None
    head_sha: str | None = None
    reset_stage_numbers: list[int] = Field(default_factory=list)


class StageSmokeTestRequest(BaseModel):
    health_path: str = "/health"
    timeout_seconds: int = Field(default=45, ge=5, le=180)
    keep_running: bool = False


class ProgrammeDossierResponse(BaseModel):
    programme_id: str
    filename: str
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_cost_usd: str = "0.000000"
    markdown: str
