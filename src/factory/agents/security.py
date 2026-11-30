"""Adversarial Code + Security Reviewer agent with configurable depth and auto-fix loop.

Audits generated or ingested code across three lenses:
1. Application Security & OWASP compliance.
2. Frontend <-> Backend API contract alignment (paths, HTTP methods, JSON keys, status codes).
3. Logic bugs & unhandled edge cases.

Supports ``review_depth`` in ``quick | standard | deep`` and enforces strict separation of duties:
the reviewer only diagnoses and verifies findings; any verified CRITICAL/HIGH blockers are routed
to ``BackendAgent.repair`` (backend files) and/or ``FrontendAgent.repair`` (``frontend/`` files)
for a single targeted repair pass followed by test verification.
"""

from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.prompts import bullets, prior, request_header
from factory.config import get_settings
from factory.llm.base import LLMClient, LLMMessage, LLMUsage
from factory.schemas.common import AgentRole, ArtifactType
from factory.tools.test_runner import run_workspace_tests
from factory.tools.workspace import WorkspaceTool

if TYPE_CHECKING:
    from factory.agents.backend import BackendAgent
    from factory.agents.frontend import FrontendAgent

logger = logging.getLogger(__name__)

ReviewDepth = Literal["quick", "standard", "deep"]

_DEPTH_PROFILES: dict[str, dict[str, int | str]] = {
    "quick": {
        "max_files": 12,
        "max_chars": 4_000,
        "lens_instruction": (
            "REVIEW DEPTH: QUICK.\n"
            "Focus strictly on CRITICAL/HIGH security flaws (injection, auth bypass, XSS, secrets) "
            "and glaring Frontend<->Backend broken endpoint/method mismatches. Skip minor style issues."
        ),
    },
    "standard": {
        "max_files": 25,
        "max_chars": 6_000,
        "lens_instruction": (
            "REVIEW DEPTH: STANDARD.\n"
            "Perform a full 3-lens review:\n"
            "1. Security & OWASP (injection, XSS, CSRF, auth/session/RBAC, secrets, unsafe CORS).\n"
            "2. Frontend<->Backend Contract Alignment (verify fetch URLs, HTTP methods, request/response "
            "JSON field names, and error handling match the backend routes exactly).\n"
            "3. Logic & Edge Cases (race conditions, null/empty states, broken state updates, missing validation)."
        ),
    },
    "deep": {
        "max_files": 45,
        "max_chars": 10_000,
        "lens_instruction": (
            "REVIEW DEPTH: DEEP (ADVERSARIAL VERIFICATION).\n"
            "Perform an exhaustive 3-lens review (Security/OWASP, Frontend<->Backend Contracts, Logic/Edge Cases).\n"
            "ADVERSARIAL VERIFICATION STEP: Before finalizing each finding, attempt to DISPROVE it against "
            "the actual source code (check middleware, ORM parameterization, framework escaping, and callers). "
            "Set `verified=true` ONLY for findings proven by concrete code in the workspace; set `verified=false` "
            "or drop speculative false positives."
        ),
    },
}

_PRIORITY_PATH_RE = re.compile(
    r"auth|security|session|login|password|token|route|router|api|main|app\.js|client",
    re.I,
)
_SKIP_PREFIXES = ("docs/", ".pytest_cache/", "__pycache__/", "node_modules/", ".git/", ".venv/")
_SKIP_SUFFIXES = (
    ".db",
    ".sqlite3",
    ".pyc",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".svg",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
)
_SECRET_BASENAME_RE = re.compile(
    r"^(?:\.env(?:\.(?!example$|sample$|template$).+)?|id_rsa.*|id_ed25519.*|secrets?\.(?:ya?ml|json|toml))$",
    re.IGNORECASE,
)


