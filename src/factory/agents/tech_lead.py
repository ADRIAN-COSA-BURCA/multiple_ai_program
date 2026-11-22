"""Tech Lead agent: breaks the approved design into an ordered engineering task plan."""

from pydantic import BaseModel

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.prompts import bullets, prior, request_header
from factory.llm.base import LLMUsage
from factory.schemas.common import AgentRole, ArtifactType


class EngineeringTask(BaseModel):
    id: str
    title: str
    description: str
    files: list[str]
    acceptance_criteria: list[str]


class TaskPlanOutput(BaseModel):
    summary: str
    tasks: list[EngineeringTask]


class TechLeadAgent(BaseAgent[TaskPlanOutput]):
    role = AgentRole.TECH_LEAD
    output_schema = TaskPlanOutput
    system_prompt = (
        "You are a Tech Lead. Break the approved PRD and architecture into a short, ordered "
        "implementation plan for one backend engineer.\n"
        "Rules:\n"
        "- Between 3 and 8 tasks, in the order they should be built; ids are T1, T2, ...\n"
        "- Each task lists the files it creates (relative paths) and its acceptance criteria.\n"
        "- Include a task for automated tests and one for a README with run instructions.\n"
        "- Do not add scope beyond the PRD and architecture.\n"
        "- 'summary' is one or two sentences describing the plan."
    )

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return (
            request_header(ctx)
            + "\n"
            + prior(ctx, "prd", "Product Requirements Document")
            + "\n"
            + prior(ctx, "architecture", "Architecture")
            + "\n"
            + prior(ctx, "repo_map", "Scanned Repository Map")
            + "\n"
            + prior(ctx, "gap_analysis", "Gap Analysis")
            + "\nWrite the engineering task plan."
        )

    def to_result(self, parsed: TaskPlanOutput, usage: LLMUsage) -> AgentResult:
        if not parsed.tasks:
            raise ValueError("Tech Lead returned an empty task plan")
        blocks = []
        for task in parsed.tasks:
            files = ", ".join(f"`{f}`" for f in task.files) or "(none)"
            blocks.append(
                f"## {task.id}: {task.title}\n{task.description}\n\n"
                f"**Files:** {files}\n\n"
                f"**Acceptance criteria:**\n{bullets(task.acceptance_criteria)}\n"
            )
        markdown = "# Engineering Task Plan\n\n" + "\n".join(blocks)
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
            raw_output=parsed.model_dump(),
            usage=usage,
        )
