"""Runs, pipeline execution and human gate decision endpoints."""

import asyncio
import io
import mimetypes
import shutil
import uuid
import zipfile
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import selectinload

from factory.adaptive.runtime import AdaptiveDecisionRead
from factory.agents import AgentContext, PromptAnalystAgent
from factory.api.deps import (
    assert_run_access,
    get_current_user,
    get_llm_client,
    get_session_factory,
)
from factory.config import Settings, get_settings
from factory.db.models import AdaptiveDecision, Artifact, GateDecision, Run, Task, User
from factory.db.session import get_session
from factory.ingestion import IGNORED_DIRS, is_git_url, render_repo_map, scan_repository
from factory.llm import LLMClient
from factory.pipelines import (
    IteratePreconditionError,
    PipelineNotAvailableError,
    RefactorPreconditionError,
    build_run_diff_payload,
    check_apply_preconditions,
    check_iterate_preconditions,
    execute_apply_fixes_in_background,
    execute_iterate_run_in_background,
    execute_run_in_background,
    gate_names_for,
    steps_for,
)
from factory.schemas import (
    ApplyFixesRequest,
    ArtifactContentRead,
    BrowseSourceEntry,
    CheckpointItem,
    CheckpointsResponse,
    GateDecisionRead,
    GateDecisionSubmit,
    GitHubPushRequest,
    GitHubPushResponse,
    IterateRunRequest,
    PreviewStatusResponse,
    PromptAnalyzeRequest,
    PromptAnalyzeResponse,
    RollbackRequest,
    RollbackResponse,
    RunCreate,
    RunDetailRead,
    RunDiffRead,
    RunFilesResponse,
    RunMode,
    RunRead,
    RunStatus,
    UploadSourceRequest,
    UploadSourceResponse,
    WorkspaceFileEntry,
)
from factory.schemas.studio import StudioAnalysis
from factory.studio import (
    compile_studio_config_to_brief,
    compute_studio_readiness,
    filter_studio_questions,
    normalize_partial_config,
    resolve_studio_config,
    save_run_studio_config,
)
from factory.tools import GitError, GitTool, WorkspaceBoundaryError, WorkspaceTool
from factory.tools.themes import ThemeConfig, save_run_theme_config
from factory.tools.workspace import resolve_run_workspace_path

SessionDep = Annotated[AsyncSession, Depends(get_session)]
CurrentUserDep = Annotated[User | None, Depends(get_current_user)]


async def _enforce_run_path_ownership(
    request: Request,
    session: SessionDep,
    current_user: CurrentUserDep,
) -> None:
    """Router-level guard ensuring standard users can only access their own {run_id} resources."""
    if current_user is None or current_user.role == "admin":
        return
    raw_run_id = request.path_params.get("run_id")
    if not raw_run_id:
        return
    run = await session.get(Run, str(raw_run_id))
    if run is not None:
        assert_run_access(run, current_user)


router = APIRouter(
    prefix="/runs",
    tags=["runs"],
    dependencies=[Depends(get_current_user), Depends(_enforce_run_path_ownership)],
)


async def _get_run_or_404(session: AsyncSession, run_id: UUID) -> Run:
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return run