def _should_skip_workspace_file(rel: str) -> bool:
    norm = rel.replace("\\", "/")
    low = norm.lower()
    if low.startswith(_SKIP_PREFIXES) or low.endswith(_SKIP_SUFFIXES):
        return True
    basename = norm.rsplit("/", 1)[-1]
    return bool(_SECRET_BASENAME_RE.match(basename))


class SecurityFinding(BaseModel):
    title: str
    severity: Literal["critical", "high", "medium", "low", "info"]
    file_path: str
    description: str
    remediation: str
    category: Literal["security", "contract", "logic", "edge_case"] = "security"
    confidence: Literal["high", "medium", "low"] = "high"
    verified: bool = True


class SecurityReviewOutput(BaseModel):
    summary: str
    overall_risk: Literal["low", "medium", "high"]
    findings: list[SecurityFinding]
    passed_checks: list[str]
    review_depth: ReviewDepth = "standard"


def _format_findings_for_repair(findings: list[SecurityFinding]) -> str:
    """Format verified critical/high findings into a concise repair brief."""
    lines: list[str] = []
    for idx, f in enumerate(findings, start=1):
        lines.append(
            f"{idx}. [{f.severity.upper()} | {f.category}] {f.title}\n"
            f"   File: {f.file_path}\n"
            f"   Issue: {f.description}\n"
            f"   Required Fix: {f.remediation}"
        )
    return "\n\n".join(lines)


