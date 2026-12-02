"""Full-Stack Studio REST API endpoints (Phase FS-3).

Dedicated endpoints for inspecting the Full-Stack Studio registry, running pre-flight
AI requirement analysis with live `db_contract.json` awareness, and launching tracked
Full-Stack Dynamic Web App builds.
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.agents.base import AgentContext
from factory.agents.prompt_analyst import PromptAnalysisOutput, PromptAnalystAgent
from factory.api.deps import get_current_user, get_llm_client, get_session_factory
from factory.config import Settings, get_settings
from factory.db.models import Run, User
from factory.db.session import get_session
from factory.llm.base import LLMClient
from factory.pipelines.runner import execute_run_in_background
from factory.schemas.common import RunMode, RunStatus
from factory.schemas.database_studio import DbContract
from factory.schemas.fullstack_studio import (
    FsCompiledBrief,
    FullStackAnalyzeRequest,
    FullStackBuildRequest,
)
from factory.schemas.run import RunRead
from factory.tools.fullstack_studio_engine import (
    compile_fullstack_brief,
    detect_fs_archetype,
    load_db_studio_contract,
    load_fs_registry,
    save_run_fullstack_config,
)
from factory.tools.themes import ThemeConfig, save_run_theme_config
from factory.tools.workspace import WorkspaceBoundaryError, resolve_run_workspace_path

router = APIRouter(
    prefix="/fullstack", tags=["fullstack"], dependencies=[Depends(get_current_user)]
)


class FullStackAnalyzeResponse(PromptAnalysisOutput):
    detected_archetype: str
    detected_confidence: float
    compiled: FsCompiledBrief
    attached_contract: DbContract | None = None


class FullStackBuildResponse(BaseModel):
    run: RunRead
    compiled: FsCompiledBrief


@router.get("/registry")
async def get_fullstack_registry() -> dict[str, Any]:
    """Return the canonical Full-Stack Studio registry (archetypes, stacks, Vault packs)."""
    return load_fs_registry()


@router.post("/analyze", response_model=FullStackAnalyzeResponse)
async def analyze_fullstack_requirements(
    payload: FullStackAnalyzeRequest,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FullStackAnalyzeResponse:
    """Run pre-flight AI analysis + deterministic Full-Stack brief compilation."""
    detected_arch, detected_conf = detect_fs_archetype(payload.prompt)
    contract: DbContract | None = None
    if (
        payload.config.database.source == "attach_existing"
        and payload.config.database.db_project_slug
    ):
        contract = load_db_studio_contract(
            Path(settings.workspaces_dir), payload.config.database.db_project_slug
        )

    compiled = compile_fullstack_brief(
        payload.config,
        prompt=payload.prompt,
        contract=contract,
    )

    combined_prompt = compiled.markdown
    if payload.answers:
        qa_lines = "\n".join(f"- **{k}:** {v}" for k, v in payload.answers.items() if v.strip())
        if qa_lines:
            combined_prompt += f"\n\n## User Clarifications\n{qa_lines}\n"

    prior_artifacts: dict[str, str] = {}
    if contract is not None:
        prior_artifacts["db_contract"] = contract.model_dump_json(indent=2)

    ctx = AgentContext(
        run_id="fs-preflight",
        task_id="fs-analyze",
        project_name=payload.project_name,
        prompt=combined_prompt,
        task_title="Pre-flight Full-Stack Dynamic Web App requirement analysis",
        prior_artifacts=prior_artifacts,
    )
    analyst = PromptAnalystAgent(llm)
    result = await analyst.run(ctx)
    analysis = PromptAnalysisOutput.model_validate(result.raw_output)

    return FullStackAnalyzeResponse(
        **analysis.model_dump(),
        detected_archetype=detected_arch,
        detected_confidence=detected_conf,
        compiled=compiled,
        attached_contract=contract,
    )


@router.post(
    "/build",
    response_model=FullStackBuildResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def build_fullstack_app(
    payload: FullStackBuildRequest,
    background_tasks: BackgroundTasks,
    session: Annotated[AsyncSession, Depends(get_session)],
    session_factory: Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)],
    llm: Annotated[LLMClient, Depends(get_llm_client)],
    settings: Annotated[Settings, Depends(get_settings)],
    current_user: Annotated[User | None, Depends(get_current_user)],
) -> FullStackBuildResponse:
    """Create a tracked Full-Stack run, persist its studio config, and launch the pipeline."""
    workspaces_dir = Path(settings.workspaces_dir)
    contract: DbContract | None = None
    if (
        payload.config.database.source == "attach_existing"
        and payload.config.database.db_project_slug
    ):
        contract = load_db_studio_contract(
            workspaces_dir, payload.config.database.db_project_slug
        )

    compiled = compile_fullstack_brief(
        payload.config,
        prompt=payload.prompt,
        contract=contract,
    )
    blockers = [i for i in compiled.issues if i.severity == "block"]
    if blockers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="; ".join(b.message for b in blockers),
        )

    is_api_only = (
        not payload.config.frontend.public_pages
        and not payload.config.frontend.admin_modules
    )
    run = Run(
        project_name=payload.project_name.strip(),
        mode=RunMode.BUILD_NEW.value,
        workspace_profile="backend-api" if is_api_only else "dynamic-web",
        owner_user_id=current_user.id if current_user else None,
        prompt=compiled.markdown,
        target_dir=(payload.target_dir or "").strip() or None,
        status=RunStatus.RUNNING.value,
    )
    session.add(run)
    await session.flush()

    try:
        ws_root = resolve_run_workspace_path(
            workspaces_dir, run.id, target_dir=run.target_dir
        )
    except WorkspaceBoundaryError as exc:
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    ws_root.mkdir(parents=True, exist_ok=True)
    save_run_fullstack_config(ws_root, payload.config, compiled)
    save_run_theme_config(
        ws_root,
        ThemeConfig(
            preset=payload.config.frontend.theme_preset,
            surface_style=payload.config.frontend.surface_style,
            corner_style=payload.config.frontend.corner_style,
        ),
    )

    await session.commit()
    await session.refresh(run)

    background_tasks.add_task(
        execute_run_in_background,
        run.id,
        session_factory,
        llm,
        workspaces_dir,
    )

    return FullStackBuildResponse(
        run=RunRead.model_validate(run),
        compiled=compiled,
    )
