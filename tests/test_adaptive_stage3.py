"""AAIE Stage 3 tests: Failure classification, orchestrator injection, metrics & adaptive-decisions API."""

from __future__ import annotations

from pathlib import Path

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive.factory import draft_specialist_profile, transition_profile_status
from factory.adaptive.failures import classify_failure
from factory.adaptive.schemas import ProfileDraftRequest
from factory.agents.base import AgentContext, AgentResult, BaseAgent
from factory.agents.registry import AgentRegistry
from factory.config import get_settings
from factory.db.models import AdaptiveDecision, Run, SpecialistMetric
from factory.llm.base import LLMUsage
from factory.llm.fake import FakeLLMClient
from factory.orchestrator.graph import FactoryOrchestrator
from factory.orchestrator.state import TaskStep
from factory.schemas.common import AgentRole


def test_failure_classifier_never_creates_specialist_for_infra_or_auth_errors():
    cred = classify_failure("LLM is not configured: missing GEMINI_API_KEY")
    assert cred.category == "missing_credential"
    assert cred.should_create_specialist is False
    assert cred.recommended_action == "fix_credentials_or_env"

    runner = classify_failure("Runner unavailable: connection refused on runner:8090")
    assert runner.category == "runner_unavailable"
    assert runner.should_create_specialist is False

    rate = classify_failure("HTTP 429 rate limit exceeded (RESOURCE_EXHAUSTED)")
    assert rate.category == "provider_error"
    assert rate.recommended_action == "retry_same_agent"
    assert rate.should_create_specialist is False

    perm = classify_failure("OwnershipError: backend cannot overwrite frontend/index.html")
    assert perm.category == "permission_denied"
    assert perm.recommended_action == "escalate_to_human"
    assert perm.should_create_specialist is False


def test_failure_classifier_recommends_specialist_only_on_uncovered_domain_gap():
    gap = classify_failure(
        "Failed to generate valid Actix-web service handler",
        prompt="Build a Rust microservice with Actix-web and Tokio",
        files=["src/main.rs"],
    )
    assert gap.category == "capability_mismatch"
    assert gap.should_create_specialist is True
    assert gap.recommended_action == "recommend_new_specialist"


class _CaptureOut(BaseModel):
    ok: bool = True


class _CapturingBackendAgent(BaseAgent[_CaptureOut]):
    role = AgentRole.BACKEND
    system_prompt = "BASE BACKEND"
    output_schema = _CaptureOut

    def __init__(self, llm, *, fail_with: Exception | None = None):
        super().__init__(llm)
        self.captured_system_prompts: list[str] = []
        self._fail_with = fail_with

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _CaptureOut, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="captured", usage=usage)

    async def run(self, ctx: AgentContext) -> AgentResult:
        self.captured_system_prompts.append(self.get_system_prompt(ctx))
        if self._fail_with is not None:
            raise self._fail_with
        return AgentResult(summary="captured ok", usage=LLMUsage(prompt_tokens=10, completion_tokens=5))


async def test_orchestrator_injects_active_dynamic_profile_and_records_metrics(
    db_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("ADAPTIVE_AGENTS_ENABLED", "true")
    monkeypatch.setenv("ADAPTIVE_AGENTS_MODE", "controlled_auto")
    get_settings.cache_clear()

    # 1. Draft, validate, and activate a dynamic Rust specialist profile
    rec = await draft_specialist_profile(
        db_session,
        None,
        ProfileDraftRequest(
            profile_key="rust_systems",
            target_domain="backend",
            gap_description="Rust / Actix-web backend microservice development",
        ),
    )
    await transition_profile_status(db_session, rec.id, "validate")
    await transition_profile_status(db_session, rec.id, "activate")

    # 2. Create a Rust run and execute through FactoryOrchestrator
    run = Run(
        project_name="rust-svc",
        prompt="Build a Rust microservice using Actix-web and Tokio.",
        mode="build_new",
        workspace_profile="backend-api",
        status="pending",
    )
    db_session.add(run)
    await db_session.commit()

    agent = _CapturingBackendAgent(FakeLLMClient())
    orch = FactoryOrchestrator(db_session, AgentRegistry([agent]), tmp_path / "ws")
    await orch.start_run(
        run.id,
        [TaskStep(agent_role=AgentRole.BACKEND, title="Implement Rust backend")],
    )

    # Verify dynamic profile instructions were injected into BaseAgent system prompt!
    assert len(agent.captured_system_prompts) == 1
    assert "DYNAMIC SPECIALIST PROFILE STANDARDS" in agent.captured_system_prompts[0]
    assert "RUST SYSTEMS" in agent.captured_system_prompts[0].upper()

    # Verify AdaptiveDecision & SpecialistMetric were recorded
    decisions = list(
        (
            await db_session.execute(
                select(AdaptiveDecision).where(AdaptiveDecision.run_id == run.id)
            )
        )
        .scalars()
        .all()
    )
    assert any(d.decision_type == "dynamic_profile_injected" for d in decisions)

    metrics = list(
        (
            await db_session.execute(
                select(SpecialistMetric).where(SpecialistMetric.run_id == run.id)
            )
        )
        .scalars()
        .all()
    )
    assert len(metrics) == 1
    assert metrics[0].profile_key == "rust_systems"
    assert metrics[0].verified_passed is True


async def test_orchestrator_records_failure_diagnosis_decision(
    db_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("ADAPTIVE_AGENTS_ENABLED", "true")
    monkeypatch.setenv("ADAPTIVE_AGENTS_MODE", "recommend_only")
    get_settings.cache_clear()

    run = Run(
        project_name="fail-svc",
        prompt="Build a Python FastAPI service.",
        mode="build_new",
        status="pending",
    )
    db_session.add(run)
    await db_session.commit()

    agent = _CapturingBackendAgent(
        FakeLLMClient(), fail_with=RuntimeError("HTTP 429 rate limit exceeded")
    )
    orch = FactoryOrchestrator(db_session, AgentRegistry([agent]), tmp_path / "ws")
    await orch.start_run(run.id, [TaskStep(agent_role=AgentRole.BACKEND, title="Implement API")])

    decisions = list(
        (
            await db_session.execute(
                select(AdaptiveDecision).where(
                    AdaptiveDecision.run_id == run.id,
                    AdaptiveDecision.decision_type == "failure_diagnosis",
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(decisions) == 1
    assert decisions[0].failure_category == "provider_error"


async def test_classify_failure_and_run_adaptive_decisions_api(client: AsyncClient):
    cf = await client.post(
        "/agents/classify-failure",
        json={"error_message": "Runner unavailable: connection refused"},
    )
    assert cf.status_code == 200
    assert cf.json()["category"] == "runner_unavailable"
    assert cf.json()["should_create_specialist"] is False

    created = (
        await client.post("/runs", json={"project_name": "demo-api", "prompt": "Build a demo API"})
    ).json()
    ad = await client.get(f"/runs/{created['id']}/adaptive-decisions")
    assert ad.status_code == 200
    assert ad.json() == []
