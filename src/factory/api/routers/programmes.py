"""Stage E3 + Upgrade K1 — Autonomous Multi-Stage Enterprise Programme Mode API."""

from __future__ import annotations

import asyncio
import json
import logging
import re
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from factory.api.deps import get_current_user, get_llm_client, get_session_factory
from factory.config import Settings, get_settings
from factory.db.base import utcnow
from factory.db.models import Artifact, Programme, ProgrammeStage, Run, Task, User
from factory.db.session import get_session
from factory.llm.base import LLMClient
from factory.pipelines import execute_run
from factory.schemas.common import AgentRole, RunMode, RunStatus, TaskStatus
from factory.schemas.programme import (
    DEFAULT_GATE_CHECKS,
    ParsePlanRequest,
    ParsePlanResponse,
    ProgrammeCreate,
    ProgrammeDetailRead,
    ProgrammeDossierResponse,
    ProgrammeStageCreate,
    ProgrammeStageRead,
    ProgrammeSummaryRead,
    StageApproveRequest,
    StageDraft,
    StageLaunchRequest,
    StageLaunchResponse,
    StageRollbackResponse,
    StageSmokeTestRequest,
)
from factory.tools.git import GitError, GitTool
from factory.tools.smoke_tester import SmokeTestResult, run_stage_smoke_test
from factory.tools.workspace import resolve_run_workspace_path

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/programmes", tags=["programmes"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]
CurrentUserDep = Annotated[User | None, Depends(get_current_user)]

_STAGE_HEADING_RE = re.compile(
    r"^#{2,3}\s+(?:Stage\s+)?(\d+)\s*[:\-–—.]\s*(.+?)\s*$",
    re.MULTILINE | re.IGNORECASE,
)
_SLUG_RE = re.compile(r"[^a-z0-9]+")
_PASSED_TESTS_RE = re.compile(r"(\d+)\s+(?:tests?\s+)?passed", re.IGNORECASE)


def _extract_passed_test_count(text: str | None) -> int | None:
    if not text:
        return None
    m = _PASSED_TESTS_RE.search(text)
    return int(m.group(1)) if m else None


def _stage_tag_name(stage_number: int) -> str:
    return f"stage-{stage_number:02d}"


def _make_workspace_slug(name: str) -> str:
    base = _SLUG_RE.sub("-", name.lower()).strip("-")[:48] or "programme"
    return f"prog-{uuid.uuid4().hex[:8]}-{base}"


def _programme_workspace_path(settings: Settings, prog: Programme) -> Path:
    return resolve_run_workspace_path(
        Path(settings.workspaces_dir),
        prog.id,
        target_dir=f"programmes/{prog.workspace_slug}",
    )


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
    if current_user is None or current_user.role == "admin":
        return
    if programme.owner_user_id and programme.owner_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this programme.",
        )


async def _compute_run_gate_evidence(
    session: AsyncSession, run_id: str
) -> tuple[dict[str, bool], dict[str, str], int | None]:
    """Derive 4/5 automated gate checks, evidence, and QA passing test count from a Run."""
    tasks = list((await session.scalars(select(Task).where(Task.run_id == run_id))).all())
    artifacts = list(
        (await session.scalars(select(Artifact).where(Artifact.run_id == run_id))).all()
    )

    checks: dict[str, bool] = {}
    evidence: dict[str, str] = {}
    passed_count: int | None = None

    if artifacts:
        checks["artifacts_verified"] = True
        evidence["artifacts_verified"] = f"{len(artifacts)} artifact(s) persisted"

    qa_tasks = [t for t in tasks if t.agent_role == AgentRole.QA.value]
    if qa_tasks:
        passed_count = _extract_passed_test_count(qa_tasks[-1].result_summary)
    if qa_tasks and all(t.status == TaskStatus.COMPLETED.value for t in qa_tasks):
        checks["tests_passed"] = True
        evidence["tests_passed"] = (qa_tasks[-1].result_summary or "QA checks passed")[:120]

    contract_arts = [
        a for a in artifacts if a.name in ("api_contract_ts", "api_contract_json", "db_contract")
    ]
    if contract_arts:
        checks["contracts_synced"] = True
        names = ", ".join(sorted({a.name for a in contract_arts}))
        evidence["contracts_synced"] = f"Synced: {names}"

    sec_tasks = [t for t in tasks if t.agent_role == AgentRole.SECURITY.value]
    if sec_tasks and all(t.status == TaskStatus.COMPLETED.value for t in sec_tasks):
        checks["security_reviewed"] = True
        evidence["security_reviewed"] = (
            sec_tasks[-1].result_summary or "Security audit completed"
        )[:120]

    return checks, evidence, passed_count


