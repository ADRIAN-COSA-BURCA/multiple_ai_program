"""Iterative follow-up workflow: apply new feature or modification requests to a run workspace."""

from __future__ import annotations

import asyncio
import base64
import contextlib
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.agents.backend import BackendAgent
from factory.agents.base import AgentContext
from factory.agents.visual_rework import VisualReworkAgent
from factory.db.base import utcnow
from factory.db.models import Artifact, Run, Task
from factory.llm.base import LLMClient, LLMImage, LLMUsage
from factory.schemas.common import AgentRole, ArtifactType, RunMode, RunStatus, TaskStatus
from factory.tools import (
    ArtifactStore,
    GitError,
    GitTool,
    TestRunResult,
    WorkspaceTool,
    render_test_report,
    run_workspace_tests,
)
from factory.tools.photo_manager import localize_static_site_photos
from factory.tools.static_verifier import auto_heal_static_site, verify_static_site
from factory.tools.vault import VaultTool, seed_builtin_vault_packs
from factory.tools.workspace import resolve_run_workspace_path

_SKIP_PREFIXES = ("docs/", "source/", ".pytest_cache/", "__pycache__/", "node_modules/", ".git/")
_SKIP_SUFFIXES = (".db", ".sqlite3", ".pyc", ".png", ".jpg", ".jpeg", ".gif", ".zip", ".exe")
_STYLE_OR_SCRIPT_EDIT_RE = re.compile(
    r"\b(css|style|styles|styling|color|colour|font|theme|dark\s+mode|light\s+mode|"
    r"javascript|script|animation|transition|hover|responsive|breakpoint)\b",
    re.IGNORECASE,
)
_VAULT_LIB_PREFIXES = (
    "frontend/assets/css/",
    "frontend/assets/js/",
    "frontend/assets/images/",
)
_CUSTOM_OVERRIDE_NAMES = {"site-overrides.css", "custom.css", "app.js", "main.js"}


def _prune_vault_library_files(
    existing_files: dict[str, str],
    instruction: str,
    focus_set: set[str] | None,
) -> dict[str, str]:
    """Prune untouched pre-injected Vault CSS/JS/SVG library files from LLM input context.

    Dramatically reduces prompt tokens on static-site updates (copy changes, new sections,
    page edits) while keeping all HTML pages, custom override files, and any file
    explicitly referenced by name or style/script intent.
    """
    if focus_set:
        return existing_files

    inst_lower = (instruction or "").lower()
    mentions_style_or_script = bool(_STYLE_OR_SCRIPT_EDIT_RE.search(inst_lower))

    pruned: dict[str, str] = {}
    for rel_path, content in existing_files.items():
        norm = rel_path.replace("\\", "/")
        basename = norm.rsplit("/", 1)[-1].lower()
        is_vault_lib = norm.startswith(_VAULT_LIB_PREFIXES) and basename not in _CUSTOM_OVERRIDE_NAMES

        if is_vault_lib:
            if basename in inst_lower or (mentions_style_or_script and len(content) <= 8000):
                pruned[rel_path] = content
            continue

        pruned[rel_path] = content

    # Safety fallback: never return an empty dict if files existed
    return pruned or existing_files


class IteratePreconditionError(ValueError):
    """Raised when a run cannot accept an iterative follow-up change."""


def _resolve_target_root(run: Run, workspace_root: Path) -> tuple[Path, str]:
    """Return ``(target_dir, artifact_path_prefix)`` for iterating on a run workspace."""
    if run.mode == RunMode.INGEST_EXISTING.value:
        work_dir = workspace_root / "work"
        if not work_dir.is_dir():
            raise IteratePreconditionError(
                "For ingested repositories, click 'Apply Approved Fix Plan' first to create "
                "the disposable working copy before iterating."
            )
        return work_dir, "work/"
    if not workspace_root.is_dir():
        raise IteratePreconditionError("Run workspace does not exist yet. Start the run first.")
    return workspace_root, ""


