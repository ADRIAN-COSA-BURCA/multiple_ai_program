"""OpenAI Chat Completions LLM client using httpx."""

from __future__ import annotations

import json
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from factory.llm.base import (
    LLMClient,
    LLMError,
    LLMMessage,
    LLMResponse,
    LLMUsage,
    sanitize_json_schema,
    strip_json_fences,
)
from factory.llm.pricing import estimate_cost_usd

T = TypeVar("T", bound=BaseModel)


def strip_json_fences(text: str) -> str:
    """Strip optional ```json ... ``` markdown fences around JSON responses."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


class OpenAILLMClient(LLMClient):
    provider = "openai"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        *,
        base_url: str = "https://api.openai.com/v1",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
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
        payload_messages: list[dict[str, Any]] = []
        for m in messages:
            if m.images:
                content_parts: list[dict[str, Any]] = [{"type": "text", "text": m.content}]
                for img in m.images:
                    raw_b64 = img.data_base64.split(",", 1)[-1].strip()
                    mime = img.mime_type or "image/png"
                    content_parts.append(
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{raw_b64}"},
                        }
                    )
                payload_messages.append({"role": m.role, "content": content_parts})
            else:
                payload_messages.append({"role": m.role, "content": m.content})
        model_low = self.model.lower()
        is_reasoning = model_low.startswith(("o1", "o3", "o4-", "gpt-5"))
        body: dict[str, Any] = {
            "model": self.model,
            "messages": payload_messages,
        }
        if not is_reasoning:
            body["temperature"] = temperature
        if max_tokens is not None:
            if "gpt-4o" in model_low:
                clamped_tokens = min(max_tokens, 16384)
            else:
                clamped_tokens = max_tokens
            if is_reasoning:
                body["max_completion_tokens"] = clamped_tokens
            else:
                body["max_tokens"] = clamped_tokens
        if response_schema is not None:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": response_schema.__name__,
                    "strict": False,
                    "schema": sanitize_json_schema(response_schema, inline_refs=True),
                },
            }

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=180.0, transport=self._transport) as client:
                resp = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=body,
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"OpenAI API request failed: {exc}") from exc

        if resp.status_code != 200:
            raise LLMError(f"OpenAI API returned HTTP {resp.status_code}: {resp.text[:400]}")

        try:
            data = resp.json()
            choice = data["choices"][0]
            msg = choice["message"]
            refusal = msg.get("refusal")
            text = msg.get("content") or ""
            finish_reason = choice.get("finish_reason")
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"OpenAI API returned unexpected payload: {exc}") from exc

        if refusal:
            raise LLMError(f"OpenAI ({self.model}) refused the request: {refusal}")

        if finish_reason == "length":
            raise LLMError(
                f"OpenAI ({self.model}) output was truncated at its max token limit "
                f"(finish_reason='length', {len(text)} chars). Try model 'gpt-4.1' (32K output) "
                "or retry so the agent produces more concise HTML."
            )

        usage_raw = data.get("usage") or {}
        prompt_tokens = int(usage_raw.get("prompt_tokens", 0) or 0)
        completion_tokens = int(usage_raw.get("completion_tokens", 0) or 0)
        usage = LLMUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=estimate_cost_usd(self.model, prompt_tokens, completion_tokens),
        )

        parsed: T | None = None
        if response_schema is not None:
            try:
                parsed = response_schema.model_validate_json(strip_json_fences(text))
                text = json.dumps(parsed.model_dump(mode="json"))
            except ValidationError as exc:
                raise LLMError(
                    f"OpenAI response failed schema validation ({response_schema.__name__}): {exc}"
                ) from exc

        return LLMResponse[T](
            content=text,
            parsed=parsed,
            usage=usage,
            model=self.model,
            provider=self.provider,
        )
