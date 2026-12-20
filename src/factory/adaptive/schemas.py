"""Typed Pydantic schemas for the Adaptive Agent Intelligence Engine (AAIE v2.0)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from factory.schemas.common import FactoryModel

ProfileSource = Literal["builtin_specialist", "builtin_role", "dynamic"]
ProfileScope = Literal["builtin", "task", "project", "shared"]
ProfileStatus = Literal["candidate", "validated", "active", "suspended", "deprecated", "retired"]
DiagnosisCategory = Literal["covered", "capability_gap", "ambiguous_input"]


class CapabilityProfileSummary(FactoryModel):
    id: str | None = None
    profile_key: str
    version: int = 1
    name: str
    domain: str
    source: ProfileSource
    scope: ProfileScope = "builtin"
    status: ProfileStatus = "active"
    description: str
    capabilities: list[str] = Field(default_factory=list)
    stack_tags: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    extensions: list[str] = Field(default_factory=list)
    compatible_roles: list[str] = Field(default_factory=list)
    file_scope: list[str] = Field(default_factory=list)
    created_by: str | None = None
    approved_by: str | None = None


class CapabilityProfileDetail(CapabilityProfileSummary):
    build_instructions: str = ""
    inspection_checklist: str = ""
    security_rules: str = ""
    validation_evidence: dict | None = None


class ValidationCheck(FactoryModel):
    name: str
    passed: bool
    message: str


class ValidationResult(FactoryModel):
    passed: bool
    checks: list[ValidationCheck] = Field(default_factory=list)
    summary: str


class ProfileDraftRequest(FactoryModel):
    profile_key: str = Field(
        min_length=2,
        max_length=80,
        pattern=r"^[a-z0-9][a-z0-9_-]{1,79}$",
        description="Logical slug, e.g. 'rust_systems' or 'solidity_web3'",
    )
    target_domain: str = Field(default="backend", min_length=2, max_length=40)
    gap_description: str = Field(min_length=5, max_length=4000)
    sample_prompt: str = Field(default="", max_length=10000)
    scope: Literal["task", "project", "shared"] = "project"
    source_run_id: str | None = None
    # Optional explicit manifest overrides (skips LLM call when build_instructions provided)
    name: str | None = Field(default=None, max_length=160)
    languages: list[str] | None = None
    extensions: list[str] | None = None
    stack_tags: list[str] | None = None
    compatible_roles: list[str] | None = None
    file_scope: list[str] | None = None
    build_instructions: str | None = None
    inspection_checklist: str | None = None
    security_rules: str | None = None


class AdaptiveConfigRead(FactoryModel):
    enabled: bool
    mode: Literal["off", "recommend_only", "controlled_auto"]
    parallel_execution_enabled: bool
    max_new_profiles_per_run: int
    max_workers_per_run: int


class CapabilityCatalogueResponse(FactoryModel):
    capabilities: list[str]
    domains: list[str]
    total_profiles: int
    builtin_specialists_count: int
    builtin_roles_count: int
    dynamic_profiles_count: int
    config: AdaptiveConfigRead


class TaskMatchRequest(FactoryModel):
    prompt: str = Field(min_length=1, max_length=200_000)
    title: str = Field(default="", max_length=300)
    files: list[str] = Field(default_factory=list)
    workspace_profile: str | None = Field(default=None, max_length=64)
    preferred_role: str | None = Field(default=None, max_length=64)


class MatchedCandidate(FactoryModel):
    profile_key: str
    name: str
    domain: str
    source: ProfileSource
    score: float
    matched_signals: list[str] = Field(default_factory=list)


class CapabilityMatchResult(FactoryModel):
    diagnosis_category: DiagnosisCategory
    required_capabilities: list[str] = Field(default_factory=list)
    uncovered_capabilities: list[str] = Field(default_factory=list)
    candidates: list[MatchedCandidate] = Field(default_factory=list)
    selected_profile_key: str | None = None
    selected_profile_name: str | None = None
    confidence: float = 0.0
    gap_detected: bool = False
    gap_reason: str | None = None
    explanation: str
    zero_token: bool = True
