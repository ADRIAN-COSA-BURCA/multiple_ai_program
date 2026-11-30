"""Backend Engineer agent: build, refactor and self-heal backend source files.

Three entry points share one output contract (``BackendOutput`` -> artifacts):

* ``run`` (via ``build_user_prompt``): generate backend/config/test/README files.
* ``refactor_existing``: apply an approved fix plan to a disposable working copy.
* ``repair``: fix failing tests during QA verification.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from pydantic import BaseModel, Field

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.blueprint import select_blueprint
from factory.agents.prompts import bullets, prior, request_header
from factory.agents.specialists import (
    format_specialist_prompt,
    select_specialists_for_context,
)
from factory.llm.base import LLMError, LLMMessage, LLMUsage
from factory.schemas.common import AgentRole, ArtifactType

MAX_FILES = 25
RESERVED_PREFIX = "docs/"  # planning documents written by the other agents

_BLUEPRINT_MAX_CHARS = 6000
_FILE_CHAR_LIMIT = 24_000
_PRIORITY_FILE_CHAR_LIMIT = 48_000
_TOTAL_FILES_CHAR_BUDGET = 140_000
_OUTPUT_CHAR_LIMIT = 8000
_ENV_EXAMPLE = ".env.example"
_WINDOWS_DRIVE = re.compile(r"^[A-Za-z]:")

_CODE_SUFFIXES = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".php", ".java", ".kt", ".kts", ".dart", ".swift",
    ".vue", ".svelte", ".sql", ".sh", ".ps1", ".css", ".scss", ".html", ".toml", ".yml",
    ".yaml", ".ini", ".cfg", ".txt", ".env", ".xml", ".gradle", ".properties",
}  # fmt: skip
_CODE_NAMES = {"dockerfile", "makefile", ".gitignore", ".dockerignore", ".env.example", "podfile"}

_STATIC_MARKERS = (
    "static website", "static site", "pure static", "no backend", "without a backend",
    "tier: static", "tier**: static",
)  # fmt: skip
_BACKEND_MARKERS = (
    "fastapi", "flask", "django", "express", "fastify", "nestjs", "laravel", "spring",
    "node.js", "php", "sqlalchemy", "prisma", "android", "kotlin", "flutter", "dart",
    "react native", "expo", "swift",
)  # fmt: skip


def artifact_type_for(path: str) -> ArtifactType:
    p = PurePosixPath(path)
    suffix = p.suffix.lower()
    if suffix == ".md":
        return ArtifactType.MARKDOWN
    if suffix == ".json":
        return ArtifactType.JSON
    if suffix in _CODE_SUFFIXES or p.name.lower() in _CODE_NAMES:
        return ArtifactType.CODE
    return ArtifactType.OTHER


def normalize_output_path(raw: str) -> str:
    """Return a clean project-relative POSIX path or raise ``ValueError``.

    Rejects empty, absolute, ``..``-traversing, ``.git/`` and secret ``.env`` paths.
    ``.env.example`` is the only allowed ``.env*`` file. ``docs/`` is checked by the caller.
    """
    path = raw.strip().replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    if path.startswith(("/", "~")) or _WINDOWS_DRIVE.match(path):
        raise ValueError(f"Backend agent may not write absolute paths: {raw!r}")
    parts = [p for p in path.split("/") if p not in ("", ".")]
    if not parts:
        raise ValueError(f"Backend agent returned an empty file path: {raw!r}")
    if ".." in parts:
        raise ValueError(f"Backend agent may not use '..' in paths: {raw!r}")
    if any(p.lower() == ".git" for p in parts):
        raise ValueError(f"Backend agent may not write into .git/: {raw!r}")
    name = parts[-1].lower()
    if name == ".env" or (name.startswith(".env.") and name != _ENV_EXAMPLE):
        raise ValueError(f"Backend agent may not write secret env files: {raw!r}")
    return "/".join(parts)


class GeneratedFile(BaseModel):
    path: str
    content: str


class SearchReplaceEdit(BaseModel):
    """Exact substring replacement inside an existing file."""

    old_text: str = Field(min_length=1)
    new_text: str


class FilePatch(BaseModel):
    """One or more surgical search-and-replace edits for an existing file."""

    path: str
    edits: list[SearchReplaceEdit] = Field(min_length=1)


class BackendOutput(BaseModel):
    summary: str
    files: list[GeneratedFile] = Field(default_factory=list)
    patches: list[FilePatch] = Field(default_factory=list)
    run_instructions: str = ""


def _replace_whitespace_tolerant(content: str, old_text: str, new_text: str) -> str | None:
    """Fallback matcher when exact old_text fails only due to indentation or CRLF differences."""
    norm_content = content.replace("\r\n", "\n")
    norm_old = old_text.replace("\r\n", "\n")
    norm_new = new_text.replace("\r\n", "\n")
    if norm_content.count(norm_old) == 1:
        return norm_content.replace(norm_old, norm_new, 1)

    old_lines = [ln.strip() for ln in norm_old.strip("\n").splitlines()]
    if not old_lines or not any(old_lines):
        return None
    content_lines = norm_content.splitlines(keepends=True)
    stripped_content = [ln.strip() for ln in content_lines]
    n = len(old_lines)
    matches: list[int] = []
    for i in range(len(stripped_content) - n + 1):
        if stripped_content[i : i + n] == old_lines:
            matches.append(i)
    if len(matches) != 1:
        return None
    start = matches[0]
    # Preserve base indentation from the matched block in content_lines
    raw_old_lines = norm_old.strip("\n").splitlines()
    first_non_empty_idx = next((idx for idx, ln in enumerate(raw_old_lines) if ln.strip()), 0)
    target_indent = content_lines[start + first_non_empty_idx][
        : len(content_lines[start + first_non_empty_idx])
        - len(content_lines[start + first_non_empty_idx].lstrip(" \t"))
    ]
    old_indent = raw_old_lines[first_non_empty_idx][
        : len(raw_old_lines[first_non_empty_idx])
        - len(raw_old_lines[first_non_empty_idx].lstrip(" \t"))
    ]
    new_lines = norm_new.rstrip("\n").splitlines()
    if target_indent != old_indent and new_lines:
        adjusted: list[str] = []
        for ln in new_lines:
            if not ln.strip():
                adjusted.append("")
            elif old_indent and ln.startswith(old_indent):
                adjusted.append(target_indent + ln[len(old_indent) :])
            elif not old_indent:
                adjusted.append(target_indent + ln)
            else:
                adjusted.append(ln)
        reindented_new = "\n".join(adjusted)
    else:
        reindented_new = norm_new.rstrip("\n")

    trailing_nl = "\n" if content_lines[start + n - 1].endswith("\n") else ""
    replacement_text = reindented_new + trailing_nl
    return "".join(content_lines[:start]) + replacement_text + "".join(content_lines[start + n :])


def apply_file_patches(
    existing_files: dict[str, str],
    patches: list[FilePatch],
) -> list[GeneratedFile]:
    """Apply surgical search-and-replace edits against ``existing_files``."""
    by_lower = {k.lower(): (k, v) for k, v in existing_files.items()}
    patched: list[GeneratedFile] = []
    seen: set[str] = set()
    for fp in patches:
        norm = normalize_output_path(fp.path)
        key = norm.lower()
        if key in seen:
            raise ValueError(f"Duplicate patch entry for path: {norm}")
        seen.add(key)

        if norm in existing_files:
            content = existing_files[norm]
            target_path = norm
        elif key in by_lower:
            target_path, content = by_lower[key]
        else:
            raise ValueError(f"Cannot apply surgical patch to non-existent file: {norm}")

        for idx, edit in enumerate(fp.edits, start=1):
            count = content.count(edit.old_text)
            if count == 0:
                fallback = _replace_whitespace_tolerant(content, edit.old_text, edit.new_text)
                if fallback is not None:
                    content = fallback
                    continue
                preview = edit.old_text[:80].replace("\n", "\\n")
                raise ValueError(
                    f"Patch edit #{idx} for '{target_path}' did not match existing content "
                    f"(snippet: {preview!r})"
                )
            if count > 1:
                raise ValueError(
                    f"Patch edit #{idx} for '{target_path}' matched {count} locations; "
                    "include more surrounding lines so old_text is unique."
                )
            content = content.replace(edit.old_text, edit.new_text, 1)

        patched.append(GeneratedFile(path=target_path, content=content))
    return patched


_ROLE = (
    "You are a Principal Backend Engineer. Implement the task plan as complete, runnable "
    "source files that follow the architecture exactly."
)

_FILE_RULES = (
    "FILE RULES:\n"
    "- Return every file in full: no placeholders, no 'TODO', no omitted sections.\n"
    "- Paths are relative to the project root with forward slashes; never absolute, never "
    "start with 'docs/', never contain '..', never under '.git/'.\n"
    "- Never output a real '.env' file. Ship '.env.example' with placeholder values only.\n"
    f"- At most {MAX_FILES} files; keep each file focused and reasonably small.\n"
    "- Code must be consistent across files: imports, names and endpoints must match.\n"
    "- run_instructions lists the exact commands to install, run and test the project.\n"
    "- 'summary' is one or two sentences describing what was implemented."
)

_STATIC_RULES = (
    "PURE STATIC WEBSITE RULE (no backend, no database in the PRD, architecture or plan):\n"
    "- Do NOT invent a Python, Node or PHP server, a database or a dependency manifest.\n"
    "- Output ONLY README.md (how to open or serve the static site from frontend/) and any "
    "requested static hosting config (e.g. staticwebapp.config.json).\n"
    "- Leave every HTML, CSS and JS file to the Frontend Engineer."
)

_LAYERED_RULES = (
    "LAYERED ARCHITECTURE RULES (backend, full-stack and mobile projects):\n"
    "- Support the requested stack: Python/FastAPI, Node.js/TypeScript, PHP 8.3/MySQL, "
    "Java 21/Spring Boot, Android Kotlin/Compose, React Native/Expo, or Flutter/Dart. "
    "Never switch stacks.\n"
    "- Use 3-tier/4-tier separation: config, models, schemas/dtos, repositories, services, "
    "routes/controllers, tests. Controllers stay thin; services hold business rules; "
    "repositories own all persistence.\n"
    "- Include the stack dependency manifest (requirements.txt, package.json, "
    "composer.json, pom.xml or Gradle files), '.env.example', automated tests (happy "
    "path, validation errors, edge cases) and a README.md with run commands.\n"
    "- Web backends expose GET /health, centralized error handling without leaked stack "
    "traces, input validation, parameterized queries only, and CORS allowlisting.\n"
    "- Files under frontend/ belong to the Frontend Engineer; skip tasks that only "
    "create them."
)

_AUTH_RULES = (
    "AUTHENTICATION INTEGRATION CONTRACT (mandatory when docs/auth_spec.md exists):\n"
    "- Do NOT write or overwrite app/auth/** or tests/test_auth_*.py (owned by Auth Agent).\n"
    "- Follow the Integration Contract in docs/auth_spec.md:\n"
    "  1. Provide app/database.py exporting Base (SQLAlchemy 2 DeclarativeBase) and get_db().\n"
    "  2. Import app.auth.models before Base.metadata.create_all.\n"
    "  3. In app/main.py: import and include router (from app.auth import router as auth_router).\n"
    "  4. Merge required auth environment variables into .env.example.\n"
    "  5. Merge required auth dependencies (e.g. argon2-cffi>=23.1.0) into requirements.txt.\n"
    "  6. Protect routes with Depends(get_current_user) or Depends(require_role) as specified.\n"
)

_SYSTEM_PROMPT = "\n\n".join((_ROLE, _FILE_RULES, _AUTH_RULES, _STATIC_RULES, _LAYERED_RULES))

_REFACTOR_RULES = (
    "REFACTOR MODE (overrides the generic file rules above):\n"
    "- Preserve the existing framework, stack, structure and conventions.\n"
    "- PREFER surgical `patches` (exact `old_text` -> `new_text` edits) when modifying existing "
    "files, especially large files, so untouched code is preserved verbatim. Each `old_text` must "
    "appear verbatim and uniquely in the target file.\n"
    "- Use `files` for brand-new files inside the approved scope or small full rewrites.\n"
    "- Do not return unchanged files. Never return a file marked TRUNCATED in `files`.\n"
    "- Never delete, skip, rename or weaken existing tests or assertions.\n"
    "- Do not add a dependency manifest, README or tests unless the plan requires them."
)

_REPAIR_RULES = (
    "REPAIR MODE (overrides the generic file rules above):\n"
    "- Find and fix the ROOT CAUSE in application code. Never make tests pass by deleting, "
    "skipping or loosening them, and never special-case test inputs.\n"
    "- Edit a test file only if the test itself is demonstrably broken (bad import or "
    "fixture), and say so in the summary.\n"
    "- PREFER surgical `patches` (`old_text` -> `new_text`) for existing files; use `files` "
    "for new files or small full rewrites. Never return a file marked TRUNCATED in `files`.\n"
    "- Never output files under `docs/` (the QA agent writes `docs/test_report.md` itself)."
)

_ITERATE_RULES = (
    "ITERATIVE FEATURE / MODIFICATION MODE (overrides the generic file rules above):\n"
    "- You are upgrading or adding a requested feature to an existing generated project.\n"
    "- You may modify or add ANY project files (frontend/, backend, HTML/CSS/JS/TS, Python, "
    "PHP, mobile, tests, configs) needed to fulfill the user's follow-up instruction.\n"
    "- PREFER surgical `patches` (`old_text` -> `new_text`) for existing files so untouched "
    "features stay intact; use `files` for newly added files or small full rewrites.\n"
    "- Never return a file marked TRUNCATED in `files`.\n"
    "- Keep existing tests passing and add/update tests when adding new backend behavior."
)


def _artifact_text(ctx: AgentContext, name: str) -> str:
    return str(ctx.prior_artifacts.get(name) or "")


def _capped_blueprint(text: str) -> str:
    """Select the blueprint for ``text`` and cap it so prompts stay concise."""
    blueprint = select_blueprint(stack=text, hosting=text)
    if len(blueprint) <= _BLUEPRINT_MAX_CHARS:
        return blueprint
    cut = blueprint[:_BLUEPRINT_MAX_CHARS].rsplit("\n", 1)[0]
    return cut + "\n[... blueprint truncated ...]"


def _is_static_project(ctx: AgentContext) -> bool:
    """Conservative hint: static markers present and no backend framework in the design."""
    arch = _artifact_text(ctx, "architecture")
    tasks = _artifact_text(ctx, "tasks")
    design = f"{arch} {tasks}".lower()
    everything = f"{ctx.prompt} {_artifact_text(ctx, 'prd')} {design}".lower()
    if any(marker in design for marker in _BACKEND_MARKERS):
        return False
    return any(marker in everything for marker in _STATIC_MARKERS)


def _format_files(
    files: dict[str, str],
    *,
    priority_paths: set[str] | None = None,
) -> str:
    """Render files as fenced blocks, prioritizing scoped files and bounding total size."""
    prio = {p.lower() for p in (priority_paths or set())}
    ordered = sorted(
        files.items(),
        key=lambda item: (0 if item[0].lower() in prio else 1, item[0]),
    )
    blocks: list[str] = []
    used = 0
    for path, content in ordered:
        is_prio = path.lower() in prio
        limit = _PRIORITY_FILE_CHAR_LIMIT if is_prio else _FILE_CHAR_LIMIT
        if not is_prio and used >= _TOTAL_FILES_CHAR_BUDGET:
            blocks.append(
                f"### `{path}`\n[OMITTED: workspace budget reached ({len(content)} chars)]"
            )
            continue
        snippet = content[:limit]
        used += len(snippet)
        note = ""
        if len(content) > limit:
            note = f"\n[TRUNCATED: showing {limit} of {len(content)} chars]"
        blocks.append(f"### `{path}`\n```\n{snippet}\n```{note}")
    return "\n\n".join(blocks) or "(no files)"


def _tail(text: str, limit: int = _OUTPUT_CHAR_LIMIT) -> str:
    """Keep the end of long test output, where failures are reported."""
    if len(text) <= limit:
        return text
    return "[... earlier output truncated ...]\n" + text[-limit:]


class BackendAgent(BaseAgent[BackendOutput]):
    role = AgentRole.BACKEND
    output_schema = BackendOutput
    system_prompt = _SYSTEM_PROMPT

    def get_system_prompt(self, ctx: AgentContext) -> str:
        if _is_static_project(ctx):
            return self.system_prompt
        text = f"{ctx.prompt} {_artifact_text(ctx, 'architecture')} {_artifact_text(ctx, 'tasks')}"
        specialists = select_specialists_for_context(text, role_scope="backend", max_specialists=2)
        spec_block = format_specialist_prompt(specialists, mode="build")
        return f"{self.system_prompt}\n\n{spec_block}" if spec_block else self.system_prompt

    def build_user_prompt(self, ctx: AgentContext) -> str:
        text = f"{ctx.prompt} {_artifact_text(ctx, 'architecture')}"
        selected = _capped_blueprint(text)
        if _is_static_project(ctx):
            directive = (
                "This is a PURE STATIC website. Output only README.md and any requested "
                "static hosting config. Do not create a server, database or manifest."
            )
        else:
            directive = (
                "Follow the layered architecture and the blueprint below exactly. Include "
                "config, tests, '.env.example', the dependency manifest and README.md."
            )
            if "# Full-Stack Studio Specification" in (ctx.prompt or ""):
                directive += (
                    "\nFULL-STACK REST CONTRACT (MUST MATCH js-api-client & ui-admin-dashboard):\n"
                    "- Expose CRUD collections at `/api/<table>` matching `db/db_contract.json` 1:1.\n"
                    "- `GET /api/<table>` MUST accept `limit` (default 20), `offset` (default 0), `q`, "
                    "`sort` and return `{\"items\": [...], \"total\": int, \"limit\": int, \"offset\": int}`.\n"
                    "- `POST /api/<table>` returns HTTP 201 + created row; `PATCH /api/<table>/{id}` "
                    "returns updated row; `DELETE /api/<table>/{id}` returns HTTP 204.\n"
                    "- Return structured JSON errors (`{\"detail\": ...}` or RFC-7807) and expose `GET /health`."
                )
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "db_contract", "Approved Database Contract (db_contract.json — MATCH 1:1)")
            + "\n"
            + prior(ctx, "auth_spec", "Authentication Specification")
            + "\n"
            + prior(ctx, "tasks", "Engineering Task Plan")
            + "\n"
            + prior(ctx, "vault_manifest", "Pre-Built Vault Assets & Adaptable Slots")
            + f"\n## Project Type Directive\n{directive}\n"
            + f"\n## Stack-Specific Blueprint\n{selected}\n"
            + "\nWrite the backend source files."
        )

    def to_result(self, parsed: BackendOutput, usage: LLMUsage) -> AgentResult:
        if not parsed.files:
            raise ValueError("Backend agent returned no files")
        if len(parsed.files) > MAX_FILES:
            raise ValueError(f"Backend agent returned {len(parsed.files)} files (max {MAX_FILES})")

        artifacts: list[ArtifactSpec] = []
        seen: set[str] = set()
        for file in parsed.files:
            path = normalize_output_path(file.path)
            key = path.lower()
            if key in seen:
                raise ValueError(f"Backend agent returned the same path twice: {path}")
            if f"{key}/".startswith(RESERVED_PREFIX):
                raise ValueError(f"Backend agent may not write into {RESERVED_PREFIX}: {path}")
            seen.add(key)
            artifacts.append(
                ArtifactSpec(
                    name=path[:200],
                    path=path,
                    artifact_type=artifact_type_for(path),
                    content=file.content,
                )
            )

        notes = (
            "# Backend Implementation Notes\n\n"
            f"{parsed.summary}\n\n"
            f"## Files\n{bullets([f'`{a.path}`' for a in artifacts])}\n\n"
            f"## How to Run\n{parsed.run_instructions.strip()}\n"
        )
        artifacts.append(
            ArtifactSpec(
                name="backend_notes",
                path="docs/backend.md",
                artifact_type=ArtifactType.MARKDOWN,
                content=notes,
            )
        )
        return AgentResult(
            summary=parsed.summary,
            artifacts=artifacts,
            raw_output={
                "summary": parsed.summary,
                "files": [a.path for a in artifacts],
                "run_instructions": parsed.run_instructions,
            },
            usage=usage,
        )

    async def _generate_result(
        self,
        system_extra: str,
        user_prompt: str,
        label: str,
        *,
        existing_files: dict[str, str] | None = None,
    ) -> AgentResult:
        """Run the LLM with retries, applying any surgical patches before building artifacts."""
        base_messages = [
            LLMMessage(role="system", content=f"{self.system_prompt}\n\n{system_extra}"),
            LLMMessage(role="user", content=user_prompt),
        ]
        last_error: Exception | None = None
        for attempt in range(self.max_attempts):
            messages = list(base_messages)
            if attempt > 0 and last_error is not None:
                messages.append(
                    LLMMessage(
                        role="user",
                        content=(
                            f"Your previous {label} attempt failed:\n{last_error}\n"
                            "Fix this exact issue (ensure old_text matches verbatim, no duplicate "
                            "paths, and valid relative paths) and return a valid response."
                        ),
                    )
                )
            try:
                response = await self._llm.generate(
                    messages,
                    response_schema=self.output_schema,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
            except LLMError as exc:
                last_error = exc
                continue
            if response.parsed is None:
                last_error = LLMError(f"Backend {label} received no parsed output")
                continue
            parsed = response.parsed
            if parsed.patches:
                try:
                    patched_files = apply_file_patches(existing_files or {}, parsed.patches)
                except ValueError as exc:
                    last_error = exc
                    continue
                merged_files = list(parsed.files) + patched_files
                parsed = parsed.model_copy(update={"files": merged_files, "patches": []})
            # In repair/refactor/iterate modes, drop any stray docs/ files the LLM emitted
            # alongside real code fixes (e.g. docs/test_report.md) instead of crashing the run.
            non_doc_files = []
            for f in parsed.files:
                norm_p = f.path.strip().replace("\\", "/")
                while norm_p.startswith("./"):
                    norm_p = norm_p[2:]
                if not f"{norm_p.lower()}/".startswith(RESERVED_PREFIX):
                    non_doc_files.append(f)
            if non_doc_files and len(non_doc_files) != len(parsed.files):
                parsed = parsed.model_copy(update={"files": non_doc_files})
            try:
                return self.to_result(parsed, response.usage)
            except ValueError as exc:
                last_error = exc
                continue
        raise last_error or LLMError(f"Backend {label} produced no result")

    async def refactor_existing(
        self,
        ctx: AgentContext,
        *,
        existing_files: dict[str, str],
        allowed_scope: set[str],
        baseline_test_output: str,
    ) -> AgentResult:
        """Apply the approved refactoring task plan to an existing project's working copy."""
        scope_list = (
            ", ".join(f"`{p}`" for p in sorted(allowed_scope))
            or "(any non-test source file)"
        )
        user_prompt = (
            request_header(ctx)
            + "\n"
            + prior(ctx, "repo_map", "Scanned Repository Map")
            + "\n"
            + prior(ctx, "gap_analysis", "Approved Gap Analysis")
            + "\n"
            + prior(ctx, "tasks", "Approved Engineering Task Plan")
            + f"\n## Approved File Scope\n{scope_list}\n"
            + "\n## Current Project Files\n"
            + f"{_format_files(existing_files, priority_paths=allowed_scope)}\n"
            + f"\n## Baseline Test Output\n```\n{_tail(baseline_test_output)}\n```\n"
            + "\nApply the approved refactoring plan while preserving the existing stack and "
            "framework. Prefer surgical `patches` for existing files and use `files` for new "
            "files within the approved scope. Do NOT delete, skip, or weaken existing tests."
        )
        spec_block = format_specialist_prompt(
            select_specialists_for_context(
                f"{ctx.prompt} {_artifact_text(ctx, 'architecture')}",
                role_scope="any",
                file_paths=existing_files.keys(),
                max_specialists=2,
            ),
            mode="build",
        )
        system_extra = f"{_REFACTOR_RULES}\n\n{spec_block}" if spec_block else _REFACTOR_RULES
        return await self._generate_result(
            system_extra, user_prompt, "refactor", existing_files=existing_files
        )

    async def repair(
        self,
        ctx: AgentContext,
        *,
        existing_files: dict[str, str],
        test_output: str,
        attempt: int,
    ) -> AgentResult:
        """Ask the LLM to fix failing tests given the current workspace files and test output."""
        low_out = (test_output or "").lower()
        failing_priority = {
            rel
            for rel in existing_files
            if rel.lower() in low_out or rel.rsplit("/", 1)[-1].lower() in low_out
        }
        user_prompt = (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "db_contract", "Approved Database Contract (db_contract.json — MATCH 1:1)")
            + f"\n## Current Workspace Files\n"
            + f"{_format_files(existing_files, priority_paths=failing_priority)}\n"
            + f"\n## Failing Test Output (Repair Attempt {attempt})\n"
            + f"```\n{_tail(test_output)}\n```\n"
            + "\nFix the root cause of the test failures in application code. Prefer surgical "
            "`patches` for existing files and use `files` for new files. Do not weaken tests."
        )
        spec_block = format_specialist_prompt(
            select_specialists_for_context(
                f"{ctx.prompt} {_artifact_text(ctx, 'architecture')}",
                role_scope="any",
                file_paths=existing_files.keys(),
                max_specialists=2,
            ),
            mode="build",
        )
        system_extra = f"{_REPAIR_RULES}\n\n{spec_block}" if spec_block else _REPAIR_RULES
        return await self._generate_result(
            system_extra, user_prompt, "repair", existing_files=existing_files
        )

    async def iterate_workspace(
        self,
        ctx: AgentContext,
        *,
        existing_files: dict[str, str],
        instruction: str,
        target_files: set[str] | None = None,
    ) -> AgentResult:
        """Apply a user follow-up feature or modification request to an existing workspace."""
        target_section = ""
        if target_files:
            listed = ", ".join(f"`{p}`" for p in sorted(target_files))
            target_section = f"\n## Requested Focus Files\n{listed}\n"
        user_prompt = (
            request_header(ctx)
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "db_contract", "Approved Database Contract (db_contract.json — MATCH 1:1)")
            + "\n"
            + prior(ctx, "auth_spec", "Authentication Specification")
            + f"\n## Follow-Up Change Request\n{instruction.strip()}\n"
            + target_section
            + "\n## Current Workspace Files\n"
            + f"{_format_files(existing_files, priority_paths=target_files)}\n"
            + "\nImplement the requested feature or modification cleanly. Prefer surgical "
            "`patches` for existing files and `files` for new files."
        )
        spec_block = format_specialist_prompt(
            select_specialists_for_context(
                f"{ctx.prompt} {instruction} {_artifact_text(ctx, 'architecture')}",
                role_scope="any",
                file_paths=target_files or existing_files.keys(),
                max_specialists=2,
            ),
            mode="build",
        )
        system_extra = f"{_ITERATE_RULES}\n\n{spec_block}" if spec_block else _ITERATE_RULES
        return await self._generate_result(
            system_extra, user_prompt, "iterate", existing_files=existing_files
        )
