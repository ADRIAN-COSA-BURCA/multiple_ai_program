"""Task (one unit of agent work inside a run) schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field, model_validator

from factory.schemas.common import AgentRole, FactoryModel, ReadModel, TaskStatus


class TaskCreate(FactoryModel):
    run_id: UUID
    agent_role: AgentRole
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=20_000)
    sequence: int = Field(default=0, ge=0)
    depends_on: list[UUID] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_dependencies(self) -> "TaskCreate":
        if len(set(self.depends_on)) != len(self.depends_on):
            raise ValueError("depends_on contains duplicate task ids")
        return self


class TaskRead(ReadModel):
    run_id: UUID
    agent_role: AgentRole
    title: str
    description: str
    sequence: int
    status: TaskStatus
    depends_on: list[UUID]
    result_summary: str | None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: Decimal = Decimal("0.000000")
    started_at: datetime | None
    finished_at: datetime | None
    updated_at: datetime
