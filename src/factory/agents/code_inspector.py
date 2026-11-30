"""Code Inspector agent & deterministic static checker for single files and partial snippets."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from factory.agents.base import AgentContext, AgentResult, BaseAgent
from factory.agents.specialists import (
    SpecialistProfile,
    format_specialist_prompt,
    get_specialist_for_language,
)
from factory.llm.base import LLMUsage
from factory.runner_service import _ESM_RE, _check_css_braces
from factory.schemas.common import AgentRole

InspectionCategory = Literal[
    "syntax_bug",
    "security",
    "alignment_formatting",
    "performance",
    "maintainability",
]
InspectionSeverity = Literal["critical", "high", "medium", "low", "info"]
InspectionScope = Literal["full_file", "partial_snippet"]

_EXT_TO_LANG: dict[str, str] = {
    ".py": "python",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".php": "php",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".dart": "dart",
    ".swift": "swift",
    ".sql": "sql",
    ".json": "json",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".xml": "xml",
    ".sh": "shell",
    ".ps1": "powershell",
    ".vue": "vue",
    ".svelte": "svelte",
    ".md": "markdown",
}

_SECRET_RE = re.compile(
    r"""(?i)\b(api[_-]?key|secret[_-]?key|password|passwd|private[_-]?key|access[_-]?token)\s*"""
    r"""[:=]\s*['"][A-Za-z0-9_\-/\+=]{12,}['"]"""
)
_CONFLICT_RE = re.compile(r"^(<{7}|={7}|>{7})", re.MULTILINE)
_SQL_DANGER_RE = re.compile(
    r"(?i)\b(?:DELETE\s+FROM|UPDATE\s+[A-Za-z_]\w*\s+SET)\b(?![^;]*\bWHERE\b)"
)


def _safe_subprocess_env() -> dict[str, str]:
    """Return a minimal environment without API keys or database secrets."""
    allowed = ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "LANG")
    return {k: v for k, v in os.environ.items() if k.upper() in allowed}


def _run_temp_syntax_check(
    cmd_prefix: list[str],
    tool_name: str,
    code: str,
    suffix: str,
    diags: list[StaticDiagnostic],
) -> None:
    """Write code to a closed temp file (Windows-safe) and run a syntax checker with stripped env."""
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=suffix, encoding="utf-8", delete=False
        ) as tmp:
            tmp.write(code)
            tmp_path = tmp.name
        proc = subprocess.run(  # noqa: S603 - fixed local linter binary
            [*cmd_prefix, tmp_path],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
            env=_safe_subprocess_env(),
        )
        if proc.returncode != 0:
            diags.append(
                StaticDiagnostic(
                    tool=tool_name,
                    severity="error",
                    line=None,
                    message=(proc.stderr or proc.stdout).strip()[:600],
                )
            )
    except subprocess.TimeoutExpired:
        diags.append(
            StaticDiagnostic(
                tool=tool_name,
                severity="warning",
                line=None,
                message=f"{tool_name} timed out after 10s.",
            )
        )
    finally:
        if tmp_path:
            try:
                Path(tmp_path).unlink(missing_ok=True)
            except OSError:
                pass


class StaticDiagnostic(BaseModel):
    """Deterministic issue detected locally before any LLM call."""

    tool: str
    severity: Literal["error", "warning", "info"]
    line: int | None = None
    message: str


class InspectionFinding(BaseModel):
    """Structured finding returned by CodeInspectorAgent."""

    category: InspectionCategory
    severity: InspectionSeverity
    line: int | None = None
    title: str
    explanation: str
    suggestion: str


class CodeInspectionOutput(BaseModel):
    """Structured output from inspecting a single file or partial code snippet."""

    detected_language: str
    health_score: int = Field(ge=0, le=100)
    summary: str
    findings: list[InspectionFinding] = Field(default_factory=list)
    upgrade_suggestions: list[str] = Field(default_factory=list)
    improved_code: str = ""
    rewrite_notes: str = ""


