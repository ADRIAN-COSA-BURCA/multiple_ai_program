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


class CapabilityProfileDetail(CapabilityProfileSummary):
    build_instructions: str = ""
    inspection_checklist: str = ""
    security_rules: str = ""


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
