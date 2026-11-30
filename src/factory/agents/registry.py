"""Registry mapping AgentRole values to concrete BaseAgent instances."""

from factory.agents.base import BaseAgent
from factory.schemas.common import AgentRole


class AgentRegistry:
    def __init__(self, agents: list[BaseAgent] | None = None) -> None:
        self._agents: dict[AgentRole, BaseAgent] = {}
        for agent in agents or []:
            self.register(agent)

    def register(self, agent: BaseAgent, *, replace: bool = False) -> None:
        if not replace and agent.role in self._agents:
            raise ValueError(f"Agent role '{agent.role.value}' is already registered")
        self._agents[agent.role] = agent

    def get(self, role: AgentRole) -> BaseAgent:
        if role not in self._agents:
            raise KeyError(f"No agent registered for role '{role.value}'")
        return self._agents[role]

    def roles(self) -> list[AgentRole]:
        return list(self._agents.keys())
