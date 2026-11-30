"""Glue between a stored run and the orchestrator: pick the pipeline and execute it."""

import asyncio
import logging
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.config import get_settings
from factory.db.models import Artifact, Run, Task
from factory.ingestion import intake_repository, render_repo_map, scan_repository
from factory.llm.base import LLMClient
from factory.orchestrator import FactoryOrchestrator, OrchestratorState, TaskStep
from factory.pipelines.build_new import BUILD_NEW_STEPS, STATIC_BUILD_STEPS, build_registry
from factory.pipelines.ingest_existing import INGEST_EXISTING_STEPS
from factory.schemas.common import ArtifactType, RunMode, RunStatus
from factory.studio import load_run_studio_config
from factory.tools import (
    ArtifactStore,
    GitError,
    GitTool,
    MediaAssetTool,
    WorkspaceTool,
    detect_media_requests,
)
from factory.tools.themes import ThemeConfig, inject_theme_preset, load_run_theme_config
from factory.tools.vault import (
    VaultTool,
    is_static_website_prompt,
    seed_builtin_vault_packs,
)
from factory.tools.workspace import resolve_run_workspace_path

logger = logging.getLogger(__name__)


class PipelineNotAvailableError(ValueError):
    """Raised when a run mode has no pipeline yet."""


def steps_for(mode: str, *, prompt: str = "") -> list[TaskStep]:
    if mode == RunMode.BUILD_NEW.value:
        if prompt and is_static_website_prompt(prompt):
            return STATIC_BUILD_STEPS
        return BUILD_NEW_STEPS
    if mode == RunMode.INGEST_EXISTING.value:
        return INGEST_EXISTING_STEPS
    raise PipelineNotAvailableError(f"No pipeline is available yet for mode '{mode}'")


def gate_names_for(mode: str) -> set[str]:
    return {step.gate_after for step in steps_for(mode) if step.gate_after}


async def _prepare_ingestion_workspace(
    session: AsyncSession, run: Run, workspaces_dir: Path
) -> None:
    """Copy/clone the existing repo into `<workspace>/source` and emit `docs/repo_map.md`."""
    existing_map = (
        await session.execute(
            select(Artifact).where(Artifact.run_id == run.id, Artifact.name == "repo_map").limit(1)
        )
    ).scalar_one_or_none()
    if existing_map is not None:
        return

    if not run.source_path:
        raise ValueError("source_path is required for ingest_existing runs")

    workspace = WorkspaceTool(workspaces_dir / run.id)
    source_dir = await asyncio.to_thread(intake_repository, run.source_path, workspace.root)
    scan = await asyncio.to_thread(scan_repository, source_dir)
    repo_map_md = render_repo_map(scan)

    store = ArtifactStore(session, workspace)
    await store.save(
        run_id=run.id,
        task_id=None,
        name="repo_map",
        artifact_type=ArtifactType.MARKDOWN,
        path="docs/repo_map.md",
        content=repo_map_md,
    )
    await session.commit()

    try:
        await asyncio.to_thread(
            GitTool(workspace.root).commit_all, "00 intake: scan existing repository"
        )
    except GitError as exc:
        logger.warning("Workspace git commit skipped after intake: %s", exc)


