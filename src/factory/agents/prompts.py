"""Small helpers shared by the agent prompt builders."""

from factory.agents.base import AgentContext


def section(title: str, body: str) -> str:
    return f"## {title}\n{body.strip()}\n"


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items) if items else "- (none)"


def request_header(ctx: AgentContext) -> str:
    parts = [
        section("Project", ctx.project_name),
        section("Original request", ctx.prompt),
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


def prior(ctx: AgentContext, name: str, title: str) -> str:
    """Render an earlier artifact as a prompt section, or an empty string if absent."""
    content = ctx.prior_artifacts.get(name)
    return section(title, content) if content else ""
