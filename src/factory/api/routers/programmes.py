"""Stage E3 — Multi-Stage Enterprise Programme Mode API router."""

from __future__ import annotations

import re
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from factory.api.deps import get_current_user
from factory.db.base import utcnow
from factory.db.models import Programme, ProgrammeStage, Run, User
from factory.db.session import get_session
from factory.schemas.common import RunMode, RunStatus
from factory.schemas.programme import (
    DEFAULT_GATE_CHECKS,
    ParsePlanRequest,
    ParsePlanResponse,
    ProgrammeCreate,
    ProgrammeDetailRead,
    ProgrammeStageCreate,
    ProgrammeStageRead,
    ProgrammeSummaryRead,
    StageApproveRequest,
    StageDraft,
    StageLaunchRequest,
    StageLaunchResponse,
)

router = APIRouter(prefix="/programmes", tags=["programmes"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
CurrentUserDep = Annotated[User | None, Depends(get_current_user)]

_STAGE_HEADING_RE = re.compile(
    r"^#{2,3}\s+(?:Stage\s+)?(\d+)\s*[:\-–—.]\s*(.+?)\s*$",
    re.MULTILINE | re.IGNORECASE,
)
_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _make_workspace_slug(name: str) -> str:
    base = _SLUG_RE.sub("-", name.lower()).strip("-")[:48] or "programme"
    return f"prog-{uuid.uuid4().hex[:8]}-{base}"


def parse_stages_markdown(markdown: str) -> list[StageDraft]:
    """Deterministically parse a multi-stage markdown plan (`stages.md`) into StageDraft items."""
    if not markdown or not markdown.strip():
        return []

    matches = list(_STAGE_HEADING_RE.finditer(markdown))
    if not matches:
        return []

    drafts: list[StageDraft] = []
    seen_nums: set[int] = set()
    for idx, m in enumerate(matches):
        raw_num = int(m.group(1))
        title = m.group(2).strip()
        stage_num = raw_num if raw_num >= 1 and raw_num not in seen_nums else len(drafts) + 1
        seen_nums.add(stage_num)

        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown)
        body = markdown[start:end].strip()

        expected_outputs: list[str] = []
        for line in body.splitlines():
            s = line.strip()
            if s.startswith(("-", "*")) and len(s) > 2:
                item = s.lstrip("-* ").strip()
                if item and len(expected_outputs) < 12:
                    expected_outputs.append(item[:180])

        drafts.append(
            StageDraft(
                stage_number=stage_num,
                title=title[:200],
                goal=body[:6000],
                expected_outputs=expected_outputs,
            )
        )

    drafts.sort(key=lambda d: d.stage_number)
    return drafts


def _assert_can_access(programme: Programme, current_user: User | None) -> None:
    if current_user is None:
        return
    if current_user.role == "admin":
        return
    if programme.owner_user_id and programme.owner_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this programme.",
        )


def _stage_to_read(
    stage: ProgrammeStage, run_status_map: dict[str, str]
) -> ProgrammeStageRead:
    checks = {**DEFAULT_GATE_CHECKS, **(stage.gate_checks_json or {})}
    return ProgrammeStageRead(
        id=stage.id,
        programme_id=stage.programme_id,
        stage_number=stage.stage_number,
        title=stage.title,
        goal=stage.goal,
        expected_outputs=list(stage.expected_outputs_json or []),
        gate_checks=checks,
        status=stage.status,
        run_id=stage.run_id,
        run_status=run_status_map.get(stage.run_id) if stage.run_id else None,
        summary=stage.summary,
        approved_by=stage.approved_by,
        approved_at=stage.approved_at,
        created_at=stage.created_at,
        updated_at=stage.updated_at,
    )


