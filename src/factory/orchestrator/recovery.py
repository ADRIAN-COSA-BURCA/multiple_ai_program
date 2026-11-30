"""Startup recovery: mark runs/tasks left in 'running' after a crash or restart as 'failed'."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.db.base import utcnow
from factory.db.models import Run, Task
from factory.schemas.common import RunStatus, TaskStatus


async def recover_interrupted_runs(session: AsyncSession) -> int:
    """Transition any orphaned 'running' runs and tasks to 'failed' so they can be retried."""
    stmt = select(Run).where(Run.status == RunStatus.RUNNING.value)
    orphaned_runs = list((await session.execute(stmt)).scalars().all())
    orphaned_tasks = list(
        (
            await session.execute(
                select(Task).where(Task.status == TaskStatus.RUNNING.value)
            )
        )
        .scalars()
        .all()
    )
    if not orphaned_runs and not orphaned_tasks:
        return 0

    now = utcnow()
    for run in orphaned_runs:
        run.status = RunStatus.FAILED.value

    for task in orphaned_tasks:
        task.status = TaskStatus.FAILED.value
        task.result_summary = "Interrupted by API restart; click Retry Failed Step to resume."
        task.finished_at = now

    await session.commit()
    return len(orphaned_runs)
