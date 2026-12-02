"""Turnkey Docker Desktop Environment endpoints for generated & ingested workspaces."""

from __future__ import annotations

import asyncio
import logging
from decimal import Decimal
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from factory.agents.devops import DevOpsAgent
from factory.api.deps import get_llm_client, require_admin
from factory.config import Settings, get_settings
from factory.db.models import Run
from factory.db.session import get_session
from factory.llm import LLMClient
from factory.schemas.common import FactoryModel
from factory.tools.docker_env import (
    DockerActionResult,
    DockerEnvironmentStatus,
    check_docker_available,
    get_environment_logs,
    get_environment_status,
    prepare_env_file,
    resolve_project_dir,
    start_environment,
    stop_environment,
)
from factory.tools.git import GitError, GitTool
from factory.tools.workspace import resolve_run_workspace_path

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/docker", tags=["docker"], dependencies=[Depends(require_admin)])

_SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".next",
    "dist",
    "build",
    "vendor",
    "target",
}
_MAX_SCAN_BYTES = 120_000


class DockerPrepareRequest(FactoryModel):
    instruction: str | None = Field(default=None, max_length=2000)


class DockerUpRequest(FactoryModel):
    rebuild: bool = True
    app_port: int | None = Field(default=None, ge=1024, le=65535)
    db_port: int | None = Field(default=None, ge=1024, le=65535)


class DockerDownRequest(FactoryModel):
    remove_volumes: bool = False


class DockerRunSummary(FactoryModel):
    run_id: str
    project_name: str
    run_status: str
    mode: str
    has_dockerfile: bool
    has_compose: bool
    has_env: bool
    running: bool
    primary_url: str | None = None
    app_port: int | None = None
    db_port: int | None = None
    service_count: int = 0


class DockerOverviewResponse(FactoryModel):
    docker_available: bool
    docker_error: str | None = None
    environments: list[DockerRunSummary] = Field(default_factory=list)


class DockerPrepareResponse(FactoryModel):
    summary: str
    stack_detected: str
    primary_service: str
    internal_port: int
    needs_database: bool
    generated_files: list[str]
    run_instructions: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: Decimal = Decimal("0.000000")
    status: DockerEnvironmentStatus


class DockerLogsResponse(FactoryModel):
    run_id: str
    logs: str