def detect_code_language(
    filename: str | None,
    code: str,
    requested_language: str | None = None,
) -> str:
    """Resolve the programming language from explicit choice, filename, or code heuristics."""
    req = (requested_language or "").strip().lower()
    if req and req != "auto":
        return req
    if filename:
        p = Path(filename.strip())
        if p.name.lower() == "dockerfile":
            return "dockerfile"
        mapped = _EXT_TO_LANG.get(p.suffix.lower())
        if mapped:
            return mapped

    sample = code[:2000]
    low = sample.lower()
    if "<?php" in low:
        return "php"
    if "<!doctype html" in low or "<html" in low:
        return "html"
    # Detect JSX/TSX before raw <div>/<section> so React components are not misclassified as HTML
    if re.search(r"<[A-Z]\w*[\s/>]|className=", sample) and re.search(
        r"\b(import\s+.+\s+from|export\s+(?:default\s+)?function|const\s+\w+\s*=|return\s*\()",
        sample,
    ):
        if re.search(r"\binterface\s+\w+|\btype\s+\w+\s*=|:\s*(string|number|boolean|React\.)", sample):
            return "tsx"
        return "jsx"
    if re.search(r"<(div|section|main|head)\b", low):
        return "html"
    if re.search(
        r"^\s*(SELECT|INSERT|UPDATE|DELETE|CREATE\s+TABLE|ALTER\s+TABLE)\b", sample, re.I | re.M
    ):
        return "sql"
    if re.search(r"^\s*(def |async def |from .+ import |import [a-z_])", sample, re.M):
        return "python"
    if re.search(r"\binterface\s+\w+|\btype\s+\w+\s*=|:\s*(string|number|boolean)\b", sample):
        return "typescript"
    if re.search(r"\b(function\s+\w+|const\s+\w+\s*=|=>|console\.log)\b", sample):
        return "javascript"
    if re.search(r"\b(public\s+class|System\.out\.println)\b", sample):
        return "java"
    if re.search(r"\b(@Composable|data\s+class|fun\s+\w+\()", sample):
        return "kotlin"
    if re.search(r"\b(StatelessWidget|StatefulWidget|Widget\s+build)\b", sample):
        return "dart"
    if re.search(r"\b(import\s+SwiftUI|struct\s+\w+\s*:\s*View)\b", sample):
        return "swift"
    stripped = sample.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            json.loads(code)
            return "json"
        except json.JSONDecodeError:
            pass
    if re.search(r"^[.#@a-zA-Z][^{]*\{[^}]*:\s*[^;]+;", sample, re.M):
        return "css"
    return "text"