async def execute_run(
    session: AsyncSession, run_id: str, llm: LLMClient, workspaces_dir: Path
) -> OrchestratorState:
    """Start a new run, or continue one that is paused at a gate or has failed."""
    run = await session.get(Run, run_id)
    if run is None:
        raise LookupError(f"Run not found: {run_id}")

    steps = steps_for(run.mode, prompt=run.prompt)
    ws_root = resolve_run_workspace_path(
        workspaces_dir, run_id, target_dir=run.target_dir
    )
    ws_root.mkdir(parents=True, exist_ok=True)

    # 1. Ensure builtin vault assets are seeded
    await seed_builtin_vault_packs(session)

    # 2. Inject relevant pre-built Vault modules into workspace (Zero-Token boost)
    vault_tool = VaultTool(session)
    pinned_vault_slugs: list[str] | None = None
    if run.mode == RunMode.BUILD_NEW.value:
        studio_data = load_run_studio_config(ws_root)
        if studio_data is not None:
            _studio_cfg, studio_compiled = studio_data
            if studio_compiled.vault.slugs:
                pinned_vault_slugs = list(studio_compiled.vault.slugs)
                logger.info(
                    "Run %s: Using Project Studio pinned Vault slugs (%d packs).",
                    run_id,
                    len(pinned_vault_slugs),
                )
    matched_vault = await vault_tool.select_relevant_entries(
        run.prompt, mode=run.mode, pinned_slugs=pinned_vault_slugs
    )
    vault_manifest_md = ""
    if matched_vault:
        inj_summary = vault_tool.inject_entries_into_workspace(ws_root, matched_vault)
        if inj_summary.injected_count > 0:
            logger.info(
                "Run %s: Zero-token injected %d vault file(s) (%s). Estimated tokens saved: ~%d",
                run_id,
                inj_summary.injected_count,
                ", ".join(inj_summary.injected_entries),
                inj_summary.tokens_saved_estimate,
            )
        vault_manifest_md = inj_summary.manifest_markdown

    # 2b. Apply Theme & Style Preset override (Zero-Token visual differentiation)
    if run.mode == RunMode.BUILD_NEW.value:
        saved_theme = load_run_theme_config(ws_root)
        if saved_theme is not None or matched_vault:
            active_theme = saved_theme or ThemeConfig(preset="auto")
            _theme_path, theme_info, theme_manifest_section = inject_theme_preset(
                ws_root, active_theme, prompt=run.prompt
            )
            vault_manifest_md = (vault_manifest_md or "# Pre-Built Vault Assets & Theme\n") + theme_manifest_section
            logger.info(
                "Run %s: Applied theme preset '%s' (%s mode).",
                run_id,
                theme_info.id,
                theme_info.default_mode,
            )

    if vault_manifest_md:
        existing_vault_manifest = (
            await session.execute(
                select(Artifact)
                .where(Artifact.run_id == run.id, Artifact.name == "vault_manifest")
                .limit(1)
            )
        ).scalar_one_or_none()
        if existing_vault_manifest is None:
            store = ArtifactStore(session, WorkspaceTool(ws_root))
            await store.save(
                run_id=run.id,
                task_id=None,
                name="vault_manifest",
                artifact_type=ArtifactType.MARKDOWN,
                path="docs/vault_manifest.md",
                content=vault_manifest_md,
            )
            await session.commit()

    # 3. Tier 3 On-Demand AI Media Generation (runs ONLY when prompt explicitly requests it)
    settings = get_settings()
    if settings.media_generation_enabled:
        media_requests = detect_media_requests(
            run.prompt, max_images=settings.media_max_images_per_run
        )
        if media_requests:
            existing_manifest = (
                await session.execute(
                    select(Artifact)
                    .where(Artifact.run_id == run.id, Artifact.name == "media_manifest")
                    .limit(1)
                )
            ).scalar_one_or_none()
            if existing_manifest is None:
                media_tool = MediaAssetTool(
                    api_key=settings.gemini_api_key,
                    model=settings.media_image_model,
                    enable_remote=(settings.llm_provider != "fake"),
                )
                media_summary = await media_tool.generate_assets(ws_root, media_requests)
                if media_summary.triggered and media_summary.manifest_markdown:
                    store = ArtifactStore(session, WorkspaceTool(ws_root))
                    await store.save(
                        run_id=run.id,
                        task_id=None,
                        name="media_manifest",
                        artifact_type=ArtifactType.MARKDOWN,
                        path="docs/media_manifest.md",
                        content=media_summary.manifest_markdown,
                    )
                    await session.commit()
                    logger.info(
                        "Run %s: Tier 3 generated %d custom media asset(s) (%s).",
                        run_id,
                        len(media_summary.assets),
                        ", ".join(a.rel_path for a in media_summary.assets),
                    )

    if run.mode == RunMode.INGEST_EXISTING.value:
        await _prepare_ingestion_workspace(session, run, workspaces_dir)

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
            if run is not None and run.status in (RunStatus.RUNNING.value, RunStatus.PENDING.value):
                run.status = RunStatus.FAILED.value
                await session.commit()