class SecurityReviewerAgent(BaseAgent[SecurityReviewOutput]):
    role = AgentRole.SECURITY
    output_schema = SecurityReviewOutput
    system_prompt = (
        "You are a Principal Adversarial Code & Application Security Reviewer.\n"
        "Rules:\n"
        "- Audit the actual source files across 3 lenses: (1) Application Security & OWASP, "
        "(2) Frontend<->Backend API Contract Alignment (URLs, HTTP methods, JSON field names, status codes), "
        "and (3) Logic Bugs & Unhandled Edge Cases.\n"
        "- If authentication exists, verify OWASP compliance: password hashing, session management "
        "(HttpOnly cookies, secure flags), CSRF defense, rate limiting, and RBAC.\n"
        "- Adversarially verify every finding against concrete file paths and code patterns in the workspace; "
        "never invent speculative bugs or false positives.\n"
        "- Set `verified=true` only when the flaw is directly evidenced in the provided code; otherwise set "
        "`verified=false` or omit it.\n"
        "- If the codebase is clean, return `overall_risk='low'` and list the checks that passed.\n"
        "- 'summary' is one or two sentences summarizing the overall code & security posture."
    )

    def __init__(
        self,
        llm: LLMClient,
        *,
        backend_agent: BackendAgent | None = None,
        frontend_agent: FrontendAgent | None = None,
        review_depth: ReviewDepth | None = None,
        autofix_enabled: bool | None = None,
        timeout_seconds: int = 60,
    ) -> None:
        super().__init__(llm)
        self._backend = backend_agent
        self._frontend = frontend_agent
        self._review_depth_override = review_depth
        self._autofix_override = autofix_enabled
        self._timeout_seconds = timeout_seconds

    def _effective_depth(self) -> ReviewDepth:
        depth = self._review_depth_override or get_settings().review_depth
        return depth if depth in _DEPTH_PROFILES else "standard"

    def _autofix_is_enabled(self) -> bool:
        if self._autofix_override is not None:
            return self._autofix_override
        return get_settings().review_autofix_enabled

    def get_system_prompt(self, ctx: AgentContext) -> str:
        depth = self._effective_depth()
        lens = str(_DEPTH_PROFILES[depth]["lens_instruction"])
        return f"{self.system_prompt}\n\n{lens}"

    def build_user_prompt(self, ctx: AgentContext) -> str:
        depth = self._effective_depth()
        max_files = int(_DEPTH_PROFILES[depth]["max_files"])
        max_chars = int(_DEPTH_PROFILES[depth]["max_chars"])

        code_blocks: list[str] = []
        if ctx.workspace_root:
            ws = WorkspaceTool(Path(ctx.workspace_root))
            candidates = [
                rel
                for rel in ws.list_files()
                if not _should_skip_workspace_file(rel)
            ]
            source_files = sorted(
                candidates,
                key=lambda r: (0 if _PRIORITY_PATH_RE.search(r) else 1, r),
            )[:max_files]
            for rel in source_files:
                try:
                    content = ws.read_text(rel)
                except (OSError, UnicodeDecodeError):
                    continue
                snippet = content[:max_chars]
                if len(content) > max_chars:
                    snippet += "\n... (truncated)"
                code_blocks.append(f"### `{rel}`\n```\n{snippet}\n```")

        files_section = (
            "\n\n".join(code_blocks)
            if code_blocks
            else "(No source files found in workspace; review available documents.)"
        )
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "auth_spec", "Authentication Specification")
            + "\n"
            + prior(ctx, "backend_notes", "Backend Implementation Notes")
            + "\n"
            + prior(ctx, "frontend_notes", "Frontend Implementation Notes")
            + "\n"
            + prior(ctx, "repo_map", "Scanned Repository Map")
            + f"\n## Workspace Source Files ({depth.upper()} depth)\n{files_section}\n"
            + "\nProduce the adversarial code & security review."
        )

    def _render_markdown(
        self,
        parsed: SecurityReviewOutput,
        *,
        depth: ReviewDepth,
        repaired_files: list[str],
        fixed_finding_indices: set[int] | None = None,
        post_fix_test_summary: str | None = None,
    ) -> str:
        fixed_set = fixed_finding_indices or set()
        finding_blocks: list[str] = []
        for idx, f in enumerate(parsed.findings, start=1):
            if idx in fixed_set:
                ver_tag = "FIXED (AUTO-REPAIRED)"
            else:
                ver_tag = "VERIFIED" if f.verified else "UNVERIFIED"
            finding_blocks.append(
                f"### {idx}. [{f.severity.upper()} | {f.category.upper()} | {ver_tag}] {f.title}\n"
                f"**File:** `{f.file_path}` (confidence: `{f.confidence}`)\n\n"
                f"{f.description}\n\n"
                f"**Remediation:** {f.remediation}\n"
            )
        findings_md = (
            "\n".join(finding_blocks)
            if finding_blocks
            else "- No security, contract, or logic issues identified.\n"
        )

        autofix_section = ""
        if repaired_files:
            autofix_section = (
                "\n## Adversarial Auto-Fix Pass\n"
                "Strict separation of duties: verified CRITICAL/HIGH blockers were routed to "
                "the owning specialist agent(s) for a targeted repair pass.\n\n"
                f"**Repaired Files:**\n{bullets([f'`{p}`' for p in repaired_files])}\n"
            )
            if post_fix_test_summary:
                autofix_section += f"\n**Post-Fix Test Verification:** {post_fix_test_summary}\n"

        return (
            "# Adversarial Code & Security Review\n\n"
            f"- **Review Depth:** {depth.upper()}\n"
            f"- **Overall Risk:** {parsed.overall_risk.upper()}\n"
            f"- **Summary:** {parsed.summary}\n\n"
            f"## Findings\n{findings_md}"
            f"{autofix_section}\n"
            f"## Passed Checks\n{bullets(parsed.passed_checks)}\n"
        )

    def to_result(self, parsed: SecurityReviewOutput, usage: LLMUsage) -> AgentResult:
        depth = self._effective_depth()
        markdown = self._render_markdown(parsed, depth=depth, repaired_files=[])
        critical_count = sum(1 for f in parsed.findings if f.verified and f.severity == "critical")
        high_count = sum(1 for f in parsed.findings if f.verified and f.severity == "high")
        return AgentResult(
            summary=f"[{parsed.overall_risk.upper()} risk | {depth}] {parsed.summary}",
            artifacts=[
                ArtifactSpec(
                    name="security_review",
                    path="docs/security_review.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=markdown,
                )
            ],
            raw_output={
                **parsed.model_dump(),
                "review_depth": depth,
                "critical_count": critical_count,
                "high_count": high_count,
                "verified_blocker_count": critical_count + high_count,
                "autofix_triggered": False,
                "repaired_files": [],
                "post_fix_tests_passed": None,
            },
            usage=usage,
        )

    async def run(self, ctx: AgentContext) -> AgentResult:
        """Run adversarial multi-lens review and optionally trigger a single targeted repair pass."""
        depth = self._effective_depth()
        messages = [
            LLMMessage(role="system", content=self.get_system_prompt(ctx)),
            LLMMessage(role="user", content=self.build_user_prompt(ctx)),
        ]
        response = None
        last_error: Exception | None = None
        for _ in range(self.max_attempts):
            try:
                response = await self._llm.generate(
                    messages,
                    response_schema=self.output_schema,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
            except Exception as exc:
                last_error = exc
                continue
            if response.parsed is not None:
                break
            last_error = ValueError("SecurityReviewerAgent did not receive a parsed SecurityReviewOutput")
        if response is None or response.parsed is None:
            raise last_error or ValueError(
                "SecurityReviewerAgent did not receive a parsed SecurityReviewOutput"
            )

        parsed = response.parsed
        total_usage = response.usage

        verified_blockers = [
            f for f in parsed.findings if f.verified and f.severity in ("critical", "high")
        ]
        critical_count = sum(1 for f in verified_blockers if f.severity == "critical")
        high_count = sum(1 for f in verified_blockers if f.severity == "high")

        patched_specs: dict[str, ArtifactSpec] = {}
        pre_fix_snapshots: dict[str, str | None] = {}
        post_fix_tests_passed: bool | None = None
        post_fix_test_summary: str | None = None
        autofix_triggered = False

        if (
            verified_blockers
            and self._autofix_is_enabled()
            and ctx.workspace_root
            and (self._backend is not None or self._frontend is not None)
        ):
            root = Path(ctx.workspace_root)
            workspace = WorkspaceTool(root)
            existing_files: dict[str, str] = {}
            for rel in workspace.list_files():
                if _should_skip_workspace_file(rel):
                    continue
                try:
                    existing_files[rel] = workspace.read_text(rel)
                except (OSError, UnicodeDecodeError):
                    continue

            frontend_blockers = [
                f
                for f in verified_blockers
                if f.file_path.replace("\\", "/").startswith("frontend/")
            ]
            backend_blockers = [
                f
                for f in verified_blockers
                if not f.file_path.replace("\\", "/").startswith("frontend/")
            ]

            # Strict separation of duties: BackendAgent fixes backend files only
            if backend_blockers and self._backend is not None:
                autofix_triggered = True
                backend_files = {
                    k: v for k, v in existing_files.items() if not k.startswith("frontend/")
                }
                try:
                    repair_res = await self._backend.repair(
                        ctx,
                        existing_files=backend_files,
                        test_output=(
                            "Adversarial Code & Security Review verified CRITICAL/HIGH blockers:\n\n"
                            + _format_findings_for_repair(backend_blockers)
                        ),
                        attempt=1,
                    )
                    total_usage = total_usage + repair_res.usage
                    for spec in repair_res.artifacts:
                        if spec.path == "docs/backend.md":
                            continue
                        if spec.path not in pre_fix_snapshots:
                            pre_fix_snapshots[spec.path] = existing_files.get(spec.path)
                        workspace.write_text(spec.path, spec.content)
                        patched_specs[spec.path] = spec
                except Exception as exc:
                    logger.warning("Adversarial backend auto-fix failed: %s", exc)

            # Strict separation of duties: FrontendAgent fixes frontend/ files only
            if frontend_blockers and self._frontend is not None:
                autofix_triggered = True
                try:
                    repair_res = await self._frontend.repair(
                        ctx,
                        existing_files=existing_files,
                        findings_report=_format_findings_for_repair(frontend_blockers),
                    )
                    total_usage = total_usage + repair_res.usage
                    for spec in repair_res.artifacts:
                        if spec.path == "docs/frontend.md":
                            continue
                        if spec.path not in pre_fix_snapshots:
                            pre_fix_snapshots[spec.path] = existing_files.get(spec.path)
                        workspace.write_text(spec.path, spec.content)
                        patched_specs[spec.path] = spec
                except Exception as exc:
                    logger.warning("Adversarial frontend auto-fix failed: %s", exc)

            if patched_specs:
                test_res = await asyncio.to_thread(
                    run_workspace_tests, root, timeout_seconds=self._timeout_seconds
                )
                if test_res.verdict == "not_run" or test_res.skipped:
                    post_fix_tests_passed = None
                    post_fix_test_summary = "No runnable tests found after auto-fix."
                else:
                    post_fix_tests_passed = test_res.passed
                    if test_res.passed:
                        post_fix_test_summary = f"PASS ({test_res.summary})"
                    else:
                        # Roll back broken auto-fix patches so disk stays clean
                        for path, orig in pre_fix_snapshots.items():
                            try:
                                if orig is None:
                                    target = root / path
                                    if target.exists():
                                        target.unlink()
                                else:
                                    workspace.write_text(path, orig)
                            except OSError:
                                logger.warning("Failed to roll back %s after failed auto-fix", path)
                        patched_specs.clear()
                        post_fix_test_summary = (
                            f"FAIL — auto-fix rolled back ({test_res.summary})"
                        )
                logger.info(
                    "Adversarial review auto-fix patched %d file(s): %s (tests: %s)",
                    len(patched_specs),
                    ", ".join(sorted(patched_specs.keys())),
                    post_fix_test_summary,
                )

        repaired_list = sorted(patched_specs.keys())
        repaired_norm = {p.replace("\\", "/").lstrip("./").lower() for p in repaired_list}
        fixed_finding_indices: set[int] = set()
        if repaired_norm and post_fix_tests_passed is not False:
            for idx, f in enumerate(parsed.findings, start=1):
                if f.verified and f.severity in ("critical", "high"):
                    fp_norm = f.file_path.replace("\\", "/").lstrip("./").lower()
                    if fp_norm in repaired_norm or any(
                        r.endswith("/" + fp_norm) or fp_norm.endswith("/" + r)
                        for r in repaired_norm
                    ):
                        fixed_finding_indices.add(idx)

        remaining_verified_blockers = [
            f
            for idx, f in enumerate(parsed.findings, start=1)
            if f.verified and f.severity in ("critical", "high") and idx not in fixed_finding_indices
        ]
        markdown = self._render_markdown(
            parsed,
            depth=depth,
            repaired_files=repaired_list,
            fixed_finding_indices=fixed_finding_indices,
            post_fix_test_summary=post_fix_test_summary,
        )

        artifacts = list(patched_specs.values()) + [
            ArtifactSpec(
                name="security_review",
                path="docs/security_review.md",
                artifact_type=ArtifactType.MARKDOWN,
                content=markdown,
            )
        ]

        fix_note = f" | auto-fixed {len(repaired_list)} file(s)" if repaired_list else ""
        return AgentResult(
            summary=f"[{parsed.overall_risk.upper()} risk | {depth}{fix_note}] {parsed.summary}",
            artifacts=artifacts,
            raw_output={
                **parsed.model_dump(),
                "review_depth": depth,
                "critical_count": critical_count,
                "high_count": high_count,
                "verified_blocker_count": len(remaining_verified_blockers),
                "autofix_triggered": autofix_triggered,
                "repaired_files": repaired_list,
                "post_fix_tests_passed": post_fix_tests_passed,
            },
            usage=total_usage,
        )