def _read_workspace_files(tool: WorkspaceTool) -> dict[str, str]:
    out: dict[str, str] = {}
    for rel in tool.list_files():
        low = rel.lower()
        if low.startswith(_SKIP_PREFIXES) or low.endswith(_SKIP_SUFFIXES):
            continue
        try:
            out[rel] = tool.read_text(rel)
        except (OSError, UnicodeDecodeError):
            continue
    return out


def check_iterate_preconditions(
    run: Run, workspaces_dir: Path, *, allow_running: bool = False
) -> tuple[Path, str]:
    """Validate that ``run`` is idle (unless ``allow_running``) and has a materialized workspace."""
    blocked = {RunStatus.PENDING.value} if allow_running else {RunStatus.RUNNING.value, RunStatus.PENDING.value}
    if run.status in blocked:
        raise IteratePreconditionError(
            f"Cannot iterate on a run while its status is '{run.status}'."
        )
    if run.status == RunStatus.AWAITING_APPROVAL.value:
        raise IteratePreconditionError(
            "Run is paused at a human gate. Approve or reject the gate before iterating."
        )
    workspace_root = resolve_run_workspace_path(
        workspaces_dir, run.id, target_dir=run.target_dir
    )
    return _resolve_target_root(run, workspace_root)


def _save_rework_screenshots(
    workspace_root: Path, screenshots: list[LLMImage]
) -> list[str]:
    """Persist attached rework screenshots into ``<workspace>/.factory/rework_screenshots/``."""
    saved: list[str] = []
    dest_dir = workspace_root / ".factory" / "rework_screenshots"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for idx, img in enumerate(screenshots, start=1):
        safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", img.filename or f"screenshot_{idx}.png")
        if "." not in safe_name:
            safe_name += ".png"
        target = dest_dir / f"{idx:02d}_{safe_name}"
        raw_b64 = img.data_base64.split(",", 1)[-1].strip()
        with contextlib.suppress(Exception):
            target.write_bytes(base64.b64decode(raw_b64))
            saved.append(f".factory/rework_screenshots/{target.name}")
    return saved


