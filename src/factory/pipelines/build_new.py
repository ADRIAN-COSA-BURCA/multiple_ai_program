"""Build-from-scratch pipeline: PM -> Architect -> [gate] -> Tech Lead -> Backend -> QA -> Sec."""

from factory.agents import (
    AgentRegistry,
    ArchitectAgent,
    BackendAgent,
    CodeAnalystAgent,
    ProductManagerAgent,
    QAVerifierAgent,
    SecurityReviewerAgent,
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
    TaskStep(
        agent_role=AgentRole.QA,
        title="Run tests and self-heal failures",
        description="Run pytest in isolation, repair failures, and write docs/test_report.md.",
    ),
    TaskStep(
        agent_role=AgentRole.SECURITY,
        title="Run security review",
        description="Audit generated source files and write docs/security_review.md.",
    ),
]


def build_registry(llm: LLMClient) -> AgentRegistry:
    """All agents used by factory pipelines, sharing one LLM client."""
    backend = BackendAgent(llm)
    return AgentRegistry(
        [
            ProductManagerAgent(llm),
            ArchitectAgent(llm),
            TechLeadAgent(llm),
            backend,
            CodeAnalystAgent(llm),
            QAVerifierAgent(llm, backend),
            SecurityReviewerAgent(llm),
        ]
    )
