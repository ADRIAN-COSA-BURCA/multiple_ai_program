"""REST endpoints for the Adaptive Agent Intelligence Engine (AAIE Stages 1 & 2)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive import (
    AdaptiveConfigRead,
    CapabilityCatalogueResponse,
    CapabilityMatchResult,
    CapabilityProfileDetail,
    CapabilityProfileSummary,
    FailureClassification,
    FailureClassifyRequest,
    ProfileDraftRequest,
    ProfilePerformanceSummary,
    TaskMatchRequest,
    classify_failure,
    draft_specialist_profile,
    get_profile_detail_with_db,
    get_profile_performance,
    list_all_performance_summaries,
    list_capability_profiles_with_db,
    match_task_capabilities_with_db,
    record_to_detail,
    transition_profile_status,
)
from factory.api.deps import get_current_user, get_llm_client, require_admin
from factory.config import Settings, get_settings
from factory.db.models import User
from factory.db.session import get_session
from factory.llm.base import LLMClient

router = APIRouter(prefix="/agents", tags=["agents"], dependencies=[Depends(get_current_user)])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
AdminDep = Annotated[User | None, Depends(require_admin)]


def _read_config(settings: Settings) -> AdaptiveConfigRead:
    return AdaptiveConfigRead(
        enabled=settings.adaptive_agents_enabled,
        mode=settings.adaptive_agents_mode,
        parallel_execution_enabled=settings.adaptive_parallel_execution_enabled,
        max_new_profiles_per_run=settings.adaptive_max_new_profiles_per_run,
        max_workers_per_run=settings.adaptive_max_workers_per_run,
    )


def _actor_label(admin: User | None) -> str:
    return admin.email if admin else "local-admin"


@router.get("", response_model=list[CapabilityProfileSummary])
async def list_agents(
    session: SessionDep,
    domain: str | None = Query(default=None, max_length=64),
    source: str | None = Query(default=None, max_length=64),
) -> list[CapabilityProfileSummary]:
    """List all built-in specialist packs, pipeline roles, and persisted dynamic profiles."""
    return await list_capability_profiles_with_db(session, domain=domain, source=source)


@router.get("/capabilities", response_model=CapabilityCatalogueResponse)
async def get_capabilities(
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> CapabilityCatalogueResponse:
    """Return the canonical capability taxonomy, counts, and AAIE runtime configuration."""
    all_profiles = await list_capability_profiles_with_db(session)
    caps: set[str] = set()
    domains: set[str] = set()
    for p in all_profiles:
        caps.update(p.capabilities)
        domains.add(p.domain)

    specialists = [p for p in all_profiles if p.source == "builtin_specialist"]
    roles = [p for p in all_profiles if p.source == "builtin_role"]
    dynamic = [p for p in all_profiles if p.source == "dynamic"]
    return CapabilityCatalogueResponse(
        capabilities=sorted(caps),
        domains=sorted(domains),
        total_profiles=len(all_profiles),
        builtin_specialists_count=len(specialists),
        builtin_roles_count=len(roles),
        dynamic_profiles_count=len(dynamic),
        config=_read_config(settings),
    )


@router.post("/match", response_model=CapabilityMatchResult)
async def match_agent_capabilities(
    payload: TaskMatchRequest,
    session: SessionDep,
) -> CapabilityMatchResult:
    """Run zero-token deterministic capability matching across built-in + active dynamic profiles."""
    return await match_task_capabilities_with_db(session, payload)


@router.post("/classify-failure", response_model=FailureClassification)
async def classify_failure_endpoint(payload: FailureClassifyRequest) -> FailureClassification:
    """Classify a task failure deterministically (0 tokens) and return a bounded escalation action."""
    return classify_failure(
        payload.error_message,
        prompt=payload.prompt,
        files=payload.files,
        workspace_profile=payload.workspace_profile,
    )


# ---------------------------------------------------------------------------
# Stage 2: Declarative Dynamic Specialist Profile Lifecycle (Admin-only)
# ---------------------------------------------------------------------------


@router.post(
    "/profiles/draft",
    response_model=CapabilityProfileDetail,
    status_code=status.HTTP_201_CREATED,
)
async def draft_profile_endpoint(
    payload: ProfileDraftRequest,
    session: SessionDep,
    admin: AdminDep,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> CapabilityProfileDetail:
    """Draft a new versioned declarative specialist profile in `candidate` status."""
    record = await draft_specialist_profile(
        session,
        llm,
        payload,
        created_by=_actor_label(admin),
    )
    return record_to_detail(record)


@router.post("/profiles/{profile_id}/validate", response_model=CapabilityProfileDetail)
async def validate_profile_endpoint(
    profile_id: str,
    session: SessionDep,
    admin: AdminDep,
) -> CapabilityProfileDetail:
    """Run deterministic policy, file-scope, and prompt-injection checks (candidate -> validated)."""
    rec = await transition_profile_status(
        session, profile_id, "validate", actor=_actor_label(admin)
    )
    return record_to_detail(rec)


@router.post("/profiles/{profile_id}/activate", response_model=CapabilityProfileDetail)
async def activate_profile_endpoint(
    profile_id: str,
    session: SessionDep,
    admin: AdminDep,
) -> CapabilityProfileDetail:
    """Activate a validated specialist profile so the matcher and agents can use it."""
    rec = await transition_profile_status(
        session, profile_id, "activate", actor=_actor_label(admin)
    )
    return record_to_detail(rec)


@router.post("/profiles/{profile_id}/promote", response_model=CapabilityProfileDetail)
async def promote_profile_endpoint(
    profile_id: str,
    session: SessionDep,
    admin: AdminDep,
) -> CapabilityProfileDetail:
    """Promote a validated/active profile to `shared` cross-project scope."""
    rec = await transition_profile_status(
        session, profile_id, "promote", actor=_actor_label(admin)
    )
    return record_to_detail(rec)


@router.post("/profiles/{profile_id}/suspend", response_model=CapabilityProfileDetail)
async def suspend_profile_endpoint(
    profile_id: str,
    session: SessionDep,
    admin: AdminDep,
) -> CapabilityProfileDetail:
    """Temporarily suspend a dynamic specialist profile."""
    rec = await transition_profile_status(
        session, profile_id, "suspend", actor=_actor_label(admin)
    )
    return record_to_detail(rec)


@router.post("/profiles/{profile_id}/retire", response_model=CapabilityProfileDetail)
async def retire_profile_endpoint(
    profile_id: str,
    session: SessionDep,
    admin: AdminDep,
) -> CapabilityProfileDetail:
    """Retire a dynamic specialist profile without deleting its audit history."""
    rec = await transition_profile_status(
        session, profile_id, "retire", actor=_actor_label(admin)
    )
    return record_to_detail(rec)


@router.get("/performance/summary", response_model=list[ProfilePerformanceSummary])
async def get_performance_summary(session: SessionDep) -> list[ProfilePerformanceSummary]:
    """Return evidence-based performance summaries across all measured specialist profiles."""
    return await list_all_performance_summaries(session)


@router.get("/performance/{profile_key}", response_model=ProfilePerformanceSummary)
async def get_single_profile_performance(
    profile_key: str,
    session: SessionDep,
) -> ProfilePerformanceSummary:
    """Return evidence-based performance summary for one specialist profile_key."""
    return await get_profile_performance(session, profile_key)


@router.get("/{profile_key:path}", response_model=CapabilityProfileDetail)
async def get_agent_profile(
    profile_key: str,
    session: SessionDep,
) -> CapabilityProfileDetail:
    """Inspect a built-in specialist pack, pipeline role, or dynamic profile by key or ID."""
    detail = await get_profile_detail_with_db(session, profile_key)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent profile '{profile_key}' not found.",
        )
    return detail