@router.post("", response_model=RunRead, status_code=status.HTTP_201_CREATED)
async def create_run(
    payload: RunCreate,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
    current_user: CurrentUserDep,
) -> Run:
    prompt_to_save = payload.prompt
    resolved_studio = None
    compiled_studio = None

    if payload.studio_config is not None:
        if payload.mode == RunMode.INGEST_EXISTING:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "code": "studio_config_unsupported_mode",
                    "message": "studio_config is only supported for build_new mode.",
                },
            )
        try:
            normalized = normalize_partial_config(payload.studio_config, prompt=payload.prompt)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "studio_config_invalid", "message": str(exc)},
            ) from exc
        resolved_studio, issues = resolve_studio_config(normalized)
        blockers = [i for i in issues if i.severity == "block"]
        if blockers:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "code": "studio_config_blocked",
                    "issues": [i.model_dump() for i in blockers],
                },
            )
        compiled_studio = compile_studio_config_to_brief(resolved_studio, issues)
        if "# Project Studio" not in prompt_to_save:
            prompt_to_save = f"{prompt_to_save.rstrip()}\n\n{compiled_studio.markdown}"

    resolved_profile = payload.workspace_profile
    if not resolved_profile:
        if payload.mode is RunMode.INGEST_EXISTING:
            resolved_profile = "repo-refactor"
        elif resolved_studio is not None:
            resolved_profile = "static-web"

    run = Run(
        project_name=payload.project_name,
        prompt=prompt_to_save,
        mode=payload.mode.value,
        workspace_profile=resolved_profile,
        owner_user_id=current_user.id if current_user else None,
        source_path=payload.source_path,
        target_dir=payload.target_dir,
        status=RunStatus.PENDING.value,
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)

    ws_root = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run.id, target_dir=run.target_dir
    )

    if resolved_studio is not None and compiled_studio is not None:
        save_run_studio_config(ws_root, resolved_studio, compiled_studio)

    if payload.theme_config is not None:
        save_run_theme_config(ws_root, payload.theme_config)
    elif (
        resolved_studio is not None
        and resolved_studio.theme.preset.mode == "locked"
    ):
        card_to_surface = {
            "glass": "glass",
            "elevated": "elevated",
            "bordered": "flat",
            "minimal": "flat",
            "auto": "flat",
        }
        radius_to_corner = {
            "sharp": "sharp",
            "rounded": "rounded",
            "pill": "pill",
            "auto": "rounded",
        }
        seeded_theme = ThemeConfig(
            preset=resolved_studio.theme.preset.value,
            surface_style=card_to_surface.get(resolved_studio.layout.card_style.value, "flat"),
            corner_style=radius_to_corner.get(resolved_studio.layout.corner_radius.value, "rounded"),
        )
        save_run_theme_config(ws_root, seeded_theme)

    return run


@router.get("", response_model=list[RunRead])
async def list_runs(
    session: SessionDep,
    current_user: CurrentUserDep,
    workspace_profile: str | None = Query(
        default=None,
        max_length=64,
        description="Optional filter by workspace_profile slug.",
    ),
) -> list[Run]:
    stmt = select(Run).order_by(Run.created_at.desc())
    if current_user is not None and current_user.role != "admin":
        stmt = stmt.where(Run.owner_user_id == current_user.id)
    if workspace_profile:
        stmt = stmt.where(Run.workspace_profile == workspace_profile)
    return list((await session.execute(stmt)).scalars().all())


def _scan_local_source_if_exists(source_path: str) -> str | None:
    src = Path(source_path).expanduser().resolve()
    if src.is_dir():
        return render_repo_map(scan_repository(src))
    return None