def _collect_workspace_files(project_dir: Path) -> dict[str, str]:
    """Read text source files from ``project_dir`` for DevOpsAgent analysis."""
    files: dict[str, str] = {}
    if not project_dir.is_dir():
        return files
    for p in sorted(project_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(project_dir)
        if any(part in _SKIP_DIRS for part in rel.parts):
            continue
        if rel.parts and rel.parts[0] == "docs":
            continue
        if p.name == ".env":
            continue
        try:
            if p.stat().st_size > _MAX_SCAN_BYTES:
                continue
            files[rel.as_posix()] = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return files


async def _get_run_or_404(db: AsyncSession, run_id: str) -> Run:
    run = await db.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    return run


@router.get("/status", response_model=DockerOverviewResponse)
async def get_docker_overview(
    db: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DockerOverviewResponse:
    """Return Docker Desktop daemon availability and status for all runs."""
    workspaces_dir = Path(settings.workspaces_dir)
    docker_ok, docker_err = await asyncio.to_thread(check_docker_available)
    result = await db.execute(select(Run).order_by(Run.created_at.desc()).limit(50))
    runs = list(result.scalars().all())

    summaries: list[DockerRunSummary] = []
    for run in runs:
        ws = resolve_run_workspace_path(
            workspaces_dir, run.id, target_dir=run.target_dir
        )
        if not ws.is_dir():
            continue
        st = await asyncio.to_thread(get_environment_status, ws, run.id)
        summaries.append(
            DockerRunSummary(
                run_id=run.id,
                project_name=run.project_name,
                run_status=run.status,
                mode=run.mode,
                has_dockerfile=st.has_dockerfile,
                has_compose=st.has_compose,
                has_env=st.has_env,
                running=st.running,
                primary_url=st.primary_url,
                app_port=st.app_port,
                db_port=st.db_port,
                service_count=len(st.services),
            )
        )

    return DockerOverviewResponse(
        docker_available=docker_ok,
        docker_error=docker_err,
        environments=summaries,
    )


@router.get("/{run_id}/status", response_model=DockerEnvironmentStatus)
async def get_run_docker_status(
    run_id: str,
    db: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DockerEnvironmentStatus:
    """Return detailed Docker Desktop container status and live URLs for one run."""
    run = await _get_run_or_404(db, run_id)
    ws = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run_id, target_dir=run.target_dir
    )
    if not ws.is_dir():
        raise HTTPException(status_code=404, detail=f"Workspace not found for run: {run_id}")
    return await asyncio.to_thread(get_environment_status, ws, run_id)


@router.post("/{run_id}/prepare", response_model=DockerPrepareResponse)
async def prepare_docker_environment(
    run_id: str,
    payload: DockerPrepareRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DockerPrepareResponse:
    """Invoke DevOpsAgent to generate turnkey Dockerfile, docker-compose.yml, and .env."""
    run = await _get_run_or_404(db, run_id)
    ws = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run_id, target_dir=run.target_dir
    )
    if not ws.is_dir():
        raise HTTPException(status_code=404, detail=f"Workspace not found for run: {run_id}")

    project_dir = resolve_project_dir(ws)
    existing_files = await asyncio.to_thread(_collect_workspace_files, project_dir)
    if not existing_files:
        raise HTTPException(
            status_code=400,
            detail="Workspace has no source files yet. Complete a run before preparing Docker.",
        )

    agent = DevOpsAgent(llm)
    parsed, artifacts, usage = await agent.prepare_workspace(
        run_id=run.id,
        project_name=run.project_name,
        prompt=run.prompt,
        existing_files=existing_files,
        instruction=payload.instruction,
    )

    written: list[str] = []
    for art in artifacts:
        target = (project_dir / art.path).resolve()
        if not target.is_relative_to(project_dir.resolve()):
            raise HTTPException(status_code=400, detail=f"Unsafe output path: {art.path}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(art.content, encoding="utf-8")
        written.append(art.path)

    # Create ready-to-run .env with conflict-free ports immediately
    await asyncio.to_thread(prepare_env_file, project_dir)

    # Record token usage on the run
    run.prompt_tokens = (run.prompt_tokens or 0) + usage.prompt_tokens
    run.completion_tokens = (run.completion_tokens or 0) + usage.completion_tokens
    run.estimated_cost_usd = (run.estimated_cost_usd or Decimal("0")) + usage.estimated_cost_usd
    await db.commit()

    # Best-effort Git checkpoint
    try:
        await asyncio.to_thread(
            GitTool(ws).commit_all,
            "devops: generate turnkey Docker Desktop environment",
        )
    except GitError as exc:
        logger.debug("Git commit after Docker prepare skipped: %s", exc)

    status = await asyncio.to_thread(get_environment_status, ws, run_id)
    return DockerPrepareResponse(
        summary=parsed.summary,
        stack_detected=parsed.stack_detected,
        primary_service=parsed.primary_service,
        internal_port=parsed.internal_port,
        needs_database=parsed.needs_database,
        generated_files=written,
        run_instructions=parsed.run_instructions,
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        estimated_cost_usd=usage.estimated_cost_usd,
        status=status,
    )


@router.post("/{run_id}/up", response_model=DockerActionResult)
async def docker_up(
    run_id: str,
    payload: DockerUpRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DockerActionResult:
    """Build and start the run's Docker Compose environment on local Docker Desktop."""
    run = await _get_run_or_404(db, run_id)
    ws = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run_id, target_dir=run.target_dir
    )
    if not ws.is_dir():
        raise HTTPException(status_code=404, detail=f"Workspace not found for run: {run_id}")
    return await asyncio.to_thread(
        start_environment,
        ws,
        run_id,
        rebuild=payload.rebuild,
        app_port=payload.app_port,
        db_port=payload.db_port,
    )


@router.post("/{run_id}/down", response_model=DockerActionResult)
async def docker_down(
    run_id: str,
    payload: DockerDownRequest,
    db: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DockerActionResult:
    """Stop and remove the run's Docker Desktop containers."""
    run = await _get_run_or_404(db, run_id)
    ws = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run_id, target_dir=run.target_dir
    )
    if not ws.is_dir():
        raise HTTPException(status_code=404, detail=f"Workspace not found for run: {run_id}")
    return await asyncio.to_thread(
        stop_environment,
        ws,
        run_id,
        remove_volumes=payload.remove_volumes,
    )


@router.get("/{run_id}/logs", response_model=DockerLogsResponse)
async def docker_logs(
    run_id: str,
    db: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
    tail: int = Query(default=200, ge=10, le=1000),
) -> DockerLogsResponse:
    """Fetch recent container logs for the run's Docker Desktop stack."""
    run = await _get_run_or_404(db, run_id)
    ws = resolve_run_workspace_path(
        Path(settings.workspaces_dir), run_id, target_dir=run.target_dir
    )
    if not ws.is_dir():
        raise HTTPException(status_code=404, detail=f"Workspace not found for run: {run_id}")
    logs = await asyncio.to_thread(get_environment_logs, ws, run_id, tail=tail)
    return DockerLogsResponse(run_id=run_id, logs=logs)