async def _run_stage_pipeline_bg(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str,
    llm: LLMClient,
    workspaces_dir: Path,
) -> None:
    """Execute a stage's linked Run in the background (errors persist on Run/Task)."""
    try:
        async with session_factory() as session:
            await execute_run(
                session,
                run_id,
                llm,
                workspaces_dir,
                git_commits=True,
                retry_failed=False,
            )
    except Exception:
        logger.exception("Background stage pipeline run %s failed", run_id)


def _stage_to_read(
    stage: ProgrammeStage,
    run_status_map: dict[str, str],
    evidence_map: dict[str, dict[str, str]],
    existing_tags: set[str],
    regression_map: dict[str, tuple[int | None, int | None, bool, str | None]] | None = None,
) -> ProgrammeStageRead:
    checks = {**DEFAULT_GATE_CHECKS, **(stage.gate_checks_json or {})}
    expected_tag = _stage_tag_name(stage.stage_number)
    t_cnt, b_cnt, reg_det, reg_warn = (regression_map or {}).get(
        stage.id, (None, None, False, None)
    )
    return ProgrammeStageRead(
        id=stage.id,
        programme_id=stage.programme_id,
        stage_number=stage.stage_number,
        title=stage.title,
        goal=stage.goal,
        expected_outputs=list(stage.expected_outputs_json or []),
        gate_checks=checks,
        auto_gate_evidence=evidence_map.get(stage.id, {}),
        git_tag=expected_tag if expected_tag in existing_tags else None,
        tests_passed_count=t_cnt,
        baseline_tests_expected=b_cnt,
        regression_detected=reg_det,
        regression_warning=reg_warn,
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
    session: SessionDep,
    programme_id: str,
    current_user: User | None,
    settings: Settings | None = None,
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

    # K1 + K4: Live sync stage status, auto-populate verified gates & check regression baseline
    evidence_map: dict[str, dict[str, str]] = {}
    regression_map: dict[str, tuple[int | None, int | None, bool, str | None]] = {}
    running_baseline: int | None = None
    dirty = False

    for stage in sorted(prog.stages, key=lambda s: s.stage_number):
        passed_cnt: int | None = None
        auto_checks: dict[str, bool] = {}
        ev: dict[str, str] = {}
        if stage.run_id:
            auto_checks, ev, passed_cnt = await _compute_run_gate_evidence(session, stage.run_id)
            if ev:
                evidence_map[stage.id] = ev

        reg_detected = (
            running_baseline is not None
            and passed_cnt is not None
            and passed_cnt < running_baseline
        )
        reg_warn = (
            f"Regression detected: {passed_cnt} test(s) passed vs. prior approved baseline "
            f"{running_baseline} (-{running_baseline - passed_cnt})."
            if reg_detected and running_baseline is not None and passed_cnt is not None
            else None
        )
        regression_map[stage.id] = (passed_cnt, running_baseline, reg_detected, reg_warn)

        if reg_detected:
            # Block auto-checking tests_passed when a cross-stage regression is detected
            auto_checks.pop("tests_passed", None)

        if stage.run_id and stage.status in ("running", "awaiting_approval"):
            r_status = run_status_map.get(stage.run_id)
            if r_status == RunStatus.COMPLETED.value and stage.status != "awaiting_approval":
                stage.status = "awaiting_approval"
                dirty = True
            elif r_status == RunStatus.FAILED.value and stage.status != "failed":
                stage.status = "failed"
                dirty = True
            if auto_checks:
                current_checks = {**DEFAULT_GATE_CHECKS, **(stage.gate_checks_json or {})}
                merged = {**current_checks}
                for k, v in auto_checks.items():
                    if v and not merged.get(k):
                        merged[k] = True
                if merged != (stage.gate_checks_json or {}):
                    stage.gate_checks_json = merged
                    dirty = True

        if stage.status == "approved" and passed_cnt is not None:
            running_baseline = (
                max(running_baseline, passed_cnt) if running_baseline is not None else passed_cnt
            )

    if dirty:
        await session.commit()

    active_settings = settings or get_settings()
    ws_path = _programme_workspace_path(active_settings, prog)
    existing_tags = set(GitTool(ws_path).list_tags()) if ws_path.is_dir() else set()

    stages_read = [
        _stage_to_read(s, run_status_map, evidence_map, existing_tags, regression_map)
        for s in prog.stages
    ]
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
    settings: Annotated[Settings, Depends(get_settings)],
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
    _, detail = await _load_programme_detail(session, prog.id, current_user, settings)
    return detail


@router.get("/{programme_id}", response_model=ProgrammeDetailRead)
async def get_programme(
    programme_id: str,
    session: SessionDep,
    current_user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProgrammeDetailRead:
    _, detail = await _load_programme_detail(session, programme_id, current_user, settings)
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
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProgrammeStageRead:
    prog, _ = await _load_programme_detail(session, programme_id, current_user, settings)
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
    return _stage_to_read(stage, {}, {}, set())


@router.post("/{programme_id}/stages/{stage_id}/launch", response_model=StageLaunchResponse)
async def launch_stage(
    programme_id: str,
    stage_id: str,
    payload: StageLaunchRequest,
    background: BackgroundTasks,
    session: SessionDep,
    current_user: CurrentUserDep,
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> StageLaunchResponse:
    """Launch a stage as a Factory Run sharing the programme's workspace directory.

    Enforces sequential stage-gate governance (`409` if Stage N-1 is not approved) and,
    when `auto_start=True`, immediately kicks off the pipeline in BackgroundTasks.
    """
    prog, _ = await _load_programme_detail(session, programme_id, current_user, settings)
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
        status=RunStatus.RUNNING.value if payload.auto_start else RunStatus.PENDING.value,
    )
    session.add(run)
    await session.flush()

    stage.run_id = run.id
    stage.status = "running"
    if prog.status == "draft":
        prog.status = "in_progress"
    await session.commit()
    await session.refresh(stage)

    if payload.auto_start:
        background.add_task(
            _run_stage_pipeline_bg,
            session_factory,
            run.id,
            llm,
            Path(settings.workspaces_dir),
        )

    return StageLaunchResponse(
        stage=_stage_to_read(stage, {run.id: run.status}, {}, set()),
        run_id=run.id,
        target_dir=target_dir,
        mode=mode,
        auto_started=payload.auto_start,
    )


@router.post("/{programme_id}/stages/{stage_id}/approve", response_model=ProgrammeDetailRead)
async def approve_stage(
    programme_id: str,
    stage_id: str,
    payload: StageApproveRequest,
    session: SessionDep,
    current_user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProgrammeDetailRead:
    """Record 5-gate verification checklist, create `git tag stage-NN`, and approve stage."""
    prog, _ = await _load_programme_detail(session, programme_id, current_user, settings)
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

    # K1: Tag the shared workspace repository cleanly on stage sign-off
    ws_path = _programme_workspace_path(settings, prog)
    if ws_path.is_dir() and any(ws_path.iterdir()):
        tag_name = _stage_tag_name(stage.stage_number)
        try:
            GitTool(ws_path).create_tag(
                tag_name,
                message=f"Stage {stage.stage_number} approved: {stage.title}",
            )
        except GitError as exc:
            logger.warning("Could not create git tag %s for %s: %s", tag_name, prog.id, exc)

    _, detail = await _load_programme_detail(session, programme_id, current_user, settings)
    return detail


@router.post(
    "/{programme_id}/stages/{stage_id}/rollback",
    response_model=StageRollbackResponse,
)
async def rollback_to_stage(
    programme_id: str,
    stage_id: str,
    session: SessionDep,
    current_user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> StageRollbackResponse:
    """Roll the shared workspace Git repo back to `stage-NN` and reset downstream stages."""
    prog, _ = await _load_programme_detail(session, programme_id, current_user, settings)
    target_stage = next((s for s in prog.stages if s.id == stage_id), None)
    if target_stage is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stage not found")
    if target_stage.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Can only roll back to an approved stage checkpoint.",
        )

    ws_path = _programme_workspace_path(settings, prog)
    tag_name = _stage_tag_name(target_stage.stage_number)
    head_sha: str | None = None
    used_tag: str | None = None
    if ws_path.is_dir():
        git = GitTool(ws_path)
        if tag_name in git.list_tags():
            try:
                head_sha = git.rollback_to_tag(tag_name)
                used_tag = tag_name
            except GitError as exc:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Git rollback to {tag_name} failed: {exc}",
                ) from exc

    reset_nums: list[int] = []
    for st in prog.stages:
        if st.stage_number > target_stage.stage_number:
            st.status = "pending"
            st.run_id = None
            st.summary = None
            st.approved_by = None
            st.approved_at = None
            st.gate_checks_json = dict(DEFAULT_GATE_CHECKS)
            reset_nums.append(st.stage_number)

    prog.status = "in_progress"
    await session.commit()
    _, detail = await _load_programme_detail(session, programme_id, current_user, settings)
    return StageRollbackResponse(
        programme=detail,
        rolled_back_to_stage=target_stage.stage_number,
        git_tag=used_tag,
        head_sha=head_sha,
        reset_stage_numbers=reset_nums,
    )


@router.post(
    "/{programme_id}/stages/{stage_id}/smoke-test",
    response_model=SmokeTestResult,
)
async def smoke_test_stage(
    programme_id: str,
    stage_id: str,
    payload: StageSmokeTestRequest,
    session: SessionDep,
    current_user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> SmokeTestResult:
    """Upgrade K3: Boot stage's docker-compose stack, probe /health, tear down cleanly."""
    prog, _ = await _load_programme_detail(session, programme_id, current_user, settings)
    stage = next((s for s in prog.stages if s.id == stage_id), None)
    if stage is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stage not found")

    ws_path = _programme_workspace_path(settings, prog)
    ws_path.mkdir(parents=True, exist_ok=True)
    result = await asyncio.to_thread(
        run_stage_smoke_test,
        ws_path,
        stage.run_id or stage.id,
        stage_id=stage.id,
        health_path=payload.health_path,
        timeout_seconds=payload.timeout_seconds,
        keep_running=payload.keep_running,
    )

    smoke_file = ws_path / ".factory" / f"smoke_test_stage_{stage.stage_number:02d}.json"
    smoke_file.parent.mkdir(parents=True, exist_ok=True)
    smoke_file.write_text(json.dumps(result.model_dump(), indent=2), encoding="utf-8")

    if result.passed:
        merged = {**DEFAULT_GATE_CHECKS, **(stage.gate_checks_json or {})}
        merged["tests_passed"] = True
        merged["artifacts_verified"] = True
        stage.gate_checks_json = merged
        await session.commit()

    return result


@router.get("/{programme_id}/dossier", response_model=ProgrammeDossierResponse)
async def export_programme_dossier(
    programme_id: str,
    session: SessionDep,
    current_user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProgrammeDossierResponse:
    """Upgrade K4: Export an Executive Programme Delivery Dossier (Markdown)."""
    prog, detail = await _load_programme_detail(session, programme_id, current_user, settings)
    run_ids = [s.run_id for s in prog.stages if s.run_id]
    runs_by_id: dict[str, Run] = {}
    if run_ids:
        rows = list((await session.scalars(select(Run).where(Run.id.in_(run_ids)))).all())
        runs_by_id = {r.id: r for r in rows}

    total_prompt = sum(r.prompt_tokens for r in runs_by_id.values())
    total_comp = sum(r.completion_tokens for r in runs_by_id.values())
    total_cost = sum((r.estimated_cost_usd for r in runs_by_id.values()), Decimal("0.000000"))

    ws_path = _programme_workspace_path(settings, prog)
    pct = (
        round((detail.approved_stages / detail.total_stages) * 100)
        if detail.total_stages > 0
        else 0
    )

    lines: list[str] = [
        f"# Executive Delivery Dossier — {detail.name}",
        "",
        f"- **Programme Status:** `{detail.status.upper()}` ({detail.approved_stages}/"
        f"{detail.total_stages} stages approved — {pct}%)",
        f"- **Shared Workspace Repository:** `workspaces/programmes/{detail.workspace_slug}/`",
        f"- **Total LLM Usage:** {total_prompt:,} input / {total_comp:,} output tokens",
        f"- **Total Estimated Cost:** `${total_cost:.6f}` USD",
        "",
    ]
    if detail.description:
        lines.extend(["## Programme Scope", detail.description, ""])

    lines.extend(
        [
            "## Stage-by-Stage Delivery Matrix",
            "",
            "| Stage | Title | Status | Git Tag | Tests Passed | Regression | 5-Gate Score |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for st in detail.stages:
        passed_gates = sum(1 for v in st.gate_checks.values() if v)
        total_gates = len(st.gate_checks) or 5
        tests_str = str(st.tests_passed_count) if st.tests_passed_count is not None else "—"
        reg_str = "⚠ REGRESSION" if st.regression_detected else "OK"
        tag_str = f"`{st.git_tag}`" if st.git_tag else "—"
        lines.append(
            f"| Stage {st.stage_number} | {st.title} | `{st.status}` | {tag_str} | "
            f"{tests_str} | {reg_str} | {passed_gates}/{total_gates} |"
        )
    lines.append("")

    lines.append("## Stage Sign-Off & Verification Notes")
    lines.append("")
    for st in detail.stages:
        lines.append(f"### Stage {st.stage_number}: {st.title}")
        lines.append(f"- **Status:** `{st.status}`")
        if st.approved_by:
            lines.append(f"- **Approved By:** {st.approved_by} ({st.approved_at})")
        if st.summary:
            lines.append(f"- **Sign-Off Summary:** {st.summary}")
        if st.regression_warning:
            lines.append(f"- **Regression Alert:** {st.regression_warning}")
        smoke_file = ws_path / ".factory" / f"smoke_test_stage_{st.stage_number:02d}.json"
        if smoke_file.is_file():
            try:
                sm = json.loads(smoke_file.read_text(encoding="utf-8"))
                verdict = "PASSED" if sm.get("passed") else "FAILED"
                lines.append(
                    f"- **Docker Smoke Test:** `{verdict}` — {sm.get('message', '')}"
                )
            except (OSError, json.JSONDecodeError):
                pass
        lines.append("")

    return ProgrammeDossierResponse(
        programme_id=prog.id,
        filename=f"{prog.workspace_slug}-delivery-dossier.md",
        total_prompt_tokens=total_prompt,
        total_completion_tokens=total_comp,
        total_cost_usd=f"{total_cost:.6f}",
        markdown="\n".join(lines),
    )


@router.delete("/{programme_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_programme(
    programme_id: str,
    session: SessionDep,
    current_user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    prog, _ = await _load_programme_detail(session, programme_id, current_user, settings)
    await session.delete(prog)
    await session.commit()