async def _load_programme_detail(
    session: SessionDep, programme_id: str, current_user: User | None
) -> tuple[Programme, ProgrammeDetailRead]:
    stmt = (
        select(Programme)
        .where(Programme.id == programme_id)
        .options(selectinload(Programme.stages))
    )
    prog = (await session.scalars(stmt)).first()
    if prog is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Programme not found")
    _assert_can_access(prog, current_user)

    run_ids = [s.run_id for s in prog.stages if s.run_id]
    run_status_map: dict[str, str] = {}
    if run_ids:
        rows = (await session.execute(select(Run.id, Run.status).where(Run.id.in_(run_ids)))).all()
        run_status_map = {r[0]: r[1] for r in rows}

    stages_read = [_stage_to_read(s, run_status_map) for s in prog.stages]
    approved_count = sum(1 for s in prog.stages if s.status == "approved")
    detail = ProgrammeDetailRead(
        id=prog.id,
        name=prog.name,
        description=prog.description,
        workspace_slug=prog.workspace_slug,
        status=prog.status,
        total_stages=len(prog.stages),
        approved_stages=approved_count,
        master_plan_md=prog.master_plan_md,
        stages=stages_read,
        created_at=prog.created_at,
        updated_at=prog.updated_at,
    )
    return prog, detail


@router.post("/parse-plan", response_model=ParsePlanResponse)
async def parse_plan(payload: ParsePlanRequest) -> ParsePlanResponse:
    """Zero-token deterministic parser for pasted multi-stage `stages.md` plans."""
    return ParsePlanResponse(stages=parse_stages_markdown(payload.markdown))


