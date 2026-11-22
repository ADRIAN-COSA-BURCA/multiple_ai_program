"""Default build-from-scratch pipeline: PM -> Architect -> [gate] -> Tech Lead -> Backend."""

from factory.agents import (
    AgentRegistry,
    ArchitectAgent,
    BackendAgent,
    CodeAnalystAgent,
    ProductManagerAgent,
    TechLeadAgent,
)
from factory.llm.base import LLMClient
from factory.orchestrator.state import TaskStep
from factory.schemas.common import AgentRole

DESIGN_REVIEW_GATE = "design_review"

BUILD_NEW_STEPS: list[TaskStep] = [
    TaskStep(
        agent_role=AgentRole.PRODUCT_MANAGER,
        title="Write the Product Requirements Document",
        description="Produce docs/prd.md from the user's request.",
    ),
    TaskStep(
        agent_role=AgentRole.ARCHITECT,
        title="Design the architecture",
        description="Produce docs/architecture.md from the PRD.",
        gate_after=DESIGN_REVIEW_GATE,
    ),
    TaskStep(
        agent_role=AgentRole.TECH_LEAD,
        title="Plan the engineering tasks",
        description="Produce docs/tasks.md from the approved PRD and architecture.",
    ),
    TaskStep(
        agent_role=AgentRole.BACKEND,
        title="Implement the backend",
        description="Write the backend source files, tests and README into the workspace.",
    ),
]


def build_registry(llm: LLMClient) -> AgentRegistry:
    """All agents used by the build-from-scratch pipeline, sharing one LLM client."""
    return AgentRegistry(
        [
            ProductManagerAgent(llm),
            ArchitectAgent(llm),
            TechLeadAgent(llm),
            BackendAgent(llm),
            CodeAnalystAgent(llm),
        ]
    )
