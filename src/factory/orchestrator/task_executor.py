"""Stage E2 — Per-Task Execution Engine (Sub-Task Fan-Out).

Parses `docs/tasks.md` produced by `TechLeadAgent` into ordered `ParsedEngineeringTask`
items, partitions them cleanly by role (`backend` vs `frontend`), and executes each
sub-task sequentially so large multi-module applications are no longer capped by a
single-call `MAX_FILES = 25` ceiling or one LLM output window.

Supports both:
- Standard structured single-shot `agent.run(sub_ctx)` per sub-task, and
- Stage E1 bounded multi-turn `agent.run_with_tools(sub_ctx, gateway)` when
  `AGENT_TOOL_LOOP_ENABLED=true`.
"""

from __future__ import annotations

import logging
import re
import time
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.tech_lead import normalize_task_path
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole
from factory.tools.agent_tools import AgentToolGateway
from factory.tools.workspace import WorkspaceTool

logger = logging.getLogger(__name__)

_TASK_HEADER_RE = re.compile(r"^##\s+(T\d+[A-Za-z0-9_-]*)\s*:\s*(.+?)\s*$", re.MULTILINE)
_FILES_LINE_RE = re.compile(r"^\*\*Files:\*\*\s*(.+?)\s*$", re.MULTILINE)
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_AC_SECTION_RE = re.compile(
    r"\*\*Acceptance criteria:\*\*\s*\n(.*?)(?=\n##\s+T\d+|\Z)",
    re.DOTALL | re.IGNORECASE,
)
_FRONTEND_KEYWORDS = ("frontend", "ui ", "ui/", "react", "vite", "next.js", "css", "html", "page")


class ParsedEngineeringTask(BaseModel):
    """One engineering sub-task parsed from `docs/tasks.md`."""

    id: str
    title: str
    description: str = ""
    files: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)


class SubTaskExecutionRecord(BaseModel):
    """Per-subtask telemetry recorded into `AgentResult.raw_output`."""

    id: str
    title: str
    mode: str  # "single_shot" | "tool_loop"
    files_written: list[str] = Field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: str = "0.000000"
    duration_ms: int = 0
    summary: str = ""
    tool_audit: list[dict[str, Any]] = Field(default_factory=list)


def _norm_key(path: str) -> str:
    p = path.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lower()


def parse_tasks_markdown(markdown: str) -> list[ParsedEngineeringTask]:
    """Deterministically parse `docs/tasks.md` into ordered `ParsedEngineeringTask` items."""
    if not markdown or not markdown.strip():
        return []

    matches = list(_TASK_HEADER_RE.finditer(markdown))
    if not matches:
        return []

    parsed: list[ParsedEngineeringTask] = []
    seen_ids: set[str] = set()

    for idx, match in enumerate(matches):
        task_id = match.group(1).strip()
        title = match.group(2).strip()
        if task_id in seen_ids:
            continue
        seen_ids.add(task_id)

        block_start = match.end()
        block_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(markdown)
        block = markdown[block_start:block_end].strip()

        # Extract description (text before **Files:** or **Acceptance criteria:**)
        desc_end = len(block)
        for marker in ("**Files:**", "**Acceptance criteria:**"):
            pos = block.find(marker)
            if pos != -1 and pos < desc_end:
                desc_end = pos
        description = block[:desc_end].strip()

        # Extract & sanitize file paths
        files: list[str] = []
        files_match = _FILES_LINE_RE.search(block)
        if files_match:
            raw_line = files_match.group(1).strip()
            candidates = _BACKTICK_RE.findall(raw_line)
            if not candidates and raw_line.lower() != "(none)":
                candidates = [part.strip() for part in raw_line.split(",") if part.strip()]
            for raw_path in candidates:
                try:
                    clean = normalize_task_path(raw_path, task_id)
                except ValueError:
                    continue
                if clean not in files:
                    files.append(clean)

        # Extract acceptance criteria bullet lines
        criteria: list[str] = []
        ac_match = _AC_SECTION_RE.search(block)
        if ac_match:
            for line in ac_match.group(1).splitlines():
                stripped = line.strip()
                if stripped.startswith(("-", "*")):
                    item = stripped.lstrip("-* ").strip()
                    if item:
                        criteria.append(item)

        parsed.append(
            ParsedEngineeringTask(
                id=task_id,
                title=title,
                description=description,
                files=files,
                acceptance_criteria=criteria,
            )
        )

    return parsed


