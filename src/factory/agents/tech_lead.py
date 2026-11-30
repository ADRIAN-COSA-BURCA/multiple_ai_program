"""Tech Lead agent: turns the approved design into an ordered engineering task plan.

Two planning modes share one output contract (``docs/tasks.md``):

* ``build_new``: PRD + architecture -> full task plan for a new project.
* ``ingest_existing``: repo map + approved gap analysis -> tightly scoped task plan.
  The ``**Files:**`` lines define the approved refactor scope (parsed downstream).
"""

from __future__ import annotations

import re

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.blueprint import select_blueprint
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType

_BLUEPRINT_MAX_CHARS = 6000
_WINDOWS_DRIVE = re.compile(r"^[A-Za-z]:")


class EngineeringTask(BaseModel):
    id: str
    title: str
    description: str
    files: list[str]
    acceptance_criteria: list[str]


class TaskPlanOutput(BaseModel):
    summary: str
    tasks: list[EngineeringTask]


def normalize_task_path(raw: str, task_id: str = "") -> str:
    """Return a clean repo-relative POSIX path or raise ``ValueError``.

    Converts backslashes, strips ``./`` prefixes and backticks, and rejects empty,
    absolute, parent-traversing (``..``) and ``docs/`` paths.
    """
    label = f"{task_id}: " if task_id else ""
    path = raw.strip().strip("`").replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    if path.startswith(("/", "~")) or _WINDOWS_DRIVE.match(path):
        raise ValueError(f"{label}absolute file path not allowed: {raw!r}")
    parts = [p for p in path.split("/") if p not in ("", ".")]
    if not parts:
        raise ValueError(f"{label}empty file path: {raw!r}")
    if ".." in parts:
        raise ValueError(f"{label}parent traversal not allowed in file path: {raw!r}")
    if parts[0].lower() == "docs":
        raise ValueError(f"{label}tasks must not target docs/: {raw!r}")
    return "/".join(parts)


_ROLE = (
    "You are a Staff Tech Lead. Turn the approved inputs into a short, ordered, "
    "unambiguous implementation plan that backend and frontend engineers (or the "
    "refactor workflow) will execute exactly as written."
)

_GENERAL_RULES = (
    "GENERAL RULES:\n"
    "- Between 3 and 10 tasks, in build order; ids are T1, T2, ...\n"
    "- Each task has a clear title, a concrete description, the files it creates or "
    "modifies, and testable acceptance criteria.\n"
    "- Files are relative paths with forward slashes, no leading './', no '..', never "
    "absolute, and never under docs/ (the plan itself lives there).\n"
    "- Always include a task for automated tests and one for README.md with run "
    "instructions (for existing repos, extend the existing ones instead).\n"
    "- Do not add scope beyond the approved inputs.\n"
    "- 'summary' is one or two sentences describing the plan."
)

_MODE_PLAYBOOKS = (
    "MODE PLAYBOOKS (the user prompt states the planning mode and stack):\n"
    "- Static / interactive website: every task stays under frontend/ "
    "(frontend/index.html, frontend/assets/css/..., frontend/assets/js/...) plus "
    "README.md. NO backend or database tasks. Cover semantic HTML, responsive "
    "token-based CSS, modular JS and animations with a prefers-reduced-motion fallback, "
    "accessibility and SEO checks, and the README.\n"
    "- 3-tier / 4-tier full-stack web app, in dependency order: (1) configuration, "
    "database models and migrations; (2) schemas/DTOs, repositories and the OOP service "
    "layer; (3) thin API routes/controllers, centralized error handling and /health; "
    "(4) frontend UI under frontend/ wired to the exact API endpoints; (5) automated "
    "tests (happy path, validation errors, edge cases); (6) README.md, plus Dockerfile "
    "and docker-compose.yml or cloud config when requested. Follow the folder layout in "
    "the architecture document.\n"
    "- Mobile app (Android Kotlin/Compose, React Native/Expo, or Flutter/Dart): "
    "project config (Gradle/package.json/pubspec.yaml); domain models, services and "
    "storage/API client; navigation, screens and state management; unit/widget tests; README.md.\n"
    "- Existing repository fix/upgrade (mode ingest_existing): preserve the existing "
    "framework and stack. Each task's files list is STRICTLY the existing files to "
    "modify or the new files to add, using exact relative paths from the repo map "
    "(no 'source/' prefix), because docs/tasks.md defines the approved refactor scope. "
    "Never delete, skip or weaken existing tests; add a final verification task "
    "confirming existing and new tests pass."
)

