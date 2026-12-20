"""Stage E2 tests: docs/tasks.md parser, role partitioner, sub-task fan-out & orchestrator."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.registry import AgentRegistry
from factory.config import get_settings
from factory.db.models import Artifact, Run, Task
from factory.llm.base import LLMClient, LLMMessage, LLMResponse, LLMUsage
from factory.orchestrator.graph import FactoryOrchestrator
from factory.orchestrator.state import TaskStep
from factory.orchestrator.task_executor import (
    execute_role_subtasks,
    parse_tasks_markdown,
    partition_tasks_for_role,
)
from factory.schemas.common import AgentRole, ArtifactType, RunStatus
from factory.tools.agent_tools import ToolLoopTurn
from factory.tools.workspace import WorkspaceTool

SAMPLE_TASKS_MD = """# Engineering Task Plan

## T1: Core database models and migrations
Create SQLAlchemy models and Alembic setup.

**Files:** `backend/models.py`, `backend/db.py`, `../escape.py`, `docs/forbidden.md`

**Acceptance criteria:**
- Models define primary keys and foreign keys
- Database session factory initializes cleanly

## T2: Service layer and REST endpoints
Implement domain services and FastAPI routers.

**Files:** `backend/services.py`, `backend/routers.py`, `frontend/api/client.ts`

**Acceptance criteria:**
- CRUD endpoints return proper HTTP status codes

## T3: Frontend dashboard views
Build interactive React dashboard pages.

**Files:** `frontend/src/App.tsx`, `frontend/src/pages/Dashboard.tsx`

**Acceptance criteria:**
- Dashboard renders live metrics from the API
"""


def test_parse_tasks_markdown_extracts_tasks_files_and_criteria():
    tasks = parse_tasks_markdown(SAMPLE_TASKS_MD)
    assert [t.id for t in tasks] == ["T1", "T2", "T3"]
    assert tasks[0].title == "Core database models and migrations"
    # Unsafe ../ and docs/ paths must be silently filtered out
    assert tasks[0].files == ["backend/models.py", "backend/db.py"]
    assert len(tasks[0].acceptance_criteria) == 2
    assert tasks[1].files == ["backend/services.py", "backend/routers.py", "frontend/api/client.ts"]
    assert tasks[2].files == ["frontend/src/App.tsx", "frontend/src/pages/Dashboard.tsx"]


def test_partition_tasks_for_role_splits_mixed_tasks_cleanly():
    tasks = parse_tasks_markdown(SAMPLE_TASKS_MD)
    be_tasks = partition_tasks_for_role(tasks, AgentRole.BACKEND)
    fe_tasks = partition_tasks_for_role(tasks, AgentRole.FRONTEND)

    assert [t.id for t in be_tasks] == ["T1", "T2"]
    assert be_tasks[1].files == ["backend/services.py", "backend/routers.py"]

    assert [t.id for t in fe_tasks] == ["T2", "T3"]
    assert fe_tasks[0].files == ["frontend/api/client.ts"]
    assert fe_tasks[1].files == ["frontend/src/App.tsx", "frontend/src/pages/Dashboard.tsx"]


class _DummyOut(BaseModel):
    ok: bool = True


class _CountingBatchAgent(BaseAgent[_DummyOut]):
    """Mock agent that emits 10 unique files per sub-task to prove >25 file scale."""

    role = AgentRole.BACKEND
    system_prompt = "Backend"
    output_schema = _DummyOut

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(llm)
        self.seen_descriptions: list[str] = []

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.task_description

    def to_result(self, parsed: _DummyOut, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="ok", usage=usage)

    async def run(self, ctx: AgentContext) -> AgentResult:
        self.seen_descriptions.append(ctx.task_description)
        wave = len(self.seen_descriptions)
        artifacts = [
            ArtifactSpec(
                name=f"backend/mod_{wave}_{i}.py",
                path=f"backend/mod_{wave}_{i}.py",
                artifact_type=ArtifactType.CODE,
                content=f"WAVE = {wave}\nINDEX = {i}\n",
            )
            for i in range(10)
        ]
        return AgentResult(
            summary=f"Completed wave {wave}",
            artifacts=artifacts,
            usage=LLMUsage(
                prompt_tokens=200,
                completion_tokens=100,
                estimated_cost_usd=Decimal("0.001000"),
            ),
        )


class _NoopLLM(LLMClient):
    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[Any]:
        raise NotImplementedError


async def test_execute_role_subtasks_breaks_25_file_ceiling_and_passes_context(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "ws")
    agent = _CountingBatchAgent(_NoopLLM())
    subtasks = parse_tasks_markdown(
        """# Engineering Task Plan
