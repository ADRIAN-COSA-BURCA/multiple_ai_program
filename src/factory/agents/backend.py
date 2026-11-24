"""Backend Engineer agent: build, refactor and self-heal backend source files.

Three entry points share one output contract (``BackendOutput`` -> artifacts):

* ``run`` (via ``build_user_prompt``): generate backend/config/test/README files.
* ``refactor_existing``: apply an approved fix plan to a disposable working copy.
* ``repair``: fix failing tests during QA verification.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.blueprint import select_blueprint
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMError, LLMMessage, LLMUsage
from factory.schemas.common import AgentRole, ArtifactType

MAX_FILES = 25
RESERVED_PREFIX = "docs/"  # planning documents written by the other agents

_BLUEPRINT_MAX_CHARS = 6000
_FILE_CHAR_LIMIT = 6000
_OUTPUT_CHAR_LIMIT = 8000
_ENV_EXAMPLE = ".env.example"
_WINDOWS_DRIVE = re.compile(r"^[A-Za-z]:")

_CODE_SUFFIXES = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".php", ".java", ".kt", ".kts", ".sql", ".sh",
    ".ps1", ".css", ".html", ".toml", ".yml", ".yaml", ".ini", ".cfg", ".txt", ".env",
    ".xml", ".gradle", ".properties",
}  # fmt: skip
_CODE_NAMES = {"dockerfile", "makefile", ".gitignore", ".dockerignore", ".env.example"}

_STATIC_MARKERS = (
    "static website", "static site", "pure static", "no backend", "without a backend",
    "tier: static", "tier**: static",
)  # fmt: skip
_BACKEND_MARKERS = (
    "fastapi", "flask", "django", "express", "fastify", "nestjs", "laravel", "spring",
    "node.js", "php", "sqlalchemy", "prisma", "android", "kotlin",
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


class BackendOutput(BaseModel):
    summary: str
    files: list[GeneratedFile]
    run_instructions: str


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
    "LAYERED ARCHITECTURE RULES (backend, full-stack and Android projects):\n"
    "- Support the requested stack: Python/FastAPI, Node.js/TypeScript, PHP 8.3/MySQL, "
    "Java 21/Spring Boot, or Android Kotlin/Compose. Never switch stacks.\n"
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
    "- Return ONLY complete, updated contents of files inside the approved scope that "
    "must change (or new files inside it). Do not return unchanged files.\n"
    "- Never delete, skip, rename or weaken existing tests or assertions.\n"
    "- Never return a file marked TRUNCATED; you cannot see all of its content.\n"
    "- Do not add a dependency manifest, README or tests unless the plan requires them."
)

_REPAIR_RULES = (
    "REPAIR MODE (overrides the generic file rules above):\n"
    "- Find and fix the ROOT CAUSE in application code. Never make tests pass by deleting, "
    "skipping or loosening them, and never special-case test inputs.\n"
    "- Edit a test file only if the test itself is demonstrably broken (bad import or "
    "fixture), and say so in the summary.\n"
    "- Return ONLY complete, updated contents of files that must change or be added.\n"
    "- Never return a file marked TRUNCATED; you cannot see all of its content."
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


def _format_files(files: dict[str, str]) -> str:
    """Render files as fenced blocks, flagging any that were cut for length."""
    blocks = []
    for path, content in sorted(files.items()):
        note = ""
        if len(content) > _FILE_CHAR_LIMIT:
            note = f"\n[TRUNCATED: showing {_FILE_CHAR_LIMIT} of {len(content)} chars]"
        blocks.append(f"### `{path}`\n```\n{content[:_FILE_CHAR_LIMIT]}\n```{note}")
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
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "auth_spec", "Authentication Specification")
            + "\n"
            + prior(ctx, "tasks", "Engineering Task Plan")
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
        self, system_extra: str, user_prompt: str, label: str
    ) -> AgentResult:
        """Run the LLM with retries and convert the parsed output to a result."""
        messages = [
            LLMMessage(role="system", content=f"{self.system_prompt}\n\n{system_extra}"),
            LLMMessage(role="user", content=user_prompt),
        ]
        last_error: LLMError | None = None
        for _ in range(self.max_attempts):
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
            return self.to_result(response.parsed, response.usage)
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
            + f"\n## Current Project Files\n{_format_files(existing_files)}\n"
            + f"\n## Baseline Test Output\n```\n{_tail(baseline_test_output)}\n```\n"
            + "\nApply the approved refactoring plan while preserving the existing stack and "
            "framework. Return ONLY the complete, updated contents of the files within the "
            "approved scope that need to be modified. Do NOT delete, skip, or weaken "
            "existing acceptance tests."
        )
        return await self._generate_result(_REFACTOR_RULES, user_prompt, "refactor")

    async def repair(
        self,
        ctx: AgentContext,
        *,
        existing_files: dict[str, str],
        test_output: str,
        attempt: int,
    ) -> AgentResult:
        """Ask the LLM to fix failing tests given the current workspace files and test output."""
        user_prompt = (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + f"\n## Current Workspace Files\n{_format_files(existing_files)}\n"
            + f"\n## Failing Test Output (Repair Attempt {attempt})\n"
            + f"```\n{_tail(test_output)}\n```\n"
            + "\nFix the root cause of the test failures in application code. Return ONLY the "
            "complete, updated contents of the files that need to be modified or added so "
            "that the test suite passes. Do not weaken or skip tests."
        )
        return await self._generate_result(_REPAIR_RULES, user_prompt, "repair")
