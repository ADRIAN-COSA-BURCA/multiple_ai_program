"""Ingestion pipeline: Scan -> Code Analyst -> [gap_review] -> Tech Lead -> Security."""

from factory.orchestrator.state import TaskStep
from factory.schemas.common import AgentRole

GAP_REVIEW_GATE = "gap_review"

INGEST_EXISTING_STEPS: list[TaskStep] = [
    TaskStep(
        agent_role=AgentRole.CODE_ANALYST,
        title="Analyze codebase and identify gaps",
        description="Compare docs/repo_map.md to the goal and write docs/gap_analysis.md.",
        gate_after=GAP_REVIEW_GATE,
    ),
    TaskStep(
        agent_role=AgentRole.TECH_LEAD,
        title="Plan refactoring and improvement tasks",
        description="Produce docs/tasks.md from the approved gap analysis and repository map.",
    ),
    TaskStep(
        agent_role=AgentRole.SECURITY,
        title="Run security review",
        description="Audit ingested source files and write docs/security_review.md.",
    ),
]
