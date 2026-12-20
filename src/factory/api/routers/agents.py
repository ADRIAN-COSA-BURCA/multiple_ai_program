"""REST endpoints for the Adaptive Agent Intelligence Engine (AAIE Stage 1)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from factory.adaptive import (
    AdaptiveConfigRead,
    CapabilityCatalogueResponse,
    CapabilityMatchResult,
    CapabilityProfileDetail,
    CapabilityProfileSummary,
    TaskMatchRequest,
    get_capability_taxonomy,
    get_profile_summary,
    list_capability_profiles,
    match_task_capabilities,
)
from factory.api.deps import get_current_user
from factory.config import Settings, get_settings

router = APIRouter(prefix="/agents", tags=["agents"], dependencies=[Depends(get_current_user)])


def _read_config(settings: Settings) -> AdaptiveConfigRead:
    return AdaptiveConfigRead(
        enabled=settings.adaptive_agents_enabled,
        mode=settings.adaptive_agents_mode,
        parallel_execution_enabled=settings.adaptive_parallel_execution_enabled,
        max_new_profiles_per_run=settings.adaptive_max_new_profiles_per_run,
        max_workers_per_run=settings.adaptive_max_workers_per_run,
    )


@router.get("", response_model=list[CapabilityProfileSummary])
async def list_agents(
    domain: str | None = Query(default=None, max_length=64),
    source: str | None = Query(default=None, max_length=64),
) -> list[CapabilityProfileSummary]:
    """List all built-in specialist packs, pipeline roles, and dynamic profiles."""
    return list_capability_profiles(domain=domain, source=source)


@router.get("/capabilities", response_model=CapabilityCatalogueResponse)
async def get_capabilities(
    settings: Annotated[Settings, Depends(get_settings)],
) -> CapabilityCatalogueResponse:
    """Return the canonical capability taxonomy, counts, and AAIE runtime configuration."""
    caps, domains = get_capability_taxonomy()
    all_profiles = list_capability_profiles()
    specialists = [p for p in all_profiles if p.source == "builtin_specialist"]
    roles = [p for p in all_profiles if p.source == "builtin_role"]
    dynamic = [p for p in all_profiles if p.source == "dynamic"]
    return CapabilityCatalogueResponse(
        capabilities=caps,
        domains=domains,
        total_profiles=len(all_profiles),
        builtin_specialists_count=len(specialists),
        builtin_roles_count=len(roles),
        dynamic_profiles_count=len(dynamic),
        config=_read_config(settings),
    )


@router.get("/{profile_key:path}", response_model=CapabilityProfileDetail)
async def get_agent_profile(profile_key: str) -> CapabilityProfileDetail:
    """Inspect a single built-in specialist pack or pipeline role."""
    detail = get_profile_summary(profile_key)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent profile '{profile_key}' not found.",
        )
    return detail


@router.post("/match", response_model=CapabilityMatchResult)
async def match_agent_capabilities(payload: TaskMatchRequest) -> CapabilityMatchResult:
    """Run zero-token deterministic capability matching & gap detection (no state mutation)."""
    return match_task_capabilities(payload)
