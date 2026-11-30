"""Phase 7B: Ingest-to-Refactor workflow with disposable working copy, baseline test run,
scope-checked patching, bounded repair, and structured Git diff / verification reporting.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.agents.backend import BackendAgent
from factory.agents.base import AgentContext, ArtifactSpec
from factory.db.base import utcnow
from factory.db.models import Artifact, GateDecision, Run, Task
from factory.ingestion.intake import IGNORED_DIRS, is_git_url
from factory.llm.base import LLMClient, LLMUsage
from factory.pipelines.ingest_existing import GAP_REVIEW_GATE
from factory.schemas.common import (
    AgentRole,
    ArtifactType,
    GateDecisionType,
    RunMode,
    RunStatus,
    TaskStatus,
)
from factory.tools import (
    ArtifactStore,
    GitError,
    GitTool,
    TestRunResult,
    WorkspaceBoundaryError,
    WorkspaceTool,
    is_test_file_path,
    render_test_report,
    run_workspace_tests,
)

MAX_DIFF_PATCH_CHARS = 120_000
MAX_REPORT_CHARS = 24_000
_SENSITIVE_FILENAMES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
_TASKS_FILES_RE = re.compile(r"\*\*Files:\*\*\s*(.+)")
_BACKTICK_PATH_RE = re.compile(r"`([^`]+)`")


class RefactorPreconditionError(ValueError):
    """Raised when a run is not eligible for applying fixes (409/400)."""


class RefactorScopeError(ValueError):
    """Raised when an agent attempts an out-of-scope or unsafe edit."""


def compute_tree_digest(root: Path) -> tuple[str, int]:
    """Compute a deterministic SHA-256 digest and file count for a directory tree."""
    if not root.exists() or not root.is_dir():
        return "", 0
    resolved = root.resolve()
    hasher = hashlib.sha256()
    count = 0
    for item in sorted(resolved.rglob("*")):
        rel = item.relative_to(resolved)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        if item.is_symlink() or not item.is_file():
            continue
        if item.suffix.lower() in {".db", ".sqlite3", ".pyc"}:
            continue
        try:
            raw = item.read_bytes()
        except OSError:
            continue
        rel_posix = rel.as_posix()
        hasher.update(rel_posix.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(hashlib.sha256(raw).digest())
        hasher.update(b"\n")
        count += 1
    return hasher.hexdigest(), count


def parse_approved_scope(tasks_markdown: str, existing_files: set[str]) -> set[str]:
    """Extract approved target file paths from `docs/tasks.md` (`**Files:** ...`)."""
    scope: set[str] = set()
    for line in tasks_markdown.splitlines():
        m = _TASKS_FILES_RE.search(line)
        if not m:
            continue
        for raw in _BACKTICK_PATH_RE.findall(m.group(1)):
            clean = raw.strip().replace("\\", "/").removeprefix("./").removeprefix("source/")
            if clean and clean != "(none)":
                scope.add(clean)
    if scope:
        return scope
    # Fallback if tasks.md didn't list explicit backtick paths: allow existing non-test files.
    return {p for p in existing_files if not is_test_file_path(p)}


def _validate_work_patch_files(
    specs: list[ArtifactSpec],
    *,
    work_tool: WorkspaceTool,
    allowed_scope: set[str],
    existing_files: dict[str, str],
    allow_test_changes: bool = False,
) -> list[ArtifactSpec]:
    """Validate that every proposed file edit stays inside `work/`, respects `allowed_scope`,
    protects sensitive files / symlinks / Git internals, and never deletes or weakens tests.
    """
    validated: list[ArtifactSpec] = []
    for spec in specs:
        if spec.path == "docs/backend.md":
            continue
        rel = spec.path.strip().replace("\\", "/").removeprefix("./").removeprefix("source/")
        posix = PurePosixPath(rel)
        if posix.is_absolute() or ".." in posix.parts:
            raise RefactorScopeError(f"Path escapes working copy boundary: {spec.path}")
        if any(p.lower() == ".git" for p in posix.parts):
            raise RefactorScopeError(f"Modifying .git internals is forbidden: {spec.path}")
        if posix.name.lower() in _SENSITIVE_FILENAMES or posix.name.lower().startswith(".env"):
            raise RefactorScopeError(f"Modifying sensitive file is forbidden: {spec.path}")

        # Verify against WorkspaceTool boundary & symlink rules
        try:
            work_tool.exists(rel)
        except WorkspaceBoundaryError as exc:
            raise RefactorScopeError(str(exc)) from exc

        # Enforce approved file scope
        if allowed_scope and rel not in allowed_scope:
            raise RefactorScopeError(
                f"File '{rel}' is outside the approved fix plan scope ({sorted(allowed_scope)})"
            )

        # Protect acceptance test suites from being weakened or rewritten unless explicitly in scope
        if is_test_file_path(rel):
            if not allow_test_changes:
                raise RefactorScopeError(
                    f"Modifying test file '{rel}' is forbidden during repair; "
                    "fix the application code instead."
                )
            old_content = existing_files.get(rel, "")
            if old_content:
                old_tests = len(re.findall(r"^\s*def\s+test_", old_content, re.MULTILINE))
                new_tests = len(re.findall(r"^\s*def\s+test_", spec.content, re.MULTILINE))
                has_skip = (
                    "pytest.skip" in spec.content or "@pytest.mark.skip" in spec.content
                )
                if new_tests < old_tests or has_skip:
                    raise RefactorScopeError(
                        f"Weakening or skipping existing tests in '{rel}' is forbidden."
                    )

        validated.append(
            ArtifactSpec(
                name=f"work/{rel}"[:200],
                path=rel,
                artifact_type=spec.artifact_type,
                content=spec.content,
            )
        )
    if not validated:
        raise RefactorScopeError("Agent proposed no valid file edits within the approved scope.")
    return validated


def _prepare_working_copy(source_dir: Path, work_dir: Path) -> str:
    """Create a fresh disposable working copy `<workspace>/work` from `<workspace>/source`
    and record an initial Git baseline commit. Returns the baseline commit SHA.
    """
    if not source_dir.exists() or not source_dir.is_dir():
        raise RefactorPreconditionError("Ingested source snapshot not found in workspace.")

    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    for item in sorted(source_dir.rglob("*")):
        rel = item.relative_to(source_dir)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        if item.is_symlink():
            raise RefactorScopeError(f"Symlink detected in source snapshot: {rel.as_posix()}")
        if item.is_file():
            if item.suffix.lower() in {".db", ".sqlite3", ".pyc"}:
                continue
            target = work_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)

    git = GitTool(work_dir)
    git.ensure_repo()
    git.commit_all("00 baseline: unmodified ingested snapshot")
    sha = git.head_sha(short=True)
    if not sha:
        raise GitError("Could not record Git baseline commit in working copy.")
    return sha


def _read_work_files(work_tool: WorkspaceTool) -> dict[str, str]:
    out: dict[str, str] = {}
    for rel in work_tool.list_files():
        low = rel.lower()
        if low.startswith(("docs/", ".pytest_cache/", "__pycache__/", "node_modules/", ".venv/")):
            continue
        if low.endswith((
            ".db", ".sqlite3", ".pyc", ".png", ".jpg", ".jpeg", ".webp",
            ".gif", ".ico", ".woff", ".woff2", ".ttf", ".eot", ".pdf", ".zip", ".mp4", ".mp3",
        )):
            continue
        try:
            out[rel] = work_tool.read_text(rel)
        except (OSError, UnicodeDecodeError):
            continue
    return out


def _result_to_meta(res: TestRunResult) -> dict[str, Any]:
    return {
        "verdict": res.verdict,
        "passed": res.passed,
        "exit_code": res.exit_code,
        "command": res.command,
        "duration_seconds": res.duration_seconds,
        "timed_out": res.timed_out,
        "skipped": res.skipped,
        "not_run_reason": res.not_run_reason,
        "summary": res.summary,
        "passed_count": res.passed_count,
        "failed_count": res.failed_count + res.error_count,
        "error_count": res.error_count,
        "skipped_count": res.skipped_count,
        "isolated": res.isolated,
        "output": res.combined_output[:MAX_REPORT_CHARS],
    }


async def check_apply_preconditions(
    session: AsyncSession,
    run: Run,
) -> tuple[dict[str, str], GateDecision]:
    """Ensure `run` is an `ingest_existing` run with approved `gap_review` and a task plan."""
    if run.mode != RunMode.INGEST_EXISTING.value:
        raise RefactorPreconditionError(
            "Apply Fixes is only available for 'ingest_existing' runs."
        )

    stmt = (
        select(GateDecision)
        .where(GateDecision.run_id == run.id, GateDecision.gate_name == GAP_REVIEW_GATE)
        .order_by(GateDecision.created_at.desc())
        .limit(1)
    )
    latest_gate = (await session.execute(stmt)).scalar_one_or_none()
    if latest_gate is None or latest_gate.decision != GateDecisionType.APPROVED.value:
        raise RefactorPreconditionError(
            "Cannot apply fixes before the 'gap_review' human gate has been approved."
        )

    art_stmt = (
        select(Artifact)
        .where(Artifact.run_id == run.id)
        .order_by(Artifact.name.asc(), Artifact.version.asc())
    )
    arts = list((await session.execute(art_stmt)).scalars().all())
    by_name = {a.name: a for a in arts}
    if "tasks" not in by_name:
        raise RefactorPreconditionError(
            "Cannot apply fixes before the Tech Lead task plan (docs/tasks.md) has been generated."
        )
    return {name: art.path for name, art in by_name.items()}, latest_gate


def _resolve_local_source_dir(source_path: str | None) -> Path | None:
    if not source_path or is_git_url(source_path):
        return None
    cand = Path(source_path).expanduser().resolve()
    return cand if cand.exists() and cand.is_dir() else None


async def execute_apply_fixes(
    session: AsyncSession,
    run_id: str,
    llm: LLMClient,
    workspaces_dir: Path,
    *,
    max_repair_attempts: int = 2,
    scope_override: list[str] | None = None,
) -> dict[str, Any]:
    """Execute the approved refactor plan on `<workspace>/work`, run baseline & final tests
    in the isolated runner with up to 2 bounded repair cycles, and persist verification data.
    """
    run = await session.get(Run, run_id)
    if run is None:
        raise LookupError(f"Run not found: {run_id}")

    art_paths, _ = await check_apply_preconditions(session, run)

    from factory.tools.workspace import resolve_run_workspace_path

    workspace = WorkspaceTool(
        resolve_run_workspace_path(workspaces_dir, run.id, target_dir=run.target_dir)
    )
    source_dir = workspace.root / "source"
    work_dir = workspace.root / "work"

    # Record original source digest before doing anything so we can prove it was never touched.
    source_snapshot_digest, source_snapshot_count = await asyncio.to_thread(
        compute_tree_digest, source_dir
    )
    original_dir = await asyncio.to_thread(_resolve_local_source_dir, run.source_path)
    original_before_digest = ""
    if original_dir is not None:
        original_before_digest, _ = await asyncio.to_thread(compute_tree_digest, original_dir)

    # Create or reset the Refactor & Verify task records in the run
    existing_tasks = list(
        (
            await session.execute(
                select(Task).where(Task.run_id == run.id).order_by(Task.sequence.asc())
            )
        ).scalars()
    )
    refactor_task = next(
        (t for t in existing_tasks if t.title == "Apply approved fixes to working copy"), None
    )
    next_seq = max((t.sequence for t in existing_tasks), default=-1) + 1
    if refactor_task is None:
        refactor_task = Task(
            run_id=run.id,
            agent_role=AgentRole.BACKEND.value,
            title="Apply approved fixes to working copy",
            description=(
                "Create disposable working copy, run baseline suite, apply scoped fix, and verify."
            ),
            sequence=next_seq,
            status=TaskStatus.RUNNING.value,
            depends_on=[existing_tasks[-1].id] if existing_tasks else [],
            started_at=utcnow(),
        )
        session.add(refactor_task)
    else:
        refactor_task.status = TaskStatus.RUNNING.value
        refactor_task.result_summary = None
        refactor_task.started_at = utcnow()
        refactor_task.finished_at = None

    run.status = RunStatus.RUNNING.value
    await session.commit()

    prior_artifacts: dict[str, str] = {}
    for name, rel_path in art_paths.items():
        if workspace.exists(rel_path):
            prior_artifacts[name] = workspace.read_text(rel_path)

    total_usage = LLMUsage()
    baseline_sha: str | None = None
    working_sha: str | None = None
    baseline_res: TestRunResult | None = None
    attempts: list[TestRunResult] = []
    patched_paths: list[str] = []

    try:
        # 1. Create clean working copy and record Git baseline commit
        baseline_sha = await asyncio.to_thread(_prepare_working_copy, source_dir, work_dir)
        work_tool = WorkspaceTool(work_dir)
        initial_files = await asyncio.to_thread(_read_work_files, work_tool)

        if scope_override:
            allowed_scope = {
                p.strip().replace("\\", "/").removeprefix("./").removeprefix("source/")
                for p in scope_override
                if p.strip()
            }
        else:
            allowed_scope = parse_approved_scope(
                prior_artifacts.get("tasks", ""),
                set(initial_files.keys()),
            )

        # 2. Run baseline test suite in the isolated runner
        baseline_res = await asyncio.to_thread(run_workspace_tests, work_dir)

        # 3. Ask BackendAgent to apply the approved fix plan within allowed_scope
        backend = BackendAgent(llm)
        ctx = AgentContext(
            run_id=run.id,
            task_id=refactor_task.id,
            project_name=run.project_name,
            prompt=run.prompt,
            task_title=refactor_task.title,
            task_description=refactor_task.description,
            prior_artifacts=prior_artifacts,
            workspace_root=str(work_dir),
        )
        refactor_result = await backend.refactor_existing(
            ctx,
            existing_files=initial_files,
            allowed_scope=allowed_scope,
            baseline_test_output=baseline_res.combined_output or baseline_res.summary,
        )
        total_usage = total_usage + refactor_result.usage

        allow_test_edits = any(is_test_file_path(p) for p in allowed_scope)
        valid_specs = _validate_work_patch_files(
            refactor_result.artifacts,
            work_tool=work_tool,
            allowed_scope=allowed_scope,
            existing_files=initial_files,
            allow_test_changes=allow_test_edits,
        )

        artifact_store = ArtifactStore(session, workspace)
        for spec in valid_specs:
            work_tool.write_text(spec.path, spec.content)
            patched_paths.append(spec.path)
            await artifact_store.save(
                run_id=run.id,
                task_id=refactor_task.id,
                name=f"work/{spec.path}"[:200],
                artifact_type=spec.artifact_type,
                path=f"work/{spec.path}",
                content=spec.content,
            )

        working_sha = await asyncio.to_thread(
            GitTool(work_dir).commit_all,
            "01 refactor: apply approved fix plan",
        ) or baseline_sha

        # 4. Run the unchanged test suite against the patched working copy
        current_res = await asyncio.to_thread(run_workspace_tests, work_dir)
        attempts.append(current_res)

        # 5. Up to 2 bounded repair attempts if tests failed (never when not_run or passed)
        for repair_idx in range(1, max_repair_attempts + 1):
            if current_res.passed or current_res.verdict == "not_run" or current_res.skipped:
                break

            current_files = await asyncio.to_thread(_read_work_files, work_tool)
            repair_res = await backend.repair(
                ctx,
                existing_files=current_files,
                test_output=current_res.combined_output or current_res.summary,
                attempt=repair_idx,
            )
            total_usage = total_usage + repair_res.usage

            repair_specs = _validate_work_patch_files(
                repair_res.artifacts,
                work_tool=work_tool,
                allowed_scope=allowed_scope,
                existing_files=initial_files,
                allow_test_changes=False,
            )
            for spec in repair_specs:
                work_tool.write_text(spec.path, spec.content)
                if spec.path not in patched_paths:
                    patched_paths.append(spec.path)
                await artifact_store.save(
                    run_id=run.id,
                    task_id=refactor_task.id,
                    name=f"work/{spec.path}"[:200],
                    artifact_type=spec.artifact_type,
                    path=f"work/{spec.path}",
                    content=spec.content,
                )

            working_sha = (
                await asyncio.to_thread(
                    GitTool(work_dir).commit_all,
                    f"02 repair ({repair_idx}): self-heal test failure",
                )
                or working_sha
            )
            current_res = await asyncio.to_thread(run_workspace_tests, work_dir)
            attempts.append(current_res)

        # 6. Verify that neither source/ nor original source_path was modified
        source_after_digest, _ = await asyncio.to_thread(compute_tree_digest, source_dir)
        original_unchanged = source_after_digest == source_snapshot_digest
        if original_dir is not None:
            orig_after, _ = await asyncio.to_thread(compute_tree_digest, original_dir)
            original_unchanged = original_unchanged and (orig_after == original_before_digest)

        final_res = attempts[-1]
        repair_attempts_used = max(0, len(attempts) - 1)
        report_md = render_test_report(attempts, patched_paths, baseline=baseline_res)
        report_art = await artifact_store.save(
            run_id=run.id,
            task_id=refactor_task.id,
            name="test_report",
            artifact_type=ArtifactType.MARKDOWN,
            path="docs/test_report.md",
            content=report_md,
        )

        verification_payload = {
            "status": final_res.verdict,
            "baseline_commit": baseline_sha,
            "working_commit": working_sha,
            "original_unchanged": original_unchanged,
            "source_digest": source_snapshot_digest,
            "source_file_count": source_snapshot_count,
            "approved_scope": sorted(allowed_scope),
            "patched_files": sorted(set(patched_paths)),
            "repair_attempts": repair_attempts_used,
            "max_repair_attempts": max_repair_attempts,
            "test_report_artifact_id": report_art.id,
            "baseline": _result_to_meta(baseline_res),
            "final": _result_to_meta(final_res),
            "attempts": [_result_to_meta(a) for a in attempts],
            "error": None,
        }
        await artifact_store.save(
            run_id=run.id,
            task_id=refactor_task.id,
            name="verification",
            artifact_type=ArtifactType.JSON,
            path="docs/verification.json",
            content=json.dumps(verification_payload, indent=2) + "\n",
        )

        refactor_task.prompt_tokens += total_usage.prompt_tokens
        refactor_task.completion_tokens += total_usage.completion_tokens
        refactor_task.estimated_cost_usd += total_usage.estimated_cost_usd
        refactor_task.finished_at = utcnow()

        run.prompt_tokens += total_usage.prompt_tokens
        run.completion_tokens += total_usage.completion_tokens
        run.estimated_cost_usd += total_usage.estimated_cost_usd

        if final_res.verdict == "passed":
            refactor_task.status = TaskStatus.COMPLETED.value
            refactor_task.result_summary = (
                f"PASS: Baseline ({baseline_res.passed_count} passed, "
                f"{baseline_res.failed_count + baseline_res.error_count} failed) -> "
                f"After fix ({final_res.passed_count} passed, "
                f"{final_res.failed_count + final_res.error_count} failed); "
                f"repair attempts: {repair_attempts_used}."
            )
            run.status = RunStatus.COMPLETED.value
        elif final_res.verdict == "not_run":
            reason = final_res.not_run_reason or final_res.summary
            runner_down = "Isolated runner unavailable" in reason
            if runner_down:
                refactor_task.status = TaskStatus.FAILED.value
                refactor_task.result_summary = (
                    f"NOT RUN: Patch applied to working copy, but isolated verification could not "
                    f"run ({reason}). Patch preserved for review."
                )
                run.status = RunStatus.FAILED.value
            else:
                refactor_task.status = TaskStatus.COMPLETED.value
                refactor_task.result_summary = (
                    f"APPLIED (NOT RUN): Patch applied to working copy; no offline test suite "
                    f"available for automated verification ({reason}). Review diff before merging."
                )
                run.status = RunStatus.COMPLETED.value
        else:
            refactor_task.status = TaskStatus.FAILED.value
            refactor_task.result_summary = (
                f"FAIL: Verification failed after {repair_attempts_used} repair attempt(s) "
                f"({final_res.passed_count} passed, "
                f"{final_res.failed_count + final_res.error_count} failed). "
                "Patch preserved for review."
            )
            run.status = RunStatus.FAILED.value

        await session.commit()
        with contextlib.suppress(GitError):
            await asyncio.to_thread(
                GitTool(workspace.root).commit_all,
                f"04 refactor: apply approved fix plan ({final_res.verdict})",
            )
        return verification_payload

    except Exception as exc:
        await session.rollback()
        failed_run = await session.get(Run, run_id)
        failed_task = await session.get(Task, refactor_task.id)
        err_msg = f"{type(exc).__name__}: {exc}"

        # Persist verification failure record if possible so the UI can explain why apply failed
        try:
            artifact_store = ArtifactStore(session, workspace)
            fail_payload = {
                "status": "failed",
                "baseline_commit": baseline_sha,
                "working_commit": working_sha,
                "original_unchanged": True,
                "source_digest": source_snapshot_digest,
                "source_file_count": source_snapshot_count,
                "approved_scope": [],
                "patched_files": sorted(set(patched_paths)),
                "repair_attempts": max(0, len(attempts) - 1),
                "max_repair_attempts": max_repair_attempts,
                "test_report_artifact_id": None,
                "baseline": _result_to_meta(baseline_res) if baseline_res else None,
                "final": _result_to_meta(attempts[-1]) if attempts else None,
                "attempts": [_result_to_meta(a) for a in attempts],
                "error": err_msg,
            }
            await artifact_store.save(
                run_id=run_id,
                task_id=refactor_task.id if failed_task else None,
                name="verification",
                artifact_type=ArtifactType.JSON,
                path="docs/verification.json",
                content=json.dumps(fail_payload, indent=2) + "\n",
            )
        except Exception:
            pass

        if failed_task is not None:
            failed_task.status = TaskStatus.FAILED.value
            failed_task.result_summary = err_msg
            failed_task.finished_at = utcnow()
        if failed_run is not None:
            failed_run.status = RunStatus.FAILED.value
        await session.commit()
        raise


async def execute_apply_fixes_in_background(
    run_id: str,
    session_factory: async_sessionmaker[AsyncSession],
    llm: LLMClient,
    workspaces_dir: Path,
    scope_override: list[str] | None = None,
) -> None:
    """Background wrapper for `POST /runs/{run_id}/apply`."""
    try:
        async with session_factory() as session:
            await execute_apply_fixes(
                session,
                run_id,
                llm,
                workspaces_dir,
                scope_override=scope_override,
            )
    except Exception:
        async with session_factory() as session:
            run = await session.get(Run, run_id)
            if run is not None and run.status == RunStatus.RUNNING.value:
                run.status = RunStatus.FAILED.value
                await session.commit()


def build_run_diff_payload(
    run: Run,
    workspace_root: Path,
    artifacts: list[Artifact],
) -> dict[str, Any]:
    """Assemble the run-scoped Git diff & verification response for `GET /runs/{run_id}/diff`."""
    ws_root = workspace_root.resolve()
    work_dir = ws_root / "work"
    source_dir = ws_root / "source"
    verification_file = ws_root / "docs" / "verification.json"

    ver_data: dict[str, Any] | None = None
    if verification_file.is_file():
        try:
            ver_data = json.loads(verification_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            ver_data = None

    report_art = next(
        (
            a
            for a in sorted(artifacts, key=lambda x: x.version, reverse=True)
            if a.name == "test_report"
        ),
        None,
    )

    if not work_dir.is_dir() or not (work_dir / ".git").exists():
        # No working copy yet
        ver_status = ver_data.get("status", "not_applied") if ver_data else "not_applied"
        return {
            "run_id": run.id,
            "mode": run.mode,
            "has_working_copy": False,
            "baseline_commit": ver_data.get("baseline_commit") if ver_data else None,
            "working_commit": ver_data.get("working_commit") if ver_data else None,
            "original_unchanged": True,
            "verification_status": ver_status,
            "repair_attempts": ver_data.get("repair_attempts", 0) if ver_data else 0,
            "max_repair_attempts": ver_data.get("max_repair_attempts", 2) if ver_data else 2,
            "test_report_artifact_id": report_art.id if report_art else None,
            "baseline_test": ver_data.get("baseline") if ver_data else None,
            "final_test": ver_data.get("final") if ver_data else None,
            "error": ver_data.get("error") if ver_data else None,
            "files": [],
            "total_additions": 0,
            "total_deletions": 0,
            "any_test_files_changed": False,
            "patch": "",
            "truncated": False,
        }

    git = GitTool(work_dir)
    commits = git.log()
    baseline_commit = (
        ver_data.get("baseline_commit")
        if ver_data and ver_data.get("baseline_commit")
        else None
    )
    working_commit = git.head_sha(short=True)

    # Determine base commit ref
    if baseline_commit:
        base_ref = baseline_commit
    elif commits:
        base_ref = git._run("rev-list", "--max-parents=0", "HEAD").splitlines()[0][:7]
    else:
        base_ref = "HEAD"
    raw_patch, entries = git.diff_from(base_ref, "HEAD")

    truncated = False
    if len(raw_patch) > MAX_DIFF_PATCH_CHARS:
        raw_patch = raw_patch[:MAX_DIFF_PATCH_CHARS] + "\n... (patch truncated)\n"
        truncated = True

    original_unchanged = True
    if ver_data and "source_digest" in ver_data and source_dir.is_dir():
        current_digest, _ = compute_tree_digest(source_dir)
        if ver_data["source_digest"]:
            original_unchanged = current_digest == ver_data["source_digest"]
        if run.source_path and not is_git_url(run.source_path):
            orig_cand = Path(run.source_path).expanduser().resolve()
            if orig_cand.is_dir() and ver_data["source_digest"]:
                orig_digest, _ = compute_tree_digest(orig_cand)
                original_unchanged = original_unchanged and (
                    orig_digest == ver_data["source_digest"]
                )

    files_out = []
    total_adds = 0
    total_dels = 0
    any_tests = False
    for entry in entries:
        total_adds += entry.additions
        total_dels += entry.deletions
        if entry.is_test:
            any_tests = True
        files_out.append(
            {
                "path": entry.path,
                "status": entry.status,
                "additions": entry.additions,
                "deletions": entry.deletions,
                "is_test": entry.is_test,
                "patch": entry.patch[:MAX_DIFF_PATCH_CHARS],
                "hunks": [
                    {
                        "header": h.header,
                        "old_start": h.old_start,
                        "old_count": h.old_count,
                        "new_start": h.new_start,
                        "new_count": h.new_count,
                        "lines": [
                            {
                                "line_type": ln.line_type,
                                "marker": ln.marker,
                                "old_lineno": ln.old_lineno,
                                "new_lineno": ln.new_lineno,
                                "content": ln.content,
                            }
                            for ln in h.lines
                        ],
                    }
                    for h in entry.hunks
                ],
            }
        )

    return {
        "run_id": run.id,
        "mode": run.mode,
        "has_working_copy": True,
        "baseline_commit": base_ref,
        "working_commit": working_commit,
        "original_unchanged": original_unchanged,
        "verification_status": ver_data.get("status", "not_run") if ver_data else "not_run",
        "repair_attempts": ver_data.get("repair_attempts", 0) if ver_data else 0,
        "max_repair_attempts": ver_data.get("max_repair_attempts", 2) if ver_data else 2,
        "test_report_artifact_id": report_art.id if report_art else None,
        "baseline_test": ver_data.get("baseline") if ver_data else None,
        "final_test": ver_data.get("final") if ver_data else None,
        "error": ver_data.get("error") if ver_data else None,
        "files": files_out,
        "total_additions": total_adds,
        "total_deletions": total_dels,
        "any_test_files_changed": any_tests,
        "patch": raw_patch,
        "truncated": truncated,
    }