async def execute_iterate_run(
    session: AsyncSession,
    run_id: str,
    llm: LLMClient,
    workspaces_dir: Path,
    *,
    instruction: str,
    target_files: list[str] | None = None,
    screenshots: list[dict[str, str]] | None = None,
    max_repair_attempts: int = 2,
) -> dict[str, Any]:
    """Apply a user follow-up feature/change request (with optional screenshots) to a workspace."""
    run = await session.get(Run, run_id)
    if run is None:
        raise LookupError(f"Run not found: {run_id}")

    workspace_root = resolve_run_workspace_path(
        workspaces_dir, run.id, target_dir=run.target_dir
    )
    target_dir, path_prefix = check_iterate_preconditions(
        run, workspaces_dir, allow_running=True
    )
    workspace = WorkspaceTool(workspace_root)
    target_tool = WorkspaceTool(target_dir)

    llm_images: list[LLMImage] = [
        LLMImage(
            data_base64=s.get("data_base64", ""),
            mime_type=s.get("mime_type", "image/png"),
            filename=s.get("filename", f"screenshot_{idx + 1}.png"),
        )
        for idx, s in enumerate(screenshots or [])
        if s.get("data_base64")
    ]
    is_visual_rework = bool(llm_images)

    existing_tasks = list(
        (
            await session.execute(
                select(Task).where(Task.run_id == run.id).order_by(Task.sequence.asc())
            )
        ).scalars()
    )
    next_seq = max((t.sequence for t in existing_tasks), default=-1) + 1
    short_title = instruction.strip().splitlines()[0][:80]
    task_prefix = "Visual Rework" if is_visual_rework else "Iterate"
    iterate_task = Task(
        run_id=run.id,
        agent_role=AgentRole.FRONTEND.value if is_visual_rework else AgentRole.BACKEND.value,
        title=f"{task_prefix}: {short_title}",
        description=instruction.strip()[:2000],
        sequence=next_seq,
        status=TaskStatus.RUNNING.value,
        result_summary=(
            f"[Stage 1/4] Preparing workspace context and {len(llm_images)} screenshot(s)..."
            if is_visual_rework
            else "[Stage 1/4] Preparing workspace context and Vault blueprints..."
        ),
        depends_on=[existing_tasks[-1].id] if existing_tasks else [],
        started_at=utcnow(),
    )
    session.add(iterate_task)
    run.status = RunStatus.RUNNING.value
    await session.commit()

    # Load prior planning docs for context
    art_stmt = (
        select(Artifact)
        .where(Artifact.run_id == run.id)
        .order_by(Artifact.name.asc(), Artifact.version.asc())
    )
    arts = list((await session.execute(art_stmt)).scalars().all())
    prior_artifacts: dict[str, str] = {}
    for art in arts:
        if art.name in {"prd", "architecture", "auth_spec", "tasks", "repo_map", "vault_manifest"} and (
            workspace.exists(art.path)
        ):
            prior_artifacts[art.name] = workspace.read_text(art.path)

    total_usage = LLMUsage()
    updated_paths: list[str] = []
    attempts: list[TestRunResult] = []

    try:
        # Zero-token on-demand Vault injection for newly requested features/components
        await seed_builtin_vault_packs(session)
        vault_tool = VaultTool(session)
        newly_matched = await vault_tool.select_relevant_entries(
            instruction, mode=run.mode, max_packs=6
        )
        if newly_matched:
            inj = vault_tool.inject_entries_into_workspace(target_dir, newly_matched)
            if inj.injected_count > 0 and inj.manifest_markdown:
                existing_manifest = prior_artifacts.get("vault_manifest", "")
                prior_artifacts["vault_manifest"] = (
                    f"{existing_manifest}\n\n## Newly Injected Vault Assets (0 LLM Tokens)\n"
                    f"{inj.manifest_markdown}"
                ).strip()

        existing_files = await asyncio.to_thread(_read_workspace_files, target_tool)
        focus_set = (
            {p.strip().replace("\\", "/").removeprefix("./") for p in target_files if p.strip()}
            if target_files
            else None
        )
        prompt_files = _prune_vault_library_files(existing_files, instruction, focus_set)

        backend = BackendAgent(llm)
        ctx = AgentContext(
            run_id=run.id,
            task_id=iterate_task.id,
            project_name=run.project_name,
            prompt=run.prompt,
            task_title=iterate_task.title,
            task_description=iterate_task.description,
            prior_artifacts=prior_artifacts,
            workspace_root=str(target_dir),
        )
        visual_diagnosis = ""
        if is_visual_rework:
            iterate_task.result_summary = (
                f"[Stage 2/4] Visual Rework Agent inspecting {len(llm_images)} screenshot(s) "
                f"and {len(prompt_files)} workspace file(s)..."
            )
            await session.commit()
            await asyncio.to_thread(_save_rework_screenshots, workspace_root, llm_images)
            rework_agent = VisualReworkAgent(llm)
            result, visual_diagnosis = await rework_agent.rework(
                ctx,
                existing_files=prompt_files,
                instruction=instruction,
                screenshots=llm_images,
                target_files=focus_set,
            )
        else:
            iterate_task.result_summary = (
                f"[Stage 2/4] AI Engineer analyzing request across {len(prompt_files)} workspace file(s)..."
            )
            await session.commit()
            result = await backend.iterate_workspace(
                ctx,
                existing_files=prompt_files,
                instruction=instruction,
                target_files=focus_set,
            )
        total_usage = total_usage + result.usage

        artifact_store = ArtifactStore(session, workspace)
        for spec in result.artifacts:
            if spec.path == "docs/backend.md":
                continue
            target_tool.write_text(spec.path, spec.content)
            updated_paths.append(spec.path)
            rel_art_path = f"{path_prefix}{spec.path}"
            await artifact_store.save(
                run_id=run.id,
                task_id=iterate_task.id,
                name=rel_art_path[:200],
                artifact_type=spec.artifact_type,
                path=rel_art_path,
                content=spec.content,
            )

        if is_visual_rework and visual_diagnosis:
            rework_md = (
                f"# Visual Rework Report\n\n"
                f"**User Request:** {instruction.strip()}\n\n"
                f"**Screenshots Attached:** {len(llm_images)}\n\n"
                f"## Visual Diagnosis\n\n{visual_diagnosis.strip()}\n\n"
                f"## Patched Files ({len(updated_paths)})\n\n"
                + "\n".join(f"- `{p}`" for p in sorted(set(updated_paths)))
                + "\n"
            )
            await artifact_store.save(
                run_id=run.id,
                task_id=iterate_task.id,
                name="visual_rework_report",
                artifact_type=ArtifactType.MARKDOWN,
                path="docs/visual_rework_report.md",
                content=rework_md,
            )

        iterate_task.result_summary = (
            f"[Stage 3/4] Applied patches to {len(updated_paths)} file(s). "
            f"Running static HTML/CSS/JS & test verification..."
        )
        await session.commit()

        # Verify in isolated runner + zero-token static HTML/Vault integrity check
        def _run_iterate_checks() -> TestRunResult:
            auto_heal_static_site(target_dir)
            localize_static_site_photos(target_dir)
            res = run_workspace_tests(target_dir)
            static_check = verify_static_site(target_dir)
            if not static_check.passed:
                merged_err = (
                    f"{res.stderr}\n\n{static_check.report_text}".strip()
                    if res.stderr.strip()
                    else static_check.report_text
                )
                return TestRunResult(
                    passed=False,
                    exit_code=1,
                    command=f"{res.command} && static_verifier" if res.command else "static_verifier",
                    stdout=res.stdout,
                    stderr=merged_err,
                    duration_seconds=res.duration_seconds,
                    skipped=False,
                    verdict="failed",
                    summary=static_check.summary,
                    failed_count=max(res.failed_count, len(static_check.issues)),
                )
            return res

        current_res = await asyncio.to_thread(_run_iterate_checks)
        attempts.append(current_res)

        for repair_idx in range(1, max_repair_attempts + 1):
            if current_res.passed or current_res.verdict == "not_run" or current_res.skipped:
                break
            iterate_task.result_summary = (
                f"[Stage 3/4] Verification failed — self-healing attempt "
                f"{repair_idx}/{max_repair_attempts}..."
            )
            await session.commit()
            current_files = await asyncio.to_thread(_read_workspace_files, target_tool)
            repair_res = await backend.repair(
                ctx,
                existing_files=current_files,
                test_output=current_res.combined_output or current_res.summary,
                attempt=repair_idx,
            )
            total_usage = total_usage + repair_res.usage
            for spec in repair_res.artifacts:
                if spec.path == "docs/backend.md":
                    continue
                target_tool.write_text(spec.path, spec.content)
                if spec.path not in updated_paths:
                    updated_paths.append(spec.path)
                rel_art_path = f"{path_prefix}{spec.path}"
                await artifact_store.save(
                    run_id=run.id,
                    task_id=iterate_task.id,
                    name=rel_art_path[:200],
                    artifact_type=spec.artifact_type,
                    path=rel_art_path,
                    content=spec.content,
                )
            current_res = await asyncio.to_thread(_run_iterate_checks)
            attempts.append(current_res)

        final_res = attempts[-1]
        report_md = render_test_report(attempts, updated_paths)
        await artifact_store.save(
            run_id=run.id,
            task_id=iterate_task.id,
            name="test_report",
            artifact_type=ArtifactType.MARKDOWN,
            path="docs/test_report.md",
            content=report_md,
        )

        iterate_task.prompt_tokens += total_usage.prompt_tokens
        iterate_task.completion_tokens += total_usage.completion_tokens
        iterate_task.estimated_cost_usd += total_usage.estimated_cost_usd
        iterate_task.finished_at = utcnow()

        run.prompt_tokens += total_usage.prompt_tokens
        run.completion_tokens += total_usage.completion_tokens
        run.estimated_cost_usd += total_usage.estimated_cost_usd

        diag_note = (
            f" Diagnosis: {visual_diagnosis.strip()[:220]}"
            if is_visual_rework and visual_diagnosis.strip()
            else ""
        )
        if final_res.verdict == "passed":
            iterate_task.status = TaskStatus.COMPLETED.value
            iterate_task.result_summary = (
                f"[Stage 4/4] Applied changes to {len(updated_paths)} file(s); verification passed "
                f"({final_res.summary}).{diag_note}"
            )
            run.status = RunStatus.COMPLETED.value
        elif final_res.verdict == "not_run":
            reason = final_res.not_run_reason or final_res.summary
            if "Isolated runner unavailable" in reason:
                iterate_task.status = TaskStatus.FAILED.value
                iterate_task.result_summary = f"Applied changes, but runner unavailable ({reason})."
                run.status = RunStatus.FAILED.value
            else:
                iterate_task.status = TaskStatus.COMPLETED.value
                iterate_task.result_summary = (
                    f"[Stage 4/4] Applied changes to {len(updated_paths)} file(s); static verification "
                    f"passed ({reason}).{diag_note}"
                )
                run.status = RunStatus.COMPLETED.value
        else:
            iterate_task.status = TaskStatus.FAILED.value
            iterate_task.result_summary = (
                f"Applied changes to {len(updated_paths)} file(s), but verification failed "
                f"({final_res.summary}).{diag_note}"
            )
            run.status = RunStatus.FAILED.value

        await session.commit()

        commit_msg = f"{next_seq + 1:02d} {AgentRole.BACKEND.value}: Iterate: {short_title}"
        with contextlib.suppress(GitError):
            await asyncio.to_thread(GitTool(workspace.root).commit_all, commit_msg)
            if target_dir != workspace.root:
                await asyncio.to_thread(GitTool(target_dir).commit_all, commit_msg)

        return {
            "status": final_res.verdict,
            "updated_files": sorted(set(updated_paths)),
            "summary": iterate_task.result_summary,
        }
    except Exception as exc:
        await session.rollback()
        failed_run = await session.get(Run, run_id)
        failed_task = await session.get(Task, iterate_task.id)
        if failed_task is not None:
            failed_task.status = TaskStatus.FAILED.value
            failed_task.result_summary = f"{type(exc).__name__}: {exc}"
            failed_task.finished_at = utcnow()
        if failed_run is not None:
            failed_run.status = RunStatus.FAILED.value
        await session.commit()
        raise


async def execute_iterate_run_in_background(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: str,
    llm: LLMClient,
    workspaces_dir: Path,
    *,
    instruction: str,
    target_files: list[str] | None = None,
    screenshots: list[dict[str, str]] | None = None,
) -> None:
    """Background task entry point for ``POST /runs/{run_id}/iterate``."""
    async with session_factory() as session:
        try:
            await execute_iterate_run(
                session,
                run_id,
                llm,
                workspaces_dir,
                instruction=instruction,
                target_files=target_files,
                screenshots=screenshots,
            )
        except Exception as exc:
            logger.exception("Background iterate/rework failed for run %s: %s", run_id, exc)
            with contextlib.suppress(Exception):
                await session.rollback()
                stuck_run = await session.get(Run, run_id)
                if stuck_run is not None and stuck_run.status == RunStatus.RUNNING.value:
                    stuck_run.status = RunStatus.FAILED.value
                    await session.commit()
