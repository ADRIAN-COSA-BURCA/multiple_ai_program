"""End-to-end build-from-scratch pipeline against SQLite with the offline LLM."""

from sqlalchemy import select

from factory.db.models import Artifact, GateDecision, Run, Task
from factory.llm import FakeLLMClient
from factory.llm.demo import DEMO_RESPONSES, demo_responder
from factory.pipelines import BUILD_NEW_STEPS, DESIGN_REVIEW_GATE, execute_run
from factory.schemas import GateDecisionType, RunStatus, TaskStatus
from factory.tools import GitTool


async def _new_run(db_session) -> str:
    run = Run(project_name="todo-api", prompt="Build a todo API")
    db_session.add(run)
    await db_session.commit()
    return run.id


async def _approve(db_session, run_id: str) -> None:
    db_session.add(
        GateDecision(
            run_id=run_id,
            gate_name=DESIGN_REVIEW_GATE,
            decision=GateDecisionType.APPROVED.value,
        )
    )
    await db_session.commit()


async def _statuses(db_session, run_id: str) -> list[str]:
    stmt = select(Task).where(Task.run_id == run_id).order_by(Task.sequence)
    return [t.status for t in (await db_session.execute(stmt)).scalars()]


async def test_four_agents_build_a_project_with_a_design_gate(tmp_path, db_session):
    llm = FakeLLMClient(fallback=demo_responder)
    run_id = await _new_run(db_session)

    state = await execute_run(db_session, run_id, llm, tmp_path)
    assert state["status"] == RunStatus.AWAITING_APPROVAL.value
    assert state["pending_gate_name"] == DESIGN_REVIEW_GATE
    assert len(llm.calls) == 2  # PM + Architect only; nothing runs past the gate
    workspace = tmp_path / run_id
    assert (workspace / "docs/prd.md").exists()
    assert not (workspace / "docs/tasks.md").exists()

    await _approve(db_session, run_id)
    state = await execute_run(db_session, run_id, llm, tmp_path)
    assert state["status"] == RunStatus.COMPLETED.value
    assert len(llm.calls) == 6
    assert await _statuses(db_session, run_id) == [TaskStatus.COMPLETED.value] * 8

    # Later agents were given the earlier documents.
    assert "# Product Requirements: Demo Todo API" in llm.calls[1][1].content
    assert "# Architecture" in llm.calls[2][1].content
    assert "# Engineering Task Plan" in llm.calls[3][1].content

    arts = list(
        (await db_session.execute(select(Artifact).where(Artifact.run_id == run_id))).scalars()
    )
    assert all(a.version == 1 for a in arts)
    assert len(arts) == 19  # 8 docs + vault_manifest + 5 backend + 2 API contracts + 3 frontend
    compile((workspace / "app/main.py").read_text(), "app/main.py", "exec")

    run = await db_session.get(Run, run_id)
    assert run.prompt_tokens == 600
    assert run.completion_tokens == 300

    if GitTool.is_available():
        assert GitTool(workspace).log() == [
            f"{i:02d} {step.agent_role.value}: {step.title}"
            for i, step in enumerate(BUILD_NEW_STEPS, start=1)
        ]


async def test_failed_backend_step_can_be_retried_without_redoing_earlier_work(
    tmp_path, db_session
):
    empty_backend = {"summary": "nothing", "files": [], "run_instructions": ""}
    llm = FakeLLMClient(
        responses=[
            DEMO_RESPONSES["PRDOutput"],
            DEMO_RESPONSES["ArchitectureOutput"],
            DEMO_RESPONSES["TaskPlanOutput"],
            empty_backend,
            empty_backend,
        ],
        fallback=demo_responder,
    )
    run_id = await _new_run(db_session)
    await execute_run(db_session, run_id, llm, tmp_path)
    await _approve(db_session, run_id)

    state = await execute_run(db_session, run_id, llm, tmp_path)
    assert state["status"] == RunStatus.FAILED.value
    assert (await _statuses(db_session, run_id))[4] == TaskStatus.FAILED.value
    assert not (tmp_path / run_id / "app").exists()

    # Retry: only the backend step runs again, now with a valid answer.
    state = await execute_run(db_session, run_id, llm, tmp_path)
    assert state["status"] == RunStatus.COMPLETED.value
    assert len(llm.calls) == 8
    assert (tmp_path / run_id / "app/main.py").exists()