@router.post("/analyze", response_model=PromptAnalyzeResponse)
async def analyze_prompt(
    payload: PromptAnalyzeRequest,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> PromptAnalyzeResponse:
    """Pre-flight prompt & requirement analysis before creating/starting a full pipeline run."""
    prior_artifacts: dict[str, str] = {}
    repo_scanned = False

    if (
        payload.mode == RunMode.INGEST_EXISTING
        and payload.source_path
        and not is_git_url(payload.source_path)
    ):
        repo_map = await asyncio.to_thread(_scan_local_source_if_exists, payload.source_path)
        if repo_map is not None:
            prior_artifacts["repo_map"] = repo_map
            repo_scanned = True

    prompt_text = payload.prompt
    studio_analysis: StudioAnalysis | None = None
    studio_answered_keys: set[str] = set()
    studio_has_blockers = False

    if payload.studio_config is not None:
        if payload.mode == RunMode.INGEST_EXISTING:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "code": "studio_config_unsupported_mode",
                    "message": "studio_config is only supported for build_new mode.",
                },
            )
        try:
            normalized = normalize_partial_config(payload.studio_config, prompt=payload.prompt)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"code": "studio_config_invalid", "message": str(exc)},
            ) from exc
        resolved, issues = resolve_studio_config(normalized)
        compiled = compile_studio_config_to_brief(resolved, issues)
        credit_by_dim, answered_keys = compute_studio_readiness(resolved)
        studio_answered_keys = answered_keys
        studio_has_blockers = any(i.severity == "block" for i in issues)
        studio_analysis = StudioAnalysis(
            config=resolved,
            issues=issues,
            answered_question_keys=sorted(answered_keys),
            studio_credit_by_dim=credit_by_dim,
            studio_total_credit=sum(credit_by_dim.values()),
        )
        if "# Project Studio" not in prompt_text:
            prompt_text = f"{prompt_text.rstrip()}\n\n{compiled.markdown}"

    if payload.answers:
        answer_lines = "\n".join(
            f"- {k}: {v}" for k, v in payload.answers.items() if v.strip()
        )
        if answer_lines:
            prompt_text = f"{prompt_text}\n\n## Clarified Specifications\n{answer_lines}"

    ctx = AgentContext(
        run_id="preflight",
        task_id="analyze",
        project_name=payload.project_name,
        prompt=prompt_text,
        task_title="Analyze prompt completeness and recommend architecture",
        prior_artifacts=prior_artifacts,
    )
    res = await PromptAnalystAgent(llm).run(ctx)
    data = dict(res.raw_output)
    data["repo_scanned"] = repo_scanned

    if studio_analysis is not None:
        if data.get("questions"):
            data["questions"] = filter_studio_questions(
                data["questions"], studio_answered_keys
            )
        base_score = int(data.get("readiness_score", 0))
        # Blend Studio readiness credit gently without double-counting past 100
        boosted = min(100, max(base_score, base_score + studio_analysis.studio_total_credit // 2))
        data["readiness_score"] = boosted
        if studio_has_blockers:
            data["is_sufficient"] = False
        data["studio"] = studio_analysis.model_dump()

    return PromptAnalyzeResponse.model_validate(data)


@router.post("/upload-source", response_model=UploadSourceResponse)
async def upload_source_folder(
    payload: UploadSourceRequest,
    settings: Annotated[Settings, Depends(get_settings)],
) -> UploadSourceResponse:
    """Stage a browser-selected local folder into `workspaces/_uploads/<id>` for ingestion."""
    upload_id = str(uuid.uuid4())[:12]
    upload_root = (settings.workspaces_dir / "_uploads" / upload_id).resolve()
    ws = WorkspaceTool(upload_root)
    saved = 0
    skipped = 0
    for item in payload.files:
        rel = item.path.strip().replace("\\", "/").removeprefix("./")
        parts = [p for p in rel.split("/") if p]
        if not parts or any(p in IGNORED_DIRS for p in parts):
            skipped += 1
            continue
        if parts[-1].lower().startswith(".env"):
            skipped += 1
            continue
        try:
            ws.write_text("/".join(parts), item.content)
            saved += 1
        except (WorkspaceBoundaryError, OSError):
            skipped += 1

    if saved == 0:
        shutil.rmtree(upload_root, ignore_errors=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid text source files found in selected folder.",
        )
    return UploadSourceResponse(
        source_path=str(upload_root),
        file_count=saved,
        skipped_count=skipped,
    )


@router.get("/browse-sources", response_model=list[BrowseSourceEntry])
async def browse_sources(
    settings: Annotated[Settings, Depends(get_settings)],
) -> list[BrowseSourceEntry]:
    """List available workspace folders inside the container for easy selection."""
    root = settings.workspaces_dir.resolve()
    if not root.is_dir():
        return []
    entries: list[BrowseSourceEntry] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name):
        if not child.is_dir() or child.name.startswith("."):
            continue
        if child.name == "_uploads":
            for up in sorted(child.iterdir(), key=lambda p: p.name):
                if up.is_dir():
                    entries.append(
                        BrowseSourceEntry(
                            name=f"uploaded/{up.name}",
                            path=str(up),
                            has_source_subdir=False,
                        )
                    )
            continue
        entries.append(
            BrowseSourceEntry(
                name=child.name,
                path=str(child),
                has_source_subdir=(child / "source").is_dir(),
            )
        )
    return entries


@router.get("/{run_id}/files", response_model=RunFilesResponse)
async def list_run_files(
    run_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> RunFilesResponse:
    """Return workspace text files for a run so the browser can save them to a local folder."""
    run = await _get_run_or_404(session, run_id)
    ws_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    if not ws_root.is_dir():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Workspace directory not found"
        )
    ws = WorkspaceTool(ws_root)
    files_out: list[WorkspaceFileEntry] = []
    total_chars = 0
    truncated = False
    for rel in ws.list_files():
        if rel.startswith((".pytest_cache/", "__pycache__/")):
            continue
        if rel.endswith((".db", ".sqlite3", ".pyc", ".png", ".jpg", ".zip")):
            continue
        try:
            content = ws.read_text(rel)
        except (OSError, UnicodeDecodeError):
            continue
        if len(files_out) >= 150 or total_chars + len(content) > 2_000_000:
            truncated = True
            break
        files_out.append(WorkspaceFileEntry(path=rel, content=content))
        total_chars += len(content)

    rel_ws = ws_root.relative_to(settings.workspaces_dir.resolve()).as_posix()
    return RunFilesResponse(
        run_id=run.id,
        workspace_path=f"workspaces/{rel_ws}",
        files=files_out,
        truncated=truncated,
    )


@router.get("/{run_id}/adaptive-decisions", response_model=list[AdaptiveDecisionRead])
async def list_run_adaptive_decisions(
    run_id: UUID,
    session: SessionDep,
) -> list[AdaptiveDecisionRead]:
    """Return the auditable AAIE adaptive decisions & failure diagnoses recorded for a run."""
    await _get_run_or_404(session, run_id)
    stmt = (
        select(AdaptiveDecision)
        .where(AdaptiveDecision.run_id == str(run_id))
        .order_by(AdaptiveDecision.created_at.asc())
    )
    rows = list((await session.execute(stmt)).scalars().all())
    return [
        AdaptiveDecisionRead(
            id=r.id,
            run_id=r.run_id,
            task_id=r.task_id,
            decision_type=r.decision_type,
            diagnosis_category=r.diagnosis_category,
            matched_candidates_json=list(r.matched_candidates_json or []),
            selected_profile_key=r.selected_profile_key,
            failure_category=r.failure_category,
            reason=r.reason,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/{run_id}/telemetry")
async def get_run_telemetry(
    run_id: UUID,
    session: SessionDep,
    current_user: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    """Return Upgrade K2 execution telemetry: E2 sub-task waves, E1 tool audit, E4 contract sync."""
    import json as _json

    run = await _get_run_or_404(session, run_id)
    assert_run_access(run, current_user)
    ws_root = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run.id, target_dir=run.target_dir
    )
    payload: dict[str, object] = {
        "run_id": run.id,
        "subtask_waves": [],
        "tool_audit": [],
        "contract_sync": None,
    }
    tel_path = ws_root / ".factory" / "telemetry.json"
    if tel_path.is_file():
        try:
            loaded = _json.loads(tel_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                payload["subtask_waves"] = loaded.get("subtask_waves") or []
                payload["tool_audit"] = loaded.get("tool_audit") or []
                payload["contract_sync"] = loaded.get("contract_sync")
        except (OSError, _json.JSONDecodeError):
            pass

    if payload["contract_sync"] is None:
        openapi_path = ws_root / "docs" / "openapi_contract.json"
        if openapi_path.is_file():
            try:
                spec = _json.loads(openapi_path.read_text(encoding="utf-8"))
                schemas = list(((spec.get("components") or {}).get("schemas") or {}).keys())
                endpoints: list[str] = []
                for ep_path, methods in (spec.get("paths") or {}).items():
                    if isinstance(methods, dict):
                        for m in methods:
                            endpoints.append(f"{m.upper()} {ep_path}")
                payload["contract_sync"] = {
                    "source": "openapi_contract",
                    "schemas_count": len(schemas),
                    "endpoints_count": len(endpoints),
                    "schema_names": schemas[:30],
                    "endpoints": endpoints[:40],
                }
            except (OSError, _json.JSONDecodeError):
                pass

    return payload


@router.get("/{run_id}", response_model=RunDetailRead)
async def get_run(run_id: UUID, session: SessionDep) -> Run:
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


async def _launch(
    *,
    run_id: UUID,
    allowed_from: set[RunStatus],
    session: AsyncSession,
    background: BackgroundTasks,
    session_factory: async_sessionmaker[AsyncSession],
    llm: LLMClient,
    settings: Settings,
) -> Run:
    run = await _get_run_or_404(session, run_id)
    try:
        steps_for(run.mode)
    except PipelineNotAvailableError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    # Atomic status flip: only one caller can move the run into 'running'.
    result = await session.execute(
        update(Run)
        .where(Run.id == run.id, Run.status.in_([s.value for s in allowed_from]))
        .values(status=RunStatus.RUNNING.value)
    )
    await session.commit()
    if result.rowcount != 1:
        await session.refresh(run)
        allowed = ", ".join(sorted(s.value for s in allowed_from))
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Run is '{run.status}'; this action needs status: {allowed}",
        )

    await session.refresh(run)
    background.add_task(
        execute_run_in_background, run.id, session_factory, llm, settings.workspaces_dir
    )
    return run


@router.post("/{run_id}/start", response_model=RunRead, status_code=status.HTTP_202_ACCEPTED)
async def start_run(
    run_id: UUID,
    background: BackgroundTasks,
    session: SessionDep,
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Run:
    """Start the pipeline in the background. Poll GET /runs/{run_id} for progress."""
    return await _launch(
        run_id=run_id,
        allowed_from={RunStatus.PENDING},
        session=session,
        background=background,
        session_factory=session_factory,
        llm=llm,
        settings=settings,
    )


@router.post("/{run_id}/resume", response_model=RunRead, status_code=status.HTTP_202_ACCEPTED)
async def resume_run(
    run_id: UUID,
    background: BackgroundTasks,
    session: SessionDep,
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Run:
    """Continue after a gate decision, or retry a failed run from the failed task."""
    return await _launch(
        run_id=run_id,
        allowed_from={RunStatus.AWAITING_APPROVAL, RunStatus.FAILED},
        session=session,
        background=background,
        session_factory=session_factory,
        llm=llm,
        settings=settings,
    )


@router.post(
    "/{run_id}/gates",
    response_model=GateDecisionRead,
    status_code=status.HTTP_201_CREATED,
)
async def submit_gate_decision(
    run_id: UUID, payload: GateDecisionSubmit, session: SessionDep
) -> GateDecision:
    """Record a human decision. Call POST /runs/{run_id}/resume afterwards to continue."""
    run = await _get_run_or_404(session, run_id)

    try:
        known_gates = gate_names_for(run.mode)
    except PipelineNotAvailableError:
        known_gates = set()
    if known_gates and payload.gate_name not in known_gates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown gate '{payload.gate_name}'. Valid gates: {sorted(known_gates)}",
        )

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


@router.get("/{run_id}/artifacts/{artifact_id}/content", response_model=ArtifactContentRead)
async def get_artifact_content(
    run_id: UUID,
    artifact_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> ArtifactContentRead:
    """Return an artifact's metadata along with its UTF-8 text content from the workspace."""
    run = await _get_run_or_404(session, run_id)
    artifact = await session.get(Artifact, str(artifact_id))
    if artifact is None or artifact.run_id != str(run_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found")

    ws_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    workspace = WorkspaceTool(ws_root)
    try:
        if not workspace.exists(artifact.path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Artifact file missing from workspace"
            )
        content = workspace.read_text(artifact.path)
    except WorkspaceBoundaryError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return ArtifactContentRead.model_validate(
        {
            "id": artifact.id,
            "run_id": artifact.run_id,
            "task_id": artifact.task_id,
            "name": artifact.name,
            "artifact_type": artifact.artifact_type,
            "version": artifact.version,
            "path": artifact.path,
            "content_sha256": artifact.content_sha256,
            "size_bytes": artifact.size_bytes,
            "created_at": artifact.created_at,
            "content": content,
        }
    )


@router.delete("/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_run(
    run_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Delete a run (cascades tasks/artifacts/gates) and remove its workspace directory."""
    run = await _get_run_or_404(session, run_id)
    if run.status == RunStatus.RUNNING.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a run while it is running",
        )
    workspace_dir = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    await session.delete(run)
    await session.commit()
    if workspace_dir.exists() and workspace_dir.is_dir():
        shutil.rmtree(workspace_dir, ignore_errors=True)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{run_id}/download")
async def download_workspace(
    run_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Download the run workspace as a zip archive (excluding .git internals)."""
    run = await _get_run_or_404(session, run_id)
    workspace_dir = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    if not workspace_dir.exists() or not workspace_dir.is_dir():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Workspace directory not found"
        )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(workspace_dir.rglob("*")):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(workspace_dir)
            if ".git" in rel.parts:
                continue
            zf.write(file_path, arcname=rel.as_posix())

    filename = f"{run.project_name}-{run.id[:8]}.zip"
    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{run_id}/apply", response_model=RunRead, status_code=status.HTTP_202_ACCEPTED)
async def apply_approved_fixes(
    run_id: UUID,
    background: BackgroundTasks,
    session: SessionDep,
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
    payload: ApplyFixesRequest | None = None,
) -> Run:
    """Explicit action to apply the approved fix plan to a disposable working copy and verify."""
    run = await _get_run_or_404(session, run_id)
    try:
        await check_apply_preconditions(session, run)
    except RefactorPreconditionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    allowed_from = {RunStatus.COMPLETED, RunStatus.FAILED}
    result = await session.execute(
        update(Run)
        .where(Run.id == run.id, Run.status.in_([s.value for s in allowed_from]))
        .values(status=RunStatus.RUNNING.value)
    )
    await session.commit()
    if result.rowcount != 1:
        await session.refresh(run)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Run is '{run.status}'; finish or pause the audit run before applying fixes.",
        )

    await session.refresh(run)
    scope_override = payload.scope_files if payload else None
    background.add_task(
        execute_apply_fixes_in_background,
        run.id,
        session_factory,
        llm,
        settings.workspaces_dir,
        scope_override,
    )
    return run


@router.get("/{run_id}/diff", response_model=RunDiffRead)
async def get_run_diff(
    run_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> RunDiffRead:
    """Return the recorded Git baseline vs working copy diff and isolated test verification."""
    stmt = (
        select(Run)
        .where(Run.id == str(run_id))
        .options(selectinload(Run.artifacts))
    )
    run = (await session.execute(stmt)).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    workspace_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    try:
        workspace_root.relative_to(settings.workspaces_dir.resolve())
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run workspace path",
        ) from exc

    diff_data = build_run_diff_payload(run, workspace_root, list(run.artifacts))
    return RunDiffRead.model_validate(diff_data)


@router.post("/{run_id}/push-github", response_model=GitHubPushResponse)
async def push_run_to_github(
    run_id: UUID,
    payload: GitHubPushRequest,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> GitHubPushResponse:
    """Push the generated or refactored workspace commits to a remote GitHub repository."""
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    workspace_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    try:
        workspace_root.relative_to(settings.workspaces_dir.resolve())
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run workspace path",
        ) from exc

    if not workspace_root.exists() or not (workspace_root / ".git").exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workspace git repository does not exist or has no commits yet.",
        )

    token = payload.token or settings.github_token
    git_tool = GitTool(workspace_root)
    try:
        result = git_tool.push_to_remote(
            payload.repo_url,
            branch=payload.branch,
            token=token,
            force=payload.force,
        )
    except GitError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"GitHub push failed: {exc}",
        ) from exc

    return GitHubPushResponse(
        success=result.success,
        repo_url=result.repo_url,
        branch=result.branch,
        commit_hash=result.commit_hash,
        message=result.message,
    )


_PREVIEW_HEADERS = {
    "Cache-Control": "no-cache, no-store, must-revalidate",
    "Pragma": "no-cache",
    "Expires": "0",
    "Content-Security-Policy": (
        "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob: https: http:; "
        "img-src 'self' data: blob: https: http:; "
        "style-src 'self' 'unsafe-inline' https: http:; "
        "font-src 'self' data: https: http:; "
        "frame-ancestors 'self' http://localhost:3000 http://127.0.0.1:3000; "
        "form-action 'self';"
    ),
    "X-Content-Type-Options": "nosniff",
}


def _find_preview_entry(workspace_root: Path) -> Path | None:
    """Find the primary HTML entry point in a workspace."""
    candidates = (
        workspace_root / "work" / "frontend" / "index.html",
        workspace_root / "work" / "index.html",
        workspace_root / "work" / "frontend" / "public" / "index.html",
        workspace_root / "work" / "public" / "index.html",
        workspace_root / "frontend" / "index.html",
        workspace_root / "index.html",
        workspace_root / "frontend" / "public" / "index.html",
        workspace_root / "public" / "index.html",
    )
    for cand in candidates:
        if cand.is_file():
            return cand
    for html_file in sorted(workspace_root.rglob("*.html")):
        rel = html_file.relative_to(workspace_root)
        if not any(part.startswith(".") for part in rel.parts):
            return html_file
    return None


def _resolve_preview_file(workspace_root: Path, subpath: str) -> Path | None:
    """Resolve subpath safely within workspace root (prioritizing work/ when present)."""
    subpath_clean = subpath.strip().lstrip("/")
    if not subpath_clean:
        return _find_preview_entry(workspace_root)

    search_roots: list[Path] = []
    if (workspace_root / "work").is_dir():
        search_roots.extend([workspace_root / "work" / "frontend", workspace_root / "work"])
    search_roots.extend([workspace_root, workspace_root / "frontend"])

    for base in search_roots:
        target = (base / subpath_clean).resolve()
        try:
            target.relative_to(workspace_root)
        except ValueError:
            continue
        rel = target.relative_to(workspace_root)
        if any(p.startswith(".") for p in rel.parts):
            continue
        if target.is_file():
            return target
        if target.is_dir() and (target / "index.html").is_file():
            return target / "index.html"

    return None


def _get_preview_media_type(file_path: Path) -> str:
    suffix = file_path.suffix.lower()
    if suffix == ".html":
        return "text/html; charset=utf-8"
    if suffix == ".css":
        return "text/css; charset=utf-8"
    if suffix in (".js", ".mjs"):
        return "application/javascript; charset=utf-8"
    if suffix == ".json":
        return "application/json; charset=utf-8"
    if suffix == ".svg":
        return "image/svg+xml"
    guessed, _ = mimetypes.guess_type(str(file_path))
    return guessed or "application/octet-stream"


@router.get("/{run_id}/preview-status", response_model=PreviewStatusResponse)
async def get_preview_status(
    run_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> PreviewStatusResponse:
    """Check if this run has an HTML entry point available for live preview."""
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    workspace_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    if not workspace_root.is_dir():
        return PreviewStatusResponse(available=False, entry_path=None)

    entry = _find_preview_entry(workspace_root)
    if entry is None:
        return PreviewStatusResponse(available=False, entry_path=None)

    rel_path = entry.relative_to(workspace_root).as_posix()
    return PreviewStatusResponse(available=True, entry_path=rel_path)


@router.get("/{run_id}/preview")
async def get_preview_entry(
    run_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Redirect bare /preview to /preview/ so relative CSS/JS/image/page paths resolve cleanly."""
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    return Response(
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        headers={"Location": f"/runs/{run_id}/preview/", "Cache-Control": "no-cache"},
    )


@router.get("/{run_id}/preview/{subpath:path}")
async def get_preview_asset(
    run_id: UUID,
    subpath: str,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> Response:
    """Serve the primary HTML entry point (when subpath is empty) or static assets for preview."""
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    workspace_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    if not workspace_root.is_dir():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    if not subpath.strip("/"):
        entry = _find_preview_entry(workspace_root)
        if entry is None:
            fallback_html = (
                "<!DOCTYPE html><html><head><title>Preview Unavailable</title>"
                "<style>body{background:#0b1120;color:#94a3b8;font-family:sans-serif;"
                "padding:48px;text-align:center;}h2{color:#e5e7eb;}code{color:#38bdf8;}</style></head>"
                "<body><h2>No HTML Entry Point Found</h2>"
                "<p>This workspace does not contain a static <code>index.html</code> entry point.</p>"
                "</body></html>"
            )
            return HTMLResponse(content=fallback_html, status_code=200, headers=_PREVIEW_HEADERS)
        media_type = _get_preview_media_type(entry)
        return FileResponse(entry, media_type=media_type, headers=_PREVIEW_HEADERS)

    target = _resolve_preview_file(workspace_root, subpath)
    if target is None or not target.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")

    media_type = _get_preview_media_type(target)
    return FileResponse(target, media_type=media_type, headers=_PREVIEW_HEADERS)


@router.get("/{run_id}/checkpoints", response_model=CheckpointsResponse)
async def get_run_checkpoints(
    run_id: UUID,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> CheckpointsResponse:
    """List recorded Git checkpoints/commits for this run."""
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    workspace_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    if not workspace_root.is_dir() or not (workspace_root / ".git").exists():
        return CheckpointsResponse(run_id=run_id, checkpoints=[])

    git_tool = GitTool(workspace_root)
    entries = git_tool.log_entries()
    head = git_tool.head_sha()

    items = [
        CheckpointItem(
            hash=e.hash,
            short_hash=e.short_hash,
            message=e.subject,
            timestamp=e.timestamp,
            is_current=(e.hash == head),
        )
        for e in entries
    ]
    return CheckpointsResponse(run_id=run_id, checkpoints=items)


@router.post("/{run_id}/rollback", response_model=RollbackResponse)
async def rollback_run(
    run_id: UUID,
    payload: RollbackRequest,
    session: SessionDep,
    settings: Annotated[Settings, Depends(get_settings)],
) -> RollbackResponse:
    """Roll back the project workspace and tasks to a previous step or commit."""
    run = await session.get(Run, str(run_id))
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    if run.status == RunStatus.RUNNING.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot roll back a run while it is actively running.",
        )

    workspace_root = resolve_run_workspace_path(
        settings.workspaces_dir, run.id, target_dir=run.target_dir
    )
    try:
        workspace_root.relative_to(settings.workspaces_dir.resolve())
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run workspace path",
        ) from exc

    if not workspace_root.is_dir() or not (workspace_root / ".git").exists():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workspace git repository does not exist.",
        )

    git_tool = GitTool(workspace_root)
    target_commit: str | None = None
    target_task: Task | None = None
    rolled_back_count = 0

    stmt = select(Task).where(Task.run_id == str(run_id)).order_by(Task.sequence.asc())
    all_tasks = list((await session.execute(stmt)).scalars().all())

    if payload.task_id:
        target_task = await session.get(Task, str(payload.task_id))
        if target_task is None or target_task.run_id != str(run_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target task not found in this run.",
            )
        if target_task.status != "completed":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only roll back to a completed task step.",
            )
        target_commit = git_tool.find_commit_for_task(
            target_task.sequence, target_task.agent_role
        )
        if not target_commit:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No Git checkpoint found for task step {target_task.sequence + 1}.",
            )
    elif payload.commit_hash:
        target_commit = payload.commit_hash.strip()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either task_id or commit_hash must be provided for rollback.",
        )

    try:
        current_sha = git_tool.rollback_to(target_commit)
    except GitError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Git rollback failed: {exc}",
        ) from exc

    # Invalidate and reset DB state for subsequent tasks
    if target_task is not None:
        subsequent_tasks = [t for t in all_tasks if t.sequence > target_task.sequence]
        subsequent_ids = [t.id for t in subsequent_tasks]
        if subsequent_ids:
            await session.execute(
                delete(Artifact).where(Artifact.task_id.in_(subsequent_ids))
            )
            for t in subsequent_tasks:
                t.status = "pending"
                t.result_summary = None
                t.started_at = None
                t.finished_at = None
                rolled_back_count += 1

        # Drop approvals for gates that sit after the target step so review is not skipped.
        steps = steps_for(run.mode)
        gate_seq = {s.gate_after: i for i, s in enumerate(steps) if s.gate_after}
        stale = [g for g, seq in gate_seq.items() if seq > target_task.sequence]
        if stale:
            await session.execute(
                delete(GateDecision).where(
                    GateDecision.run_id == str(run_id), GateDecision.gate_name.in_(stale)
                )
            )

        run.status = RunStatus.PENDING.value
        await session.commit()
    else:
        run.status = RunStatus.PENDING.value
        await session.commit()

    step_label = (
        f"step {target_task.sequence + 1} ({target_task.title})"
        if target_task
        else f"commit {current_sha}"
    )
    msg = (
        f"Successfully rolled back to {step_label}. "
        f"{rolled_back_count} subsequent task(s) reset to pending."
    )
    return RollbackResponse(
        success=True,
        run_id=run_id,
        target_task_id=target_task.id if target_task else None,
        commit_hash=current_sha,
        rolled_back_tasks_count=rolled_back_count,
        message=msg,
    )


@router.post("/{run_id}/iterate", response_model=RunRead, status_code=status.HTTP_202_ACCEPTED)
async def iterate_run(
    run_id: UUID,
    payload: IterateRunRequest,
    background_tasks: BackgroundTasks,
    session: SessionDep,
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> Run:
    """Apply an iterative follow-up feature or modification request to an existing workspace."""
    run = await _get_run_or_404(session, run_id)
    try:
        check_iterate_preconditions(run, settings.workspaces_dir)
    except IteratePreconditionError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    run.status = RunStatus.RUNNING.value
    await session.commit()
    await session.refresh(run)

    background_tasks.add_task(
        execute_iterate_run_in_background,
        session_factory,
        run.id,
        llm,
        settings.workspaces_dir,
        instruction=payload.instruction,
        target_files=payload.target_files,
        screenshots=[s.model_dump() for s in payload.screenshots] if payload.screenshots else None,
    )
    return run



