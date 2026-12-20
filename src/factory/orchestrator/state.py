"""State and step definitions for the LangGraph Hub-and-Spoke orchestrator."""

from dataclasses import dataclass
from typing import Literal, TypedDict

from factory.schemas.common import AgentRole


@dataclass(frozen=True, slots=True)
class TaskStep:
    """Declarative specification for one sequential step in a run."""

    agent_role: AgentRole
    title: str
    description: str = ""
    gate_after: str | None = None


NextAction = Literal["spoke", "parallel_spoke", "gate_check", "end"]


class OrchestratorState(TypedDict, total=False):
    run_id: str
    next_action: NextAction
    current_task_id: str | None
    parallel_task_ids: list[str]
    pending_gate_name: str | None
    status: str
    completed_task_ids: list[str]
    handled_feedback_ids: list[str]
    error: str | None
