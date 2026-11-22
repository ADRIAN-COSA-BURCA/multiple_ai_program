"""Runs and human gate decision endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from factory.db.models import GateDecision, Run, Task
from factory.db.session import get_session
from factory.schemas import (
    GateDecisionRead,
    GateDecisionSubmit,
    RunCreate,
    RunDetailRead,
    RunRead,
    RunStatus,
)

router = APIRouter(prefix="/runs", tags=["runs"])


@router.post("", response_model=RunRead, status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: RunCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Run:
    run = Run(
        project_name=payload.project_name,
        prompt=payload.prompt,
        mode=payload.mode.value,
        status=RunStatus.PENDING.value,
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return run


@router.get("", response_model=list[RunRead])
async def list_runs(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Run]:
    stmt = select(Run).order_by(Run.created_at.desc())
    return list((await session.execute(stmt)).scalars().all())


@router.get("/{run_id}", response_model=RunDetailRead)
async def get_run(
    run_id: UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Run:
    stmt = (
        select(Run)
        .where(Run.id == str(run_id))
        .options(
            selectinload(Run.tasks),
            selectinload(Run.artifacts),
            selectinload(Run.gate_decisions),
        )
    )
    run = (await session.execute(stmt)).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return run


@router.post(
    "/{run_id}/gates",
    response_model=GateDecisionRead,
    status_code=status.HTTP_201_CREATED,
)
async def submit_gate_decision(
    run_id: UUID,
    payload: GateDecisionSubmit,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GateDecision:
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    if payload.task_id is not None:
        task = await session.get(Task, str(payload.task_id))
        if task is None or task.run_id != run.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Task not found in this run"
            )

    decision = GateDecision(
        run_id=run.id,
        task_id=str(payload.task_id) if payload.task_id else None,
        gate_name=payload.gate_name,
        decision=payload.decision.value,
        comment=payload.comment,
        decided_by=payload.decided_by,
    )
    session.add(decision)
    await session.commit()
    await session.refresh(decision)
    return decision
