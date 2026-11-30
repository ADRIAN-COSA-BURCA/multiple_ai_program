"""Small helpers shared by the agent prompt builders."""

from factory.agents.base import AgentContext


def section(title: str, body: str) -> str:
    return f"## {title}\n{body.strip()}\n"


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items) if items else "- (none)"


_MAX_PROMPT_CHARS = 60_000
_DEFAULT_PRIOR_MAX_CHARS = 32_000


def _clip(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return f"{text[:max_chars]}\n... (truncated from {len(text):,} chars to fit context budget)"


def request_header(ctx: AgentContext) -> str:
    parts = [
        section("Project", ctx.project_name),
        section("Original request", _clip(ctx.prompt, _MAX_PROMPT_CHARS)),
        section("Your task", ctx.task_title),
    ]
    if ctx.task_description:
        parts.append(section("Task details", ctx.task_description))
    if ctx.reviewer_feedback:
        parts.append(
            section(
                "Reviewer feedback (must be addressed in this revision)",
                ctx.reviewer_feedback,
            )
        )
    return "\n".join(parts)


def prior(
    ctx: AgentContext,
    name: str,
    title: str,
    *,
    max_chars: int = _DEFAULT_PRIOR_MAX_CHARS,
) -> str:
    """Render an earlier artifact as a prompt section (budget-capped), or empty if absent."""
    content = ctx.prior_artifacts.get(name)
    return section(title, _clip(content, max_chars)) if content else ""
