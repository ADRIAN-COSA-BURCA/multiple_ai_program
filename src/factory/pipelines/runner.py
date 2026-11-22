"""Glue between a stored run and the orchestrator: pick the pipeline and execute it."""

import logging
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.db.models import Run, Task
from factory.llm.base import LLMClient
from factory.orchestrator import FactoryOrchestrator, OrchestratorState, TaskStep
from factory.pipelines.build_new import BUILD_NEW_STEPS, build_registry
from factory.schemas.common import RunMode, RunStatus

logger = logging.getLogger(__name__)


class PipelineNotAvailableError(ValueError):
    """Raised when a run mode has no pipeline yet."""


def steps_for(mode: str) -> list[TaskStep]:
    if mode == RunMode.BUILD_NEW.value:
        return BUILD_NEW_STEPS
    raise PipelineNotAvailableError(f"No pipeline is available yet for mode '{mode}'")


def gate_names_for(mode: str) -> set[str]:
    return {step.gate_after for step in steps_for(mode) if step.gate_after}


async def execute_run(
    session: AsyncSession, run_id: str, llm: LLMClient, workspaces_dir: Path
) -> OrchestratorState:
    """Start a new run, or continue one that is paused at a gate or has failed."""
    run = await session.get(Run, run_id)
    if run is None:
        raise LookupError(f"Run not found: {run_id}")

    steps = steps_for(run.mode)
    orchestrator = FactoryOrchestrator(
        session, build_registry(llm), workspaces_dir, git_commits=True
    )
    task_count = (
        await session.execute(select(func.count()).select_from(Task).where(Task.run_id == run_id))
    ).scalar_one()
    if task_count == 0:
        return await orchestrator.start_run(run_id, steps)
    return await orchestrator.resume_run(run_id, steps, retry_failed=True)


async def execute_run_in_background(
    run_id: str,
    session_factory: async_sessionmaker[AsyncSession],
    llm: LLMClient,
    workspaces_dir: Path,
) -> None:
    """Background-task entry point: owns its session and never lets a run hang in 'running'."""
    try:
        async with session_factory() as session:
            await execute_run(session, run_id, llm, workspaces_dir)
    except Exception:
        logger.exception("Run %s crashed outside a task", run_id)
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is not None and run.status == RunStatus.RUNNING.value:
                run.status = RunStatus.FAILED.value
                await session.commit()