@router.get("", response_model=list[ProgrammeSummaryRead])
async def list_programmes(
    session: SessionDep,
    current_user: CurrentUserDep,
) -> list[ProgrammeSummaryRead]:
    stmt = (
        select(Programme)
        .options(selectinload(Programme.stages))
        .order_by(Programme.created_at.desc())
    )
    if current_user is not None and current_user.role != "admin":
        stmt = stmt.where(Programme.owner_user_id == current_user.id)
    programmes = list((await session.scalars(stmt)).all())
    return [
        ProgrammeSummaryRead(
            id=p.id,
            name=p.name,
            description=p.description,
            workspace_slug=p.workspace_slug,
            status=p.status,
            total_stages=len(p.stages),
            approved_stages=sum(1 for s in p.stages if s.status == "approved"),
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in programmes
    ]


@router.post("", response_model=ProgrammeDetailRead, status_code=status.HTTP_201_CREATED)
async def create_programme(
    payload: ProgrammeCreate,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> ProgrammeDetailRead:
    prog = Programme(
        name=payload.name.strip(),
        description=payload.description.strip(),
        workspace_slug=_make_workspace_slug(payload.name),
        owner_user_id=current_user.id if current_user else None,
        status="draft",
        master_plan_md=payload.master_plan_md,
    )
    session.add(prog)
    await session.flush()

    ordered = sorted(payload.stages, key=lambda s: s.stage_number)
    for idx, draft in enumerate(ordered, start=1):
        session.add(
            ProgrammeStage(
                programme_id=prog.id,
                stage_number=idx,
                title=draft.title.strip(),
                goal=draft.goal.strip(),
                expected_outputs_json=list(draft.expected_outputs),
                gate_checks_json=dict(DEFAULT_GATE_CHECKS),
                status="pending",
            )
        )
    await session.commit()
    _, detail = await _load_programme_detail(session, prog.id, current_user)
    return detail


@router.get("/{programme_id}", response_model=ProgrammeDetailRead)
async def get_programme(
    programme_id: str,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> ProgrammeDetailRead:
    _, detail = await _load_programme_detail(session, programme_id, current_user)
    return detail


@router.post(
    "/{programme_id}/stages",
    response_model=ProgrammeStageRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_stage(
    programme_id: str,
    payload: ProgrammeStageCreate,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> ProgrammeStageRead:
    prog, _ = await _load_programme_detail(session, programme_id, current_user)
    next_num = max((s.stage_number for s in prog.stages), default=0) + 1
    stage = ProgrammeStage(
        programme_id=prog.id,
        stage_number=next_num,
        title=payload.title.strip(),
        goal=payload.goal.strip(),
        expected_outputs_json=list(payload.expected_outputs),
        gate_checks_json=dict(DEFAULT_GATE_CHECKS),
        status="pending",
    )
    session.add(stage)
    await session.commit()
    await session.refresh(stage)
    return _stage_to_read(stage, {})


@router.post("/{programme_id}/stages/{stage_id}/launch", response_model=StageLaunchResponse)
async def launch_stage(
    programme_id: str,
    stage_id: str,
    payload: StageLaunchRequest,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> StageLaunchResponse:
    """Launch a stage as a Factory Run sharing the programme's workspace directory.

    Enforces the sequential enterprise stage gate: Stage N cannot launch until
    Stage N-1 is explicitly approved.
    """
    prog, _ = await _load_programme_detail(session, programme_id, current_user)
    stage = next((s for s in prog.stages if s.id == stage_id), None)
    if stage is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stage not found")

    if stage.stage_number > 1:
        prev = next((s for s in prog.stages if s.stage_number == stage.stage_number - 1), None)
        if prev is not None and prev.status != "approved":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Cannot launch Stage {stage.stage_number} before Stage "
                    f"{prev.stage_number} ({prev.title}) is approved."
                ),
            )

    target_dir = f"programmes/{prog.workspace_slug}"
    mode = RunMode.BUILD_NEW.value if stage.stage_number == 1 else RunMode.INGEST_EXISTING.value

    prior_summaries = [
        f"- Stage {s.stage_number} ({s.title}): {s.summary or 'Approved'}"
        for s in prog.stages
        if s.stage_number < stage.stage_number and s.status == "approved"
    ]
    prompt_parts = [
        f"# Enterprise Programme: {prog.name}",
        f"## Active Stage {stage.stage_number}: {stage.title}",
        stage.goal or f"Implement Stage {stage.stage_number}: {stage.title}",
    ]
    if stage.expected_outputs_json:
        outputs_md = "\n".join(f"- {item}" for item in stage.expected_outputs_json)
        prompt_parts.append(f"## Expected Stage Deliverables\n{outputs_md}")
    if prior_summaries:
        prompt_parts.append(
            "## Already Completed & Approved Prior Stages (DO NOT BREAK)\n"
            + "\n".join(prior_summaries)
        )
    if prog.master_plan_md.strip():
        master_excerpt = prog.master_plan_md.strip()[:8000]
        prompt_parts.append(f"## Master Architecture Plan (Context)\n{master_excerpt}")

    project_label = f"{prog.name[:70]} — Stage {stage.stage_number}"
    run = Run(
        project_name=project_label[:100],
        prompt="\n\n".join(prompt_parts),
        mode=mode,
        workspace_profile=payload.workspace_profile or "dynamic-web",
        owner_user_id=current_user.id if current_user else prog.owner_user_id,
        target_dir=target_dir,
        status=RunStatus.PENDING.value,
    )
    session.add(run)
    await session.flush()

    stage.run_id = run.id
    stage.status = "running"
    if prog.status == "draft":
        prog.status = "in_progress"
    await session.commit()
    await session.refresh(stage)

    return StageLaunchResponse(
        stage=_stage_to_read(stage, {run.id: run.status}),
        run_id=run.id,
        target_dir=target_dir,
        mode=mode,
    )


@router.post("/{programme_id}/stages/{stage_id}/approve", response_model=ProgrammeDetailRead)
async def approve_stage(
    programme_id: str,
    stage_id: str,
    payload: StageApproveRequest,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> ProgrammeDetailRead:
    """Record 5-gate verification checklist and mark a stage as approved."""
    prog, _ = await _load_programme_detail(session, programme_id, current_user)
    stage = next((s for s in prog.stages if s.id == stage_id), None)
    if stage is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stage not found")

    merged_checks = {
        **DEFAULT_GATE_CHECKS,
        **(stage.gate_checks_json or {}),
        **payload.gate_checks,
        "human_approved": True,
    }
    stage.gate_checks_json = merged_checks
    stage.status = "approved"
    if payload.summary is not None:
        stage.summary = payload.summary.strip()
    stage.approved_by = current_user.email if current_user else "human"
    stage.approved_at = utcnow()

    if prog.stages and all(s.status == "approved" for s in prog.stages):
        prog.status = "completed"
    elif prog.status == "draft":
        prog.status = "in_progress"

    await session.commit()
    _, detail = await _load_programme_detail(session, programme_id, current_user)
    return detail


@router.delete("/{programme_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_programme(
    programme_id: str,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> None:
    prog, _ = await _load_programme_detail(session, programme_id, current_user)
    await session.delete(prog)
    await session.commit()
