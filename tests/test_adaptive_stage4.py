"""AAIE Stage 4 tests: Evidence-based metrics minimum-sample rules & safe Backend || Frontend parallelism."""

from __future__ import annotations

import asyncio
import time
from decimal import Decimal
from pathlib import Path

import pytest
from httpx import AsyncClient
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.adaptive.metrics import get_profile_performance, list_all_performance_summaries
from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.registry import AgentRegistry
from factory.config import get_settings
from factory.db.models import AdaptiveDecision, Run, SpecialistMetric
from factory.llm.base import LLMUsage
from factory.llm.fake import FakeLLMClient
from factory.orchestrator.graph import FactoryOrchestrator
from factory.orchestrator.state import TaskStep
from factory.schemas.common import AgentRole, ArtifactType, RunStatus


class _SimpleOut(BaseModel):
    ok: bool = True


class _TimedAgent(BaseAgent[_SimpleOut]):
    output_schema = _SimpleOut
    system_prompt = "TIMED"

    def __init__(
        self,
        llm,
        role: AgentRole,
        files: list[tuple[str, str]],
        delay: float = 0.15,
        tracker: dict[str, int] | None = None,
    ):
        super().__init__(llm)
        self.role = role
        self._files = files
        self._delay = delay
        self._tracker = tracker

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _SimpleOut, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="ok", usage=usage)

    async def run(self, ctx: AgentContext) -> AgentResult:
        if self._tracker is not None:
            self._tracker["active"] = self._tracker.get("active", 0) + 1
            self._tracker["max_concurrent"] = max(
                self._tracker.get("max_concurrent", 0), self._tracker["active"]
            )
        try:
            await asyncio.sleep(self._delay)
        finally:
            if self._tracker is not None:
                self._tracker["active"] -= 1
        return AgentResult(
            summary=f"{self.role.value} done",
            artifacts=[
                ArtifactSpec(name=p, path=p, artifact_type=ArtifactType.CODE, content=content)
                for p, content in self._files
            ],
            usage=LLMUsage(prompt_tokens=20, completion_tokens=10, estimated_cost_usd=Decimal("0.001000")),
        )


async def test_performance_aggregator_enforces_minimum_sample_threshold(db_session: AsyncSession):
    run = Run(project_name="perf-test", prompt="test", mode="build_new", status="completed")
    db_session.add(run)
    await db_session.commit()

    # 2 samples (< 3) -> insufficient_evidence, no inflated pass rate
    for _ in range(2):
        db_session.add(
            SpecialistMetric(
                profile_key="python_backend",
                run_id=run.id,
                verified_passed=True,
                prompt_tokens=100,
                completion_tokens=50,
                estimated_cost_usd=Decimal("0.002000"),
                duration_ms=400,
            )
        )
    await db_session.commit()

    under = await get_profile_performance(db_session, "python_backend")
    assert under.sample_count == 2
    assert under.sufficient_evidence is False
    assert under.evidence_label == "insufficient_evidence"
    assert under.verified_pass_rate is None

    # 3rd sample (>= 3) -> proven with real pass rate & cost per success
    db_session.add(
        SpecialistMetric(
            profile_key="python_backend",
            run_id=run.id,
            verified_passed=True,
            prompt_tokens=100,
            completion_tokens=50,
            estimated_cost_usd=Decimal("0.002000"),
            duration_ms=700,
        )
    )
    await db_session.commit()

    proven = await get_profile_performance(db_session, "python_backend")
    assert proven.sample_count == 3
    assert proven.sufficient_evidence is True
    assert proven.evidence_label == "proven"
    assert proven.verified_pass_rate == 1.0
    assert proven.cost_per_success_usd == Decimal("0.002000")

    all_summaries = await list_all_performance_summaries(db_session)
    assert len(all_summaries) == 1


async def test_parallel_backend_and_frontend_runs_concurrently_and_blocks_collisions(
    db_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("ADAPTIVE_AGENTS_ENABLED", "true")
    monkeypatch.setenv("ADAPTIVE_AGENTS_MODE", "controlled_auto")
    monkeypatch.setenv("ADAPTIVE_PARALLEL_EXECUTION_ENABLED", "true")
    monkeypatch.setenv("ADAPTIVE_MAX_WORKERS_PER_RUN", "2")
    get_settings.cache_clear()

    # 1. Disjoint Backend || Frontend succeeds concurrently
    run = Run(project_name="par-ok", prompt="Full-stack app", mode="build_new", status="pending")
    db_session.add(run)
    await db_session.commit()

    tracker = {"active": 0, "max_concurrent": 0}
    be = _TimedAgent(
        FakeLLMClient(),
        AgentRole.BACKEND,
        [("backend/main.py", "print('ok')")],
        delay=0.1,
        tracker=tracker,
    )
    fe = _TimedAgent(
        FakeLLMClient(),
        AgentRole.FRONTEND,
        [("frontend/index.html", "<h1>Hi</h1>")],
        delay=0.1,
        tracker=tracker,
    )
    orch = FactoryOrchestrator(db_session, AgentRegistry([be, fe]), tmp_path / "ws1")

    final_state = await orch.start_run(
        run.id,
        [
            TaskStep(agent_role=AgentRole.BACKEND, title="Implement backend"),
            TaskStep(agent_role=AgentRole.FRONTEND, title="Implement frontend"),
        ],
    )

    assert final_state["status"] == RunStatus.COMPLETED.value
    # Deterministic proof that Backend and Frontend executed concurrently inside asyncio.gather
    assert tracker["max_concurrent"] == 2
    assert (tmp_path / "ws1" / run.id / "backend" / "main.py").is_file()
    assert (tmp_path / "ws1" / run.id / "frontend" / "index.html").is_file()

    decisions = list(
        (
            await db_session.execute(
                select(AdaptiveDecision).where(
                    AdaptiveDecision.run_id == run.id,
                    AdaptiveDecision.decision_type == "parallel_execution",
                )
            )
        )
        .scalars()
        .all()
    )
    assert len(decisions) == 1

    # 2. Overlapping file path between Backend & Frontend is caught & blocked safely!
    run_bad = Run(project_name="par-clash", prompt="Clash", mode="build_new", status="pending")
    db_session.add(run_bad)
    await db_session.commit()

    be_clash = _TimedAgent(FakeLLMClient(), AgentRole.BACKEND, [("shared/config.json", "{}")], delay=0.02)
    fe_clash = _TimedAgent(FakeLLMClient(), AgentRole.FRONTEND, [("shared/config.json", "{}")], delay=0.02)
    orch2 = FactoryOrchestrator(db_session, AgentRegistry([be_clash, fe_clash]), tmp_path / "ws2")
    bad_state = await orch2.start_run(
        run_bad.id,
        [
            TaskStep(agent_role=AgentRole.BACKEND, title="Backend"),
            TaskStep(agent_role=AgentRole.FRONTEND, title="Frontend"),
        ],
    )
    assert bad_state["status"] == RunStatus.FAILED.value
    assert "Parallel collision" in (bad_state.get("error") or "")


async def test_performance_api_endpoints(client: AsyncClient):
    summary = await client.get("/agents/performance/summary")
    assert summary.status_code == 200
    assert summary.json() == []

    single = await client.get("/agents/performance/python_backend")
    assert single.status_code == 200
    assert single.json()["evidence_label"] == "insufficient_evidence"