_AUTH_RULES = (
    "AUTHENTICATION AND FILE OWNERSHIP RULES:\n"
    "- If docs/auth_spec.md exists, the Auth Agent has already generated the auth specification "
    "and any required auth modules (e.g. app/auth/**, tests/test_auth_*.py).\n"
    "- Do NOT plan tasks that create or modify app/auth/** or tests/test_auth_*.py.\n"
    "- Include a task for Backend to integrate auth per Integration Contract in docs/auth_spec.md "
    "(mount auth router, provide Base and get_db, protect sensitive routes).\n"
)

_SYSTEM_PROMPT = "\n\n".join((_ROLE, _GENERAL_RULES, _AUTH_RULES, _MODE_PLAYBOOKS))


def _planning_mode(ctx: AgentContext) -> str:
    """Return ``ingest_existing`` when repo map and gap analysis exist, else ``build_new``."""
    artifacts = ctx.prior_artifacts
    if artifacts.get("repo_map") and artifacts.get("gap_analysis"):
        return "ingest_existing"
    return "build_new"


def _blueprint_section(ctx: AgentContext) -> str:
    """Build the blueprint section from the prompt and the architecture artifact."""
    arch = str(ctx.prior_artifacts.get("architecture") or "")
    text = f"{ctx.prompt} {arch}"
    blueprint = select_blueprint(stack=text, hosting=text)
    if len(blueprint) > _BLUEPRINT_MAX_CHARS:
        cut = blueprint[:_BLUEPRINT_MAX_CHARS].rsplit("\n", 1)[0]
        blueprint = cut + "\n[... blueprint truncated ...]"
    return (
        "## Applicable Engineering Blueprint\n"
        f"{blueprint}\n"
        "Follow this blueprint for task structure and file paths. For existing "
        "repositories the existing stack takes precedence."
    )


class TechLeadAgent(BaseAgent[TaskPlanOutput]):
    role = AgentRole.TECH_LEAD
    output_schema = TaskPlanOutput
    system_prompt = _SYSTEM_PROMPT

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return (
            request_header(ctx)
            + f"\n## Planning Mode\n{_planning_mode(ctx)}\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "db_contract", "Approved Database Contract (db_contract.json)")
            + "\n"
            + prior(ctx, "auth_spec", "Authentication Specification")
            + "\n"
            + prior(ctx, "repo_map", "Scanned Repository Map")
            + "\n"
            + prior(ctx, "gap_analysis", "Gap Analysis")
            + "\n"
            + _blueprint_section(ctx)
            + "\n\nWrite the engineering task plan."
        )

    def to_result(self, parsed: TaskPlanOutput, usage: LLMUsage) -> AgentResult:
        if not parsed.tasks:
            raise ValueError("Tech Lead returned an empty task plan")
        seen_ids: set[str] = set()
        clean_tasks: list[EngineeringTask] = []
        blocks = []
        for task in parsed.tasks:
            if task.id in seen_ids:
                raise ValueError(f"Tech Lead returned duplicate task id {task.id!r}")
            seen_ids.add(task.id)
            files = list(dict.fromkeys(normalize_task_path(f, task.id) for f in task.files))
            clean_tasks.append(task.model_copy(update={"files": files}))
            files_md = ", ".join(f"`{f}`" for f in files) or "(none)"
            blocks.append(
                f"## {task.id}: {task.title}\n{task.description}\n\n"
                f"**Files:** {files_md}\n\n"
                f"**Acceptance criteria:**\n{bullets(task.acceptance_criteria)}\n"
            )
        markdown = "# Engineering Task Plan\n\n" + "\n".join(blocks)
        clean_plan = parsed.model_copy(update={"tasks": clean_tasks})
        return AgentResult(
            summary=parsed.summary,
            artifacts=[
                ArtifactSpec(
                    name="tasks",
                    path="docs/tasks.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=markdown,
                )
            ],
            raw_output=clean_plan.model_dump(),
            usage=usage,
        )
