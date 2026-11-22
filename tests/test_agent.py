import pytest
from pydantic import BaseModel

from factory.agents import AgentContext, AgentRegistry, AgentResult, ArtifactSpec, BaseAgent
from factory.llm import FakeLLMClient, LLMUsage
from factory.schemas import AgentRole, ArtifactType


class StubDocOutput(BaseModel):
    summary: str
    markdown: str


class StubPMAgent(BaseAgent[StubDocOutput]):
    role = AgentRole.PRODUCT_MANAGER
    system_prompt = "You are a stub PM agent."
    output_schema = StubDocOutput

    def build_user_prompt(self, ctx: AgentContext) -> str:
        return f"Project: {ctx.project_name}\nPrompt: {ctx.prompt}"

    def to_result(self, parsed: StubDocOutput, usage: LLMUsage) -> AgentResult:
        return AgentResult(
            summary=parsed.summary,
            artifacts=[
                ArtifactSpec(
                    name="prd",
                    path="docs/prd.md",
                    artifact_type=ArtifactType.MARKDOWN,
                    content=parsed.markdown,
                )
            ],
            raw_output=parsed.model_dump(),
            usage=usage,
        )


async def test_base_agent_and_registry():
    llm = FakeLLMClient(responses=[{"summary": "PRD ready", "markdown": "# PRD"}])
    agent = StubPMAgent(llm)
    registry = AgentRegistry([agent])

    assert registry.get(AgentRole.PRODUCT_MANAGER) is agent
    with pytest.raises(KeyError):
        registry.get(AgentRole.BACKEND)

    ctx = AgentContext(
        run_id="r1",
        task_id="t1",
        project_name="todo-api",
        prompt="Build a todo API",
        task_title="Write PRD",
    )
    result = await agent.run(ctx)
    assert result.summary == "PRD ready"
    assert len(result.artifacts) == 1
    assert result.artifacts[0].path == "docs/prd.md"
    assert result.usage.total_tokens == 150
