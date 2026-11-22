"""Deterministic in-memory LLM client for fast, zero-cost tests."""

from collections import deque
from collections.abc import Callable, Iterable
from decimal import Decimal
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from factory.llm.base import LLMClient, LLMError, LLMMessage, LLMResponse, LLMUsage

T = TypeVar("T", bound=BaseModel)
ResponseItem = str | BaseModel | dict[str, Any] | Callable[[list[LLMMessage]], Any]
Fallback = Callable[[list[LLMMessage], type[BaseModel] | None], Any]


class FakeLLMClient(LLMClient):
    """Returns pre-configured responses in order and records every call.

    When the queue is empty, `fallback(messages, response_schema)` supplies the answer
    (used by the offline demo mode); without a fallback an LLMError is raised.
    """

    provider = "fake"

    def __init__(
        self,
        responses: Iterable[ResponseItem] | None = None,
        *,
        model: str = "fake-model",
        prompt_tokens: int = 100,
        completion_tokens: int = 50,
        cost_per_call_usd: Decimal = Decimal("0.000100"),
        fallback: Fallback | None = None,
    ) -> None:
        self.model = model
        self._responses: deque[ResponseItem] = deque(responses or [])
        self._prompt_tokens = prompt_tokens
        self._completion_tokens = completion_tokens
        self._cost_per_call = cost_per_call_usd
        self._fallback = fallback
        self.calls: list[list[LLMMessage]] = []

    def enqueue(self, *items: ResponseItem) -> None:
        self._responses.extend(items)

    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[T] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[T]:
        self.calls.append(list(messages))
        if self._responses:
            item = self._responses.popleft()
            if callable(item):
                item = item(messages)
        elif self._fallback is not None:
            item = self._fallback(messages, response_schema)
        else:
            raise LLMError("FakeLLMClient has no queued responses left")

        parsed: T | None = None
        if response_schema is not None:
            try:
                if isinstance(item, response_schema):
                    parsed = item
                    content = item.model_dump_json()
                elif isinstance(item, BaseModel):
                    parsed = response_schema.model_validate(item.model_dump())
                    content = parsed.model_dump_json()
                elif isinstance(item, dict):
                    parsed = response_schema.model_validate(item)
                    content = parsed.model_dump_json()
                elif isinstance(item, str):
                    parsed = response_schema.model_validate_json(item)
                    content = item
                else:
                    raise LLMError(f"Unsupported fake response type: {type(item).__name__}")
            except ValidationError as exc:
                raise LLMError(
                    f"Fake response failed schema validation ({response_schema.__name__}): {exc}"
                ) from exc
        else:
            content = item.model_dump_json() if isinstance(item, BaseModel) else str(item)

        usage = LLMUsage(
            prompt_tokens=self._prompt_tokens,
            completion_tokens=self._completion_tokens,
            estimated_cost_usd=self._cost_per_call,
        )
        return LLMResponse[T](
            content=content,
            parsed=parsed,
            usage=usage,
            model=self.model,
            provider=self.provider,
        )