def _is_frontend_path(path: str) -> bool:
    norm = _norm_key(path)
    return norm.startswith("frontend/")


def partition_tasks_for_role(
    tasks: list[ParsedEngineeringTask],
    role: AgentRole,
) -> list[ParsedEngineeringTask]:
    """Select and scope sub-tasks belonging to `AgentRole.BACKEND` or `AgentRole.FRONTEND`.

    Mixed tasks that list both `frontend/` and non-`frontend/` files are cleanly split
    so each role only receives its own owned file paths.
    """
    if role not in (AgentRole.BACKEND, AgentRole.FRONTEND):
        return []

    scoped: list[ParsedEngineeringTask] = []
    for task in tasks:
        fe_files = [f for f in task.files if _is_frontend_path(f)]
        be_files = [f for f in task.files if not _is_frontend_path(f)]

        if task.files:
            chosen = fe_files if role == AgentRole.FRONTEND else be_files
            if not chosen:
                continue
            scoped.append(task.model_copy(update={"files": chosen}))
            continue

        # Fallback heuristic when a task lists no explicit files
        text = f"{task.title} {task.description}".lower()
        looks_frontend = any(kw in text for kw in _FRONTEND_KEYWORDS)
        if (role == AgentRole.FRONTEND and looks_frontend) or (
            role == AgentRole.BACKEND and not looks_frontend
        ):
            scoped.append(task)

    return scoped


def _build_subtask_directive(
    subtask: ParsedEngineeringTask,
    index: int,
    total: int,
    completed_summary_lines: list[str],
    written_paths: list[str],
) -> str:
    """Build a focused, unambiguous execution directive for one sub-task wave."""
    lines = [
        f"PER-TASK EXECUTION WAVE ({index}/{total}) — EXECUTE ONLY THIS SUB-TASK:",
        f"Sub-task ID: {subtask.id}",
        f"Sub-task Title: {subtask.title}",
    ]
    if subtask.description:
        lines.append(f"Description: {subtask.description}")
    if subtask.files:
        files_fmt = ", ".join(f"`{f}`" for f in subtask.files)
        lines.append(f"Target Files (create or update ONLY these files): {files_fmt}")
    if subtask.acceptance_criteria:
        lines.append("Acceptance Criteria:")
        lines.extend(f"- {ac}" for ac in subtask.acceptance_criteria)
    if completed_summary_lines:
        lines.append("\nAlready Completed Earlier Sub-Tasks in This Run:")
        lines.extend(f"- {s}" for s in completed_summary_lines[-8:])
    if written_paths:
        preview = ", ".join(f"`{p}`" for p in written_paths[-30:])
        lines.append(f"\nFiles Already Written by Earlier Sub-Tasks: {preview}")
    lines.append(
        "\nFocus strictly on this sub-task's files and acceptance criteria so every file "
        "is complete, production-grade, and consistent with previously written modules."
    )
    return "\n".join(lines)


