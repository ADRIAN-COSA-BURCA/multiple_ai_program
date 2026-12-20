"""Core BaseAgent abstraction with structured Pydantic output validation."""

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from factory.llm.base import LLMClient, LLMError, LLMMessage, LLMUsage
from factory.schemas.common import AgentRole, ArtifactType
from factory.tools.agent_tools import (
    TOOL_LOOP_SYSTEM_INSTRUCTIONS,
    AgentToolGateway,
    ToolLoopTurn,
)


class ArtifactSpec(BaseModel):
    """One artifact produced by an agent, ready to be persisted by ArtifactStore."""

    name: str = Field(min_length=1, max_length=200)
    path: str = Field(min_length=1, max_length=500)
    artifact_type: ArtifactType = ArtifactType.MARKDOWN
    content: str


class AgentContext(BaseModel):
    """Input envelope passed to every agent."""

    run_id: str
    task_id: str
    project_name: str
    prompt: str
    task_title: str
    task_description: str = ""
    prior_artifacts: dict[str, str] = Field(default_factory=dict)
    workspace_root: str | None = None
    reviewer_feedback: str | None = None
    extra_specialist_instructions: str | None = None


class AgentResult(BaseModel):
    """Validated output envelope returned by every agent."""

    summary: str
    artifacts: list[ArtifactSpec] = Field(default_factory=list)
    raw_output: dict[str, Any] = Field(default_factory=dict)
    usage: LLMUsage = Field(default_factory=LLMUsage)


class BaseAgent[T: BaseModel](ABC):
    """Abstract base class for all factory agents.

    Each agent executes a single structured LLM call validated against
    `output_schema` (retried once on an LLM error), then converts the parsed
    model into an `AgentResult`.
    """

    role: AgentRole
    system_prompt: str
    output_schema: type[T]
    temperature: float = 0.2
    max_tokens: int | None = None
    max_attempts: int = 2

    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    @abstractmethod
    def build_user_prompt(self, ctx: AgentContext) -> str:
        """Build the user message for this agent from the run/task context."""

    @abstractmethod
    def to_result(self, parsed: T, usage: LLMUsage) -> AgentResult:
        """Map the validated structured LLM output into an AgentResult."""

    def get_system_prompt(self, ctx: AgentContext) -> str:
        """Return the system prompt for ``ctx``; override to inject dynamic specialists."""
        if ctx.extra_specialist_instructions:
            return (
                f"{self.system_prompt}\n\n"
                "--- DYNAMIC SPECIALIST PROFILE STANDARDS ---\n"
                f"{ctx.extra_specialist_instructions.strip()}"
            )
        return self.system_prompt

    async def run(self, ctx: AgentContext) -> AgentResult:
        base_messages = [
            LLMMessage(role="system", content=self.get_system_prompt(ctx)),
            LLMMessage(role="user", content=self.build_user_prompt(ctx)),
        ]
        last_error: Exception | None = None
        for attempt in range(self.max_attempts):
            messages = list(base_messages)
            if attempt > 0 and last_error is not None:
                messages.append(
                    LLMMessage(
                        role="user",
                        content=(
                            "Your previous attempt failed validation with this error:\n"
                            f"{last_error}\n"
                            "Fix this exact issue and return a complete, valid structured response."
                        ),
                    )
                )
            try:
                response = await self._llm.generate(
                    messages,
                    response_schema=self.output_schema,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
            except LLMError as exc:  # transient API error or invalid structured output
                last_error = exc
                continue
            if response.parsed is None:
                last_error = LLMError(
                    f"Agent {self.role.value} received no parsed output for "
                    f"{self.output_schema.__name__}"
                )
                continue
            try:
                return self.to_result(response.parsed, response.usage)
            except ValueError as exc:
                last_error = exc
                continue
        raise last_error or LLMError(f"Agent {self.role.value} produced no result")

    async def run_with_tools(
        self,
        ctx: AgentContext,
        gateway: AgentToolGateway,
        *,
        max_turns: int = 8,
    ) -> AgentResult:
        """Execute a bounded multi-turn read/search/patch loop through `AgentToolGateway`.

        Provider-agnostic: uses structured `ToolLoopTurn` Pydantic responses across all
        supported LLM providers and enforces a hard `max_turns` budget.
        """
        bounded_turns = max(1, min(max_turns, 20))
        system_content = f"{self.get_system_prompt(ctx)}\n\n{TOOL_LOOP_SYSTEM_INSTRUCTIONS}"
        messages: list[LLMMessage] = [
            LLMMessage(role="system", content=system_content),
            LLMMessage(role="user", content=self.build_user_prompt(ctx)),
        ]

        total_prompt = 0
        total_completion = 0
        total_cost = Decimal("0.000000")
        final_summary = ""
        turns_used = 0
        terminated_by_budget = True

        for turn_idx in range(1, bounded_turns + 1):
            turns_used = turn_idx
            response = await self._llm.generate(
                messages,
                response_schema=ToolLoopTurn,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            total_prompt += response.usage.prompt_tokens
            total_completion += response.usage.completion_tokens
            total_cost += response.usage.estimated_cost_usd

            parsed = response.parsed
            if not isinstance(parsed, ToolLoopTurn):
                raise LLMError(
                    f"Agent {self.role.value} received invalid ToolLoopTurn on turn {turn_idx}"
                )

            if parsed.action == "final_answer":
                final_summary = parsed.summary.strip() or (
                    f"Completed in {turn_idx} turn(s) with "
                    f"{len(gateway.modified_files)} file(s) modified."
                )
                terminated_by_budget = False
                break

            tool_res = gateway.execute_turn(turn_idx, parsed)
            messages.append(
                LLMMessage(
                    role="assistant",
                    content=(
                        f"Called {parsed.tool_name} "
                        f"(path={parsed.path or parsed.prefix or ''})"
                    ),
                )
            )
            obs = (
                f"TOOL RESULT ({tool_res.tool_name}, ok={tool_res.ok}):\n"
                f"{tool_res.output if tool_res.ok else f'ERROR: {tool_res.error}'}"
            )
            if turn_idx == bounded_turns - 1:
                obs += "\n\nNOTICE: Next turn is your FINAL turn. Return action='final_answer'."
            messages.append(LLMMessage(role="user", content=obs))

        if terminated_by_budget and not final_summary:
            final_summary = (
                f"Stopped at max_turns={bounded_turns} budget with "
                f"{len(gateway.modified_files)} file(s) modified."
            )

        artifacts = [
            ArtifactSpec(
                name=path,
                path=path,
                artifact_type=ArtifactType.CODE,
                content=content,
            )
            for path, content in gateway.modified_files.items()
        ]
        return AgentResult(
            summary=final_summary,
            artifacts=artifacts,
            raw_output={
                "turns_used": turns_used,
                "max_turns": bounded_turns,
                "terminated_by_budget": terminated_by_budget,
                "modified_files": sorted(gateway.modified_files.keys()),
                "tool_audit": [e.model_dump() for e in gateway.audit_log],
            },
            usage=LLMUsage(
                prompt_tokens=total_prompt,
                completion_tokens=total_completion,
                estimated_cost_usd=total_cost,
            ),
        )
