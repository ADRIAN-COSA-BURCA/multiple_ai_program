"""Full-stack pipeline: PM -> Arch -> [gate] -> TechLead -> Backend -> Frontend -> QA -> Sec."""

from factory.agents import (
    AgentRegistry,
    ArchitectAgent,
    AuthAgent,
    BackendAgent,
    CodeAnalystAgent,
    FrontendAgent,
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
        agent_role=AgentRole.AUTH,
        title="Design authentication and security controls",
        description="Produce docs/auth_spec.md and OWASP-compliant auth modules.",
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
        agent_role=AgentRole.FRONTEND,
        title="Implement the frontend",
        description="Write the frontend UI files under frontend/ wired to the backend API.",
    ),
    TaskStep(
        agent_role=AgentRole.QA,
        title="Run tests and self-heal failures",
        description="Run multi-language checks, repair failures, and write docs/test_report.md.",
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
            AuthAgent(llm),
            TechLeadAgent(llm),
            backend,
            FrontendAgent(llm),
            CodeAnalystAgent(llm),
            QAVerifierAgent(llm, backend),
            SecurityReviewerAgent(llm),
        ]
    )