## T1: Models
**Files:** `backend/m.py`
## T2: Services
**Files:** `backend/s.py`
## T3: Routers
**Files:** `backend/r.py`
"""
    )
    base_ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="nexus",
        prompt="Build Nexus AI",
        task_title="Implement backend",
        workspace_root=str(ws.root),
    )

    result = await execute_role_subtasks(
        agent=agent,
        base_ctx=base_ctx,
        role=AgentRole.BACKEND,
        subtasks=subtasks,
        workspace=ws,
    )

    assert len(result.artifacts) == 30  # Surpasses the single-call MAX_FILES=25 ceiling
    assert result.usage.prompt_tokens == 600
    assert result.usage.completion_tokens == 300
    assert result.usage.estimated_cost_usd == Decimal("0.003000")
    assert result.raw_output["subtasks_executed"] == 3
    assert len(result.raw_output["subtask_execution"]) == 3
    # Wave 2 must see files written by Wave 1
    assert "backend/mod_1_0.py" in agent.seen_descriptions[1]
    assert "Completed wave 1" in agent.seen_descriptions[1]


class _ScriptedToolLLM(LLMClient):
    def __init__(self, turns: list[ToolLoopTurn]) -> None:
        self._turns = list(turns)
        self._idx = 0

    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[BaseModel] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[Any]:
        turn = self._turns[min(self._idx, len(self._turns) - 1)]
        self._idx += 1
        return LLMResponse(
            content=turn.model_dump_json(),
            parsed=turn,
            usage=LLMUsage(
                prompt_tokens=50,
                completion_tokens=20,
                estimated_cost_usd=Decimal("0.000200"),
            ),
            provider="fake",
            model="scripted-tool",
        )


async def test_execute_role_subtasks_integrates_stage_e1_tool_loop(tmp_path: Path):
    ws = WorkspaceTool(tmp_path / "ws")
    llm = _ScriptedToolLLM(
        [
            ToolLoopTurn(
                action="tool_call",
                tool_name="write_file",
                path="frontend/src/a.tsx",
                content="export const A = 1;\n",
            ),
            ToolLoopTurn(action="final_answer", summary="Wrote A"),
            ToolLoopTurn(
                action="tool_call",
                tool_name="write_file",
                path="frontend/src/b.tsx",
                content="export const B = 2;\n",
            ),
            ToolLoopTurn(action="final_answer", summary="Wrote B"),
        ]
    )
    agent = _CountingBatchAgent(llm)
    subtasks = parse_tasks_markdown(
        """# Engineering Task Plan
## T1: Component A
**Files:** `frontend/src/a.tsx`
## T2: Component B
**Files:** `frontend/src/b.tsx`
"""
    )
    ctx = AgentContext(
        run_id="r2",
        task_id="t2",
        project_name="nexus",
        prompt="Build UI",
        task_title="Build UI",
        workspace_root=str(ws.root),
    )

    result = await execute_role_subtasks(
        agent=agent,
        base_ctx=ctx,
        role=AgentRole.FRONTEND,
        subtasks=subtasks,
        workspace=ws,
        use_tool_loop=True,
        tool_loop_max_turns=4,
    )

    assert sorted(a.path for a in result.artifacts) == [
        "frontend/src/a.tsx",
        "frontend/src/b.tsx",
    ]
    assert all(r["mode"] == "tool_loop" for r in result.raw_output["subtask_execution"])
    assert ws.read_text("frontend/src/b.tsx") == "export const B = 2;\n"


class _StaticTechLeadAgent(BaseAgent[_DummyOut]):
    role = AgentRole.TECH_LEAD
    system_prompt = "Tech Lead"
    output_schema = _DummyOut

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _DummyOut, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="ok", usage=usage)

    async def run(self, ctx: AgentContext) -> AgentResult:
        return AgentResult(
            summary="Planned 2 backend tasks",
            artifacts=[
                ArtifactSpec(
                    name="tasks",
                    path="docs/tasks.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=SAMPLE_TASKS_MD,
                )
            ],
            usage=LLMUsage(prompt_tokens=10, completion_tokens=10),
        )


async def test_orchestrator_fans_out_backend_when_per_task_enabled(
    db_session: AsyncSession,
    workspaces_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setenv("PER_TASK_EXECUTION_ENABLED", "true")
    get_settings.cache_clear()

    run = Run(project_name="nexus-e2", prompt="Build Nexus platform")
    db_session.add(run)
    await db_session.commit()

    registry = AgentRegistry()
    registry.register(_StaticTechLeadAgent(_NoopLLM()))
    backend_agent = _CountingBatchAgent(_NoopLLM())
    registry.register(backend_agent)

    orch = FactoryOrchestrator(db_session, registry, workspaces_dir)
    state = await orch.start_run(
        run.id,
        [
            TaskStep(agent_role=AgentRole.TECH_LEAD, title="Plan tasks"),
            TaskStep(agent_role=AgentRole.BACKEND, title="Implement backend"),
        ],
    )

    assert state["status"] == RunStatus.COMPLETED.value
    # SAMPLE_TASKS_MD has 2 backend tasks (T1 and T2) -> 2 waves x 10 files = 20 files
    assert len(backend_agent.seen_descriptions) == 2

    artifacts = list(
        (await db_session.scalars(select(Artifact).where(Artifact.run_id == run.id))).all()
    )
    # 1 docs/tasks.md + 20 backend files = 21 artifacts persisted
    assert len(artifacts) == 21

    be_task = (
        await db_session.scalars(
            select(Task).where(Task.run_id == run.id, Task.agent_role == AgentRole.BACKEND.value)
        )
    ).one()
    assert be_task.prompt_tokens == 400
    assert be_task.completion_tokens == 200
    assert "Executed 2 sub-task(s)" in (be_task.result_summary or "")
