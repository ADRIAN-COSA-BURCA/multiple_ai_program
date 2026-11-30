"""QA Verifier agent: runs generated pytest suites and drives a self-healing repair loop."""

import asyncio
from pathlib import Path

from pydantic import BaseModel

from factory.agents.backend import BackendAgent
from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.llm.base import LLMClient, LLMUsage
from factory.schemas.common import AgentRole, ArtifactType
from factory.tools.photo_manager import localize_static_site_photos
from factory.tools.static_verifier import auto_heal_static_site, verify_static_site
from factory.tools.test_runner import TestRunResult, render_test_report, run_workspace_tests
from factory.tools.workspace import WorkspaceTool


class _UnusedQASchema(BaseModel):
    ok: bool = True


class QAVerifierAgent(BaseAgent[_UnusedQASchema]):
    """Executes pytest in the run workspace and asks BackendAgent to repair failures."""

    role = AgentRole.QA
    system_prompt = "QA Verifier"
    output_schema = _UnusedQASchema

    def __init__(
        self,
        llm: LLMClient,
        backend_agent: BackendAgent,
        *,
        max_repair_attempts: int = 2,
        timeout_seconds: int = 60,
    ) -> None:
        super().__init__(llm)
        self._backend = backend_agent
        self._max_repair_attempts = max_repair_attempts
        self._timeout_seconds = timeout_seconds

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: _UnusedQASchema, usage: LLMUsage) -> AgentResult:
        return AgentResult(summary="ok", usage=usage)

    async def run(self, ctx: AgentContext) -> AgentResult:
        if not ctx.workspace_root:
            raise ValueError("QAVerifierAgent requires ctx.workspace_root")

        root = Path(ctx.workspace_root)
        workspace = WorkspaceTool(root)

        attempts: list[TestRunResult] = []
        total_usage = LLMUsage()
        patched_specs: dict[str, ArtifactSpec] = {}

        def _run_all_checks() -> TestRunResult:
            auto_heal_static_site(root)
            localize_static_site_photos(root)
            res = run_workspace_tests(root, timeout_seconds=self._timeout_seconds)
            static_check = verify_static_site(root)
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

        result = await asyncio.to_thread(_run_all_checks)
        attempts.append(result)

        for repair_num in range(1, self._max_repair_attempts + 1):
            if result.passed or result.verdict == "not_run" or result.skipped:
                break

            existing_files: dict[str, str] = {}
            for rel in workspace.list_files():
                low = rel.lower()
                if low.startswith(("docs/", ".pytest_cache/", "__pycache__/", "node_modules/", ".venv/", "dist/")):
                    continue
                if low.endswith((
                    ".db", ".sqlite3", ".pyc", ".png", ".jpg", ".jpeg", ".webp",
                    ".gif", ".ico", ".woff", ".woff2", ".ttf", ".eot", ".pdf", ".zip", ".mp4", ".mp3",
                )):
                    continue
                try:
                    existing_files[rel] = workspace.read_text(rel)
                except (OSError, UnicodeDecodeError):
                    continue
            try:
                repair_res = await self._backend.repair(
                    ctx,
                    existing_files=existing_files,
                    test_output=result.combined_output or result.summary,
                    attempt=repair_num,
                )
            except ValueError as exc:
                from factory.tools.workspace import WorkspaceBoundaryError

                if isinstance(exc, WorkspaceBoundaryError):
                    raise
                # Patch mismatch on this attempt — continue to next repair attempt gracefully
                continue
            total_usage = total_usage + repair_res.usage

            for spec in repair_res.artifacts:
                if spec.path == "docs/backend.md":
                    continue
                workspace.write_text(spec.path, spec.content)
                patched_specs[spec.path] = spec

            result = await asyncio.to_thread(_run_all_checks)
            attempts.append(result)

        report_md = render_test_report(attempts, list(patched_specs.keys()))
        artifacts = list(patched_specs.values()) + [
            ArtifactSpec(
                name="test_report",
                path="docs/test_report.md",
                artifact_type=ArtifactType.MARKDOWN,
                content=report_md,
            )
        ]
        photo_guide_path = root / "frontend" / "assets" / "photos" / "PHOTO_GUIDE.md"
        if photo_guide_path.is_file():
            artifacts.append(
                ArtifactSpec(
                    name="photo_guide",
                    path="frontend/assets/photos/PHOTO_GUIDE.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=photo_guide_path.read_text(encoding="utf-8", errors="replace"),
                )
            )

        if result.verdict == "not_run" or result.skipped:
            reason = result.not_run_reason or "no runnable test files found"
            summary = f"NOT RUN: {reason}"
        elif result.passed and len(attempts) == 1:
            summary = f"PASS: All tests passed on attempt 1 ({result.summary})."
        elif result.passed:
            summary = (
                f"PASS (self-healed): Tests passed after {len(attempts) - 1} repair "
                f"attempt(s) ({result.summary})."
            )
        else:
            summary = (
                f"FAIL: Tests still failing after {self._max_repair_attempts} repair "
                f"attempts ({result.summary}). See docs/test_report.md."
            )

        return AgentResult(
            summary=summary,
            artifacts=artifacts,
            raw_output={
                "verdict": result.verdict,
                "passed": result.passed,
                "attempts": len(attempts),
                "repaired_files": sorted(patched_specs.keys()),
            },
            usage=total_usage,
        )
