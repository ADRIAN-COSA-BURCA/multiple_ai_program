"""Orchestrator runtime hooks for AAIE Stage 3 (adaptive matching, injection, metrics & failure logging)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive.failures import classify_failure
from factory.adaptive.matcher import match_task_capabilities_with_db
from factory.adaptive.schemas import TaskMatchRequest
from factory.config import Settings
from factory.db.models import (
    AdaptiveDecision,
    Run,
    SpecialistMetric,
    SpecialistProfileRecord,
    Task,
)
from factory.schemas.common import AgentRole, FactoryModel


class AdaptiveDecisionRead(FactoryModel):
    id: str
    run_id: str
    task_id: str | None = None
    decision_type: str
    diagnosis_category: str
    matched_candidates_json: list[dict] = []
    selected_profile_key: str | None = None
    failure_category: str | None = None
    reason: str
    created_at: datetime


async def resolve_adaptive_context(
    session: AsyncSession,
    settings: Settings,
    run: Run,
    task: Task,
    role: AgentRole,
    workspace_files: list[str],
) -> tuple[str | None, str | None, str | None]:
    """Run zero-token matching for a task, log an AdaptiveDecision, and optionally inject an active dynamic profile.

    Returns `(extra_specialist_instructions, selected_profile_id, selected_profile_key)`.
    """
    if not settings.adaptive_agents_enabled or settings.adaptive_agents_mode == "off":
        return None, None, None

    match_res = await match_task_capabilities_with_db(
        session,
        TaskMatchRequest(
            prompt=run.prompt,
            title=task.title,
            files=workspace_files[:80],
            workspace_profile=run.workspace_profile,
            preferred_role=role.value,
        ),
    )

    extra_instructions: str | None = None
    selected_profile_id: str | None = None
    decision_type = "capability_gap_detected" if match_res.gap_detected else "specialist_match"
    reason = match_res.explanation

    if (
        not match_res.gap_detected
        and match_res.selected_profile_key
        and settings.adaptive_agents_mode == "controlled_auto"
    ):
        stmt = (
            select(SpecialistProfileRecord)
            .where(
                SpecialistProfileRecord.profile_key == match_res.selected_profile_key,
                SpecialistProfileRecord.status == "active",
            )
            .order_by(SpecialistProfileRecord.version.desc())
            .limit(1)
        )
        dyn = (await session.execute(stmt)).scalar_one_or_none()
        if dyn is not None:
            compat = set(dyn.compatible_roles_json or [])
            if not compat or role.value in compat:
                selected_profile_id = dyn.id
                extra_instructions = (
                    f"[{dyn.name} v{dyn.version}]\n"
                    f"{dyn.build_instructions}\n\n"
                    f"SECURITY RULES:\n{dyn.security_rules}"
                )
                decision_type = "dynamic_profile_injected"
                reason = (
                    f"Injected active dynamic specialist '{dyn.name}' v{dyn.version} "
                    f"into {role.value} (scope: {dyn.scope})."
                )

    session.add(
        AdaptiveDecision(
            run_id=run.id,
            task_id=task.id,
            decision_type=decision_type,
            diagnosis_category=match_res.diagnosis_category,
            matched_candidates_json=[c.model_dump() for c in match_res.candidates],
            selected_profile_key=match_res.selected_profile_key,
            reason=reason,
        )
    )
    return extra_instructions, selected_profile_id, match_res.selected_profile_key


async def record_task_metric(
    session: AsyncSession,
    *,
    run_id: str,
    task_id: str,
    profile_id: str | None,
    profile_key: str,
    verified_passed: bool,
    prompt_tokens: int,
    completion_tokens: int,
    estimated_cost_usd: Decimal,
    duration_ms: int,
) -> None:
    session.add(
        SpecialistMetric(
            profile_id=profile_id,
            profile_key=profile_key,
            run_id=run_id,
            task_id=task_id,
            verified_passed=verified_passed,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=estimated_cost_usd,
            duration_ms=max(0, duration_ms),
        )
    )


async def record_failure_diagnosis(
    session: AsyncSession,
    *,
    run: Run,
    task_id: str,
    error_message: str,
    workspace_files: list[str],
) -> None:
    diagnosis = classify_failure(
        error_message,
        prompt=run.prompt,
        files=workspace_files[:80],
        workspace_profile=run.workspace_profile,
    )
    session.add(
        AdaptiveDecision(
            run_id=run.id,
            task_id=task_id,
            decision_type="failure_diagnosis",
            diagnosis_category="capability_gap" if diagnosis.should_create_specialist else "covered",
            matched_candidates_json=[],
            selected_profile_key=None,
            failure_category=diagnosis.category,
            reason=f"[{diagnosis.recommended_action}] {diagnosis.reason}",
        )
    )
