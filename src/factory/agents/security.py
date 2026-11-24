"""Security Reviewer agent: audits generated or ingested code and writes docs/security_review.md."""

import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType
from factory.tools.workspace import WorkspaceTool

_MAX_FILES_IN_PROMPT = 25
_MAX_CHARS_PER_FILE = 6_000
_AUTH_PATH_RE = re.compile(r"auth|security|session|login|password|token", re.I)
_SKIP_PREFIXES = ("docs/", ".pytest_cache/", "__pycache__/")
_SKIP_SUFFIXES = (".db", ".sqlite3", ".pyc", ".png", ".jpg", ".zip")


class SecurityFinding(BaseModel):
    title: str
    severity: Literal["critical", "high", "medium", "low", "info"]
    file_path: str
    description: str
    remediation: str


class SecurityReviewOutput(BaseModel):
    summary: str
    overall_risk: Literal["low", "medium", "high"]
    findings: list[SecurityFinding]
    passed_checks: list[str]


class SecurityReviewerAgent(BaseAgent[SecurityReviewOutput]):
    role = AgentRole.SECURITY
    output_schema = SecurityReviewOutput
    system_prompt = (
        "You are a Principal Application Security Engineer conducting a focused security review "
        "of a web application codebase.\n"
        "Rules:\n"
        "- Inspect the actual source files provided for common vulnerabilities: injection (SQL, "
        "command, path traversal), hardcoded secrets, missing input validation, unsafe CORS, "
        "information leakage in error handlers, and insecure defaults.\n"
        "- If authentication exists, verify OWASP compliance: password hashing, session "
        "management (HttpOnly cookies, secure flags), CSRF defense, rate limiting, and RBAC.\n"
        "- Ground every finding in an actual file path and code pattern from the workspace.\n"
        "- Do not invent vulnerabilities that do not exist; if the codebase is clean, return "
        "low risk and list the security checks that passed.\n"
        "- 'summary' is one or two sentences summarizing the security posture."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        code_blocks: list[str] = []
        if ctx.workspace_root:
            ws = WorkspaceTool(Path(ctx.workspace_root))
            candidates = [
                rel
                for rel in ws.list_files()
                if not rel.startswith(_SKIP_PREFIXES) and not rel.endswith(_SKIP_SUFFIXES)
            ]
            source_files = sorted(
                candidates,
                key=lambda r: (0 if _AUTH_PATH_RE.search(r) else 1, r),
            )[:_MAX_FILES_IN_PROMPT]
            for rel in source_files:
                try:
                    content = ws.read_text(rel)
                except OSError:
                    continue
                snippet = content[:_MAX_CHARS_PER_FILE]
                if len(content) > _MAX_CHARS_PER_FILE:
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
            + prior(ctx, "repo_map", "Scanned Repository Map")
            + f"\n## Workspace Source Files\n{files_section}\n"
            + "\nProduce the security review."
        )

    def to_result(self, parsed: SecurityReviewOutput, usage: LLMUsage) -> AgentResult:
        finding_blocks: list[str] = []
        for idx, f in enumerate(parsed.findings, start=1):
            finding_blocks.append(
                f"### {idx}. [{f.severity.upper()}] {f.title}\n"
                f"**File:** `{f.file_path}`\n\n"
                f"{f.description}\n\n"
                f"**Remediation:** {f.remediation}\n"
            )
        findings_md = (
            "\n".join(finding_blocks) if finding_blocks else "- No security issues identified.\n"
        )
        markdown = (
            "# Security Review\n\n"
            f"- **Overall Risk:** {parsed.overall_risk.upper()}\n"
            f"- **Summary:** {parsed.summary}\n\n"
            f"## Findings\n{findings_md}\n"
            f"## Passed Checks\n{bullets(parsed.passed_checks)}\n"
        )
        return AgentResult(
            summary=f"[{parsed.overall_risk.upper()} risk] {parsed.summary}",
            artifacts=[
                ArtifactSpec(
                    name="security_review",
                    path="docs/security_review.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=markdown,
                )
            ],
            raw_output=parsed.model_dump(),
            usage=usage,
        )