async def execute_role_subtasks(
    *,
    agent: BaseAgent[Any],
    base_ctx: AgentContext,
    role: AgentRole,
    subtasks: list[ParsedEngineeringTask],
    workspace: WorkspaceTool | None = None,
    max_subtasks: int = 12,
    use_tool_loop: bool = False,
    tool_loop_max_turns: int = 8,
) -> AgentResult:
    """Execute a role's parsed sub-tasks sequentially and aggregate artifacts & usage."""
    bounded = subtasks[: max(1, max_subtasks)]
    total = len(bounded)

    merged_artifacts: dict[str, ArtifactSpec] = {}
    written_paths_order: list[str] = []
    completed_summaries: list[str] = []
    records: list[SubTaskExecutionRecord] = []

    total_prompt = 0
    total_completion = 0
    total_cost = Decimal("0.000000")

    allowed_prefixes = ["frontend/"] if role == AgentRole.FRONTEND else None

    for idx, subtask in enumerate(bounded, start=1):
        t0 = time.monotonic()
        directive = _build_subtask_directive(
            subtask,
            index=idx,
            total=total,
            completed_summary_lines=completed_summaries,
            written_paths=written_paths_order,
        )
        combined_desc = (
            f"{base_ctx.task_description}\n\n{directive}"
            if base_ctx.task_description
            else directive
        )
        sub_ctx = base_ctx.model_copy(
            update={
                "task_title": f"[{subtask.id}] {subtask.title}",
                "task_description": combined_desc,
            }
        )

        try:
            if use_tool_loop and workspace is not None:
                gateway = AgentToolGateway(
                    workspace,
                    allowed_write_prefixes=allowed_prefixes,
                )
                sub_result = await agent.run_with_tools(
                    sub_ctx,
                    gateway,
                    max_turns=tool_loop_max_turns,
                )
                mode = "tool_loop"
            else:
                sub_result = await agent.run(sub_ctx)
                mode = "single_shot"
        except Exception as exc:
            raise RuntimeError(
                f"Sub-task {subtask.id} ({subtask.title}) failed: {exc}"
            ) from exc

        sub_written: list[str] = []
        for spec in sub_result.artifacts:
            norm = _norm_key(spec.path)
            merged_artifacts[norm] = spec
            sub_written.append(spec.path)
            if spec.path not in written_paths_order:
                written_paths_order.append(spec.path)
            # Persist intermediate files into workspace so subsequent sub-tasks can inspect them
            if workspace is not None and mode == "single_shot":
                try:
                    workspace.write_text(spec.path, spec.content)
                except Exception:
                    logger.debug("Skipped intermediate workspace write for %s", spec.path)

        total_prompt += sub_result.usage.prompt_tokens
        total_completion += sub_result.usage.completion_tokens
        total_cost += sub_result.usage.estimated_cost_usd

        duration_ms = int((time.monotonic() - t0) * 1000)
        completed_summaries.append(f"{subtask.id} ({subtask.title}): {sub_result.summary}")
        sub_tool_audit = (
            list(sub_result.raw_output.get("tool_audit") or [])
            if isinstance(sub_result.raw_output, dict)
            else []
        )
        records.append(
            SubTaskExecutionRecord(
                id=subtask.id,
                title=subtask.title,
                mode=mode,
                files_written=sub_written,
                prompt_tokens=sub_result.usage.prompt_tokens,
                completion_tokens=sub_result.usage.completion_tokens,
                estimated_cost_usd=str(sub_result.usage.estimated_cost_usd),
                duration_ms=duration_ms,
                summary=sub_result.summary,
                tool_audit=sub_tool_audit,
            )
        )

    final_artifacts = list(merged_artifacts.values())
    id_range = f"{bounded[0].id}–{bounded[-1].id}" if total > 1 else bounded[0].id
    summary = (
        f"Executed {total} sub-task(s) ({id_range}) for {role.value}: "
        f"{len(final_artifacts)} unique file(s) produced."
    )
    return AgentResult(
        summary=summary,
        artifacts=final_artifacts,
        raw_output={
            "per_task_execution": True,
            "subtasks_executed": total,
            "subtask_execution": [r.model_dump() for r in records],
        },
        usage=LLMUsage(
            prompt_tokens=total_prompt,
            completion_tokens=total_completion,
            estimated_cost_usd=total_cost,
        ),
    )
