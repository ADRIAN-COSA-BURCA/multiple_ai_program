"""Anthropic Messages API LLM client using httpx."""

from __future__ import annotations

import json
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from factory.llm.base import LLMClient, LLMError, LLMMessage, LLMResponse, LLMUsage
from factory.llm.pricing import estimate_cost_usd

T = TypeVar("T", bound=BaseModel)


class AnthropicLLMClient(LLMClient):
    provider = "anthropic"

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-5",
        *,
        base_url: str = "https://api.anthropic.com",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic")
        self.model = model
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._transport = transport

    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[T] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[T]:
        system_parts = [m.content for m in messages if m.role == "system"]
        chat_messages = [
            {"role": m.role, "content": m.content}
            for m in messages
            if m.role != "system"
        ]
        if not chat_messages:
            chat_messages = [{"role": "user", "content": "Proceed."}]

        body: dict[str, Any] = {
            "model": self.model,
            "messages": chat_messages,
            "max_tokens": max_tokens or 4096,
            "temperature": temperature,
        }
        if system_parts:
            body["system"] = "\n\n".join(system_parts)

        if response_schema is not None:
            tool_name = "emit_structured_output"
            body["tools"] = [
                {
                    "name": tool_name,
                    "description": f"Return structured output matching {response_schema.__name__}.",
                    "input_schema": response_schema.model_json_schema(),
                }
            ]
            body["tool_choice"] = {"type": "tool", "name": tool_name}

        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=120.0, transport=self._transport) as client:
                resp = await client.post(
                    f"{self._base_url}/v1/messages",
                    headers=headers,
                    json=body,
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"Anthropic API request failed: {exc}") from exc

        if resp.status_code != 200:
            raise LLMError(f"Anthropic API returned HTTP {resp.status_code}: {resp.text[:400]}")

        try:
            data = resp.json()
            blocks = data.get("content") or []
        except (ValueError, TypeError) as exc:
            raise LLMError(f"Anthropic API returned unexpected payload: {exc}") from exc

        usage_raw = data.get("usage") or {}
        prompt_tokens = int(usage_raw.get("input_tokens", 0) or 0)
        completion_tokens = int(usage_raw.get("output_tokens", 0) or 0)
        usage = LLMUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=estimate_cost_usd(self.model, prompt_tokens, completion_tokens),
        )

        parsed: T | None = None
        text = ""
        if response_schema is not None:
            tool_block = next((b for b in blocks if b.get("type") == "tool_use"), None)
            if tool_block is None or not isinstance(tool_block.get("input"), dict):
                raise LLMError(
                    f"Anthropic response did not contain a structured tool_use block for "
                    f"{response_schema.__name__}"
                )
            try:
                parsed = response_schema.model_validate(tool_block["input"])
                text = json.dumps(parsed.model_dump(mode="json"))
            except ValidationError as exc:
                raise LLMError(
                    f"Anthropic response failed schema validation "
                    f"({response_schema.__name__}): {exc}"
                ) from exc
        else:
            text_parts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
            text = "\n".join(p for p in text_parts if p)

        return LLMResponse[T](
            content=text,
            parsed=parsed,
            usage=usage,
            model=self.model,
            provider=self.provider,
        )
