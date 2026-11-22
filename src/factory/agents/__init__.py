"""Core agent framework: BaseAgent, envelopes, and registry."""

from factory.agents.base import AgentContext, AgentResult, ArtifactSpec, BaseAgent
from factory.agents.registry import AgentRegistry

__all__ = [
    "AgentContext",
    "AgentResult",
    "AgentRegistry",
    "ArtifactSpec",
    "BaseAgent",
]