class _SnippetHtmlChecker(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open_raw: list[tuple[str, int]] = []
        self.imgs_without_alt: list[int] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        low = tag.lower()
        line = self.getpos()[0]
        if low in {"script", "style"}:
            self.open_raw.append((low, line))
        elif low == "img":
            attr_keys = {k.lower() for k, _ in attrs}
            if "alt" not in attr_keys:
                self.imgs_without_alt.append(line)

    def handle_endtag(self, tag: str) -> None:
        low = tag.lower()
        if low in {"script", "style"} and self.open_raw and self.open_raw[-1][0] == low:
            self.open_raw.pop()


def _check_indentation_alignment(code: str) -> list[StaticDiagnostic]:
    """Detect mixed tabs and spaces in leading indentation."""
    tab_lines: list[int] = []
    space_lines: list[int] = []
    for idx, line in enumerate(code.splitlines(), start=1):
        if not line.strip():
            continue
        lead = line[: len(line) - len(line.lstrip(" \t"))]
        if "\t" in lead and " " in lead:
            return [
                StaticDiagnostic(
                    tool="alignment",
                    severity="warning",
                    line=idx,
                    message="Mixed tabs and spaces on the same indented line.",
                )
            ]
        if lead.startswith("\t"):
            tab_lines.append(idx)
        elif lead.startswith(" "):
            space_lines.append(idx)
    if tab_lines and space_lines:
        return [
            StaticDiagnostic(
                tool="alignment",
                severity="warning",
                line=tab_lines[0],
                message=(
                    "Inconsistent indentation: file mixes tab-indented and space-indented lines."
                ),
            )
        ]
    return []


def run_static_checks(
    code: str,
    *,
    language: str,
    filename: str | None = None,
    scope: InspectionScope = "full_file",
) -> list[StaticDiagnostic]:
    """Run fast, zero-token deterministic syntax, alignment, and security checks."""
    diags: list[StaticDiagnostic] = []
    lang = language.lower()

    # 1. Universal checks (merge conflicts, hardcoded secrets, indentation alignment)
    for m in _CONFLICT_RE.finditer(code):
        line = code.count("\n", 0, m.start()) + 1
        diags.append(
            StaticDiagnostic(
                tool="static-scan",
                severity="error",
                line=line,
                message="Unresolved Git merge conflict marker detected.",
            )
        )
    for m in _SECRET_RE.finditer(code):
        line = code.count("\n", 0, m.start()) + 1
        diags.append(
            StaticDiagnostic(
                tool="security-scan",
                severity="error",
                line=line,
                message=f"Potential hardcoded secret/credential assignment ('{m.group(1)}').",
            )
        )
    diags.extend(_check_indentation_alignment(code))

    # 2. Language-specific deterministic syntax checks
    if lang == "python":
        try:
            ast.parse(code)
        except SyntaxError as exc:
            diags.append(
                StaticDiagnostic(
                    tool="python-ast",
                    severity="error",
                    line=exc.lineno,
                    message=f"SyntaxError: {exc.msg}",
                )
            )
    elif lang == "json":
        try:
            json.loads(code)
        except json.JSONDecodeError as exc:
            diags.append(
                StaticDiagnostic(
                    tool="json",
                    severity="error",
                    line=exc.lineno,
                    message=f"Invalid JSON (col {exc.colno}): {exc.msg}",
                )
            )
    elif lang == "yaml":
        try:
            import yaml

            list(yaml.safe_load_all(code))
        except ImportError:
            pass
        except Exception as exc:
            diags.append(
                StaticDiagnostic(
                    tool="yaml",
                    severity="error",
                    line=None,
                    message=f"Invalid YAML: {exc}",
                )
            )
    elif lang in {"css", "scss"}:
        css_err = _check_css_braces(code)
        if css_err:
            diags.append(
                StaticDiagnostic(
                    tool="css",
                    severity="error",
                    line=None,
                    message=f"CSS syntax error: {css_err}",
                )
            )
    elif lang == "html":
        parser = _SnippetHtmlChecker()
        try:
            parser.feed(code)
            parser.close()
        except Exception as exc:
            diags.append(
                StaticDiagnostic(
                    tool="html",
                    severity="error",
                    line=None,
                    message=f"HTML parse error: {exc}",
                )
            )
        for tag, line in parser.open_raw:
            diags.append(
                StaticDiagnostic(
                    tool="html",
                    severity="error",
                    line=line,
                    message=f"Unclosed <{tag}> tag.",
                )
            )
        for line in parser.imgs_without_alt[:5]:
            diags.append(
                StaticDiagnostic(
                    tool="html-a11y",
                    severity="warning",
                    line=line,
                    message="<img> element is missing an 'alt' attribute for accessibility.",
                )
            )
    elif lang == "sql":
        if _SQL_DANGER_RE.search(code):
            diags.append(
                StaticDiagnostic(
                    tool="sql-scan",
                    severity="warning",
                    line=None,
                    message="DELETE or UPDATE statement without a WHERE clause detected.",
                )
            )
    elif lang == "javascript" and scope == "full_file" and shutil.which("node"):
        suffix = ".mjs" if _ESM_RE.search(code) else ".js"
        _run_temp_syntax_check(["node", "--check"], "node --check", code, suffix, diags)
    elif lang == "php" and scope == "full_file" and shutil.which("php"):
        _run_temp_syntax_check(["php", "-l"], "php -l", code, ".php", diags)

    _ = filename
    return diags


_SYSTEM_PROMPT = (
    "You are a Principal Software Engineer, Security Auditor, and Code Quality Specialist.\n"
    "Inspect the provided single source file or partial code snippet thoroughly.\n"
    "Rules:\n"
    "- Check for: syntax/runtime bugs, logic defects, edge cases, security vulnerabilities "
    "(OWASP Top 10, SQLi, XSS, CSRF, hardcoded secrets, unsafe deserialization, auth flaws), "
    "indentation/alignment/formatting issues, performance bottlenecks, accessibility (for HTML/CSS/"
    "JSX), and modernization/upgrade opportunities.\n"
    "- Ground EVERY finding in actual lines/patterns from the provided code. Never invent bugs.\n"
    "- If scope is 'partial_snippet', respect that imports/declarations outside the snippet may "
    "exist elsewhere; do NOT flag missing external imports as errors, and rewrite ONLY the "
    "provided snippet cleanly.\n"
    "- If static diagnostics were detected, include and fix every genuine one in `improved_code`.\n"
    "- Provide concrete, actionable `upgrade_suggestions` (e.g. typing, modern idioms, security "
    "hardening, error handling, readability).\n"
    "- When rewrite is requested, return the complete fixed & upgraded version in `improved_code` "
    "(no placeholders, no '...' omissions) and briefly explain changes in `rewrite_notes`.\n"
    "- Score `health_score` 0-100 honestly based on severity of issues found."
)


class CodeInspectorAgent(BaseAgent[CodeInspectionOutput]):
    """Inspects a single file or partial code snippet and proposes fixes/upgrades."""

    role = AgentRole.CODE_INSPECTOR
    output_schema = CodeInspectionOutput
    system_prompt = _SYSTEM_PROMPT

    def get_system_prompt(self, ctx: AgentContext) -> str:
        specialist_block = ctx.prior_artifacts.get("_specialist_prompt", "")
        if specialist_block:
            return f"{self.system_prompt}\n\n{specialist_block}"
        return self.system_prompt

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return ctx.prompt

    def to_result(self, parsed: CodeInspectionOutput, usage: LLMUsage) -> AgentResult:
        return AgentResult(
            summary=parsed.summary,
            artifacts=[],
            raw_output=parsed.model_dump(),
            usage=usage,
        )

    def resolve_specialist(
        self,
        *,
        language: str,
        code: str,
        filename: str | None = None,
    ) -> SpecialistProfile:
        """Select the domain specialist matching the inspected language/file."""
        return get_specialist_for_language(language, code_hint=code, filename=filename)

    async def inspect(
        self,
        *,
        code: str,
        language: str,
        filename: str | None,
        scope: InspectionScope,
        focus: list[str],
        static_diagnostics: list[StaticDiagnostic],
        instruction: str | None = None,
        include_rewrite: bool = True,
    ) -> tuple[CodeInspectionOutput, LLMUsage]:
        specialist = self.resolve_specialist(language=language, code=code, filename=filename)
        specialist_prompt = format_specialist_prompt([specialist], mode="inspect")
        numbered = "\n".join(
            f"{i:4d} | {line}" for i, line in enumerate(code.splitlines(), start=1)
        )
        diag_lines = (
            "\n".join(
                f"- [{d.severity.upper()}] ({d.tool}"
                + (f", line {d.line}" if d.line else "")
                + f"): {d.message}"
                for d in static_diagnostics
            )
            or "- None detected."
        )
        focus_str = ", ".join(focus) if focus else "all categories"
        extra = f"\n## Specific User Request\n{instruction.strip()}\n" if instruction else ""
        rewrite_directive = (
            "Return the complete fixed and upgraded code in `improved_code`."
            if include_rewrite
            else "Leave `improved_code` empty (analysis only requested)."
        )
        user_prompt = (
            f"## Inspection Target\n"
            f"- **Active Specialist:** {specialist.name} (`{specialist.id}`)\n"
            f"- **Filename:** `{filename or '(pasted snippet)'}`\n"
            f"- **Language:** `{language}`\n"
            f"- **Scope:** `{scope}`\n"
            f"- **Focus Areas:** {focus_str}\n"
            f"{extra}\n"
            f"## Deterministic Static Check Diagnostics\n{diag_lines}\n\n"
            f"## Source Code (with line numbers)\n```{language}\n{numbered}\n```\n\n"
            f"{rewrite_directive}"
        )
        ctx = AgentContext(
            run_id="inspect",
            task_id="inspect",
            project_name=filename or "snippet",
            prompt=user_prompt,
            task_title="Inspect code",
            prior_artifacts={"_specialist_prompt": specialist_prompt},
        )
        res = await self.run(ctx)
        parsed = CodeInspectionOutput.model_validate(res.raw_output)
        return parsed, res.usage
