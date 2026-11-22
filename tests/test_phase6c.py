"""Tests for Phase 6C: startup recovery of interrupted runs and SecurityReviewerAgent."""

from factory.agents import AgentContext, SecurityReviewerAgent
from factory.config import Settings
from factory.db.models import Run, Task
from factory.llm import create_llm_client
from factory.orchestrator import recover_interrupted_runs
from factory.schemas import AgentRole, RunStatus, TaskStatus
from factory.tools import WorkspaceTool


async def test_recover_interrupted_runs_marks_orphans_failed(db_session):
    stuck_run = Run(project_name="stuck-api", prompt="build", status=RunStatus.RUNNING.value)
    done_run = Run(project_name="done-api", prompt="build", status=RunStatus.COMPLETED.value)
    db_session.add_all([stuck_run, done_run])
    await db_session.flush()

    stuck_task = Task(
        run_id=stuck_run.id,
        agent_role=AgentRole.BACKEND.value,
        title="Implement backend",
        sequence=3,
        status=TaskStatus.RUNNING.value,
    )
    ok_task = Task(
        run_id=stuck_run.id,
        agent_role=AgentRole.PRODUCT_MANAGER.value,
        title="Write PRD",
        sequence=0,
        status=TaskStatus.COMPLETED.value,
    )
    db_session.add_all([stuck_task, ok_task])
    await db_session.commit()

    recovered = await recover_interrupted_runs(db_session)
    assert recovered == 1

    await db_session.refresh(stuck_run)
    await db_session.refresh(done_run)
    await db_session.refresh(stuck_task)
    await db_session.refresh(ok_task)

    assert stuck_run.status == RunStatus.FAILED.value
    assert stuck_task.status == TaskStatus.FAILED.value
    assert "Interrupted by API restart" in (stuck_task.result_summary or "")
    assert stuck_task.finished_at is not None
    assert ok_task.status == TaskStatus.COMPLETED.value
    assert done_run.status == RunStatus.COMPLETED.value


async def test_security_reviewer_reads_workspace_files_and_renders_report(tmp_path):
    ws = WorkspaceTool(tmp_path / "run-sec")
    ws.write_text("app/main.py", "from fastapi import FastAPI\napp = FastAPI()\n")

    llm = create_llm_client(Settings(llm_provider="fake"))
    agent = SecurityReviewerAgent(llm)
    ctx = AgentContext(
        run_id="r1",
        task_id="t6",
        project_name="todo-api",
        prompt="Build a todo API",
        task_title="Security review",
        workspace_root=str(ws.root),
    )
    result = await agent.run(ctx)

    assert "[LOW risk]" in result.summary
    assert [a.path for a in result.artifacts] == ["docs/security_review.md"]
    assert "# Security Review" in result.artifacts[0].content
    assert "app/main.py" in llm.calls[0][1].content
