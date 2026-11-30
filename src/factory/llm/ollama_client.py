"""Local Ollama LLM client using httpx (/api/chat)."""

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

T = TypeVar("T", bound=BaseModel)


class OllamaLLMClient(LLMClient):
    provider = "ollama"

    def __init__(
        self,
        model: str = "qwen2.5-coder:7b",
        *,
        base_url: str = "http://host.docker.internal:11434",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not base_url.strip():
            raise ValueError("OLLAMA_BASE_URL is required when LLM_PROVIDER=ollama")
        self.model = model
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
            msg_dict: dict[str, Any] = {"role": m.role, "content": m.content}
            if m.images:
                img_b64_list: list[str] = []
                for img in m.images:
                    raw_b64 = img.data_base64.strip()
                    if raw_b64.startswith("data:") and "," in raw_b64:
                        raw_b64 = raw_b64.split(",", 1)[1]
                    img_b64_list.append(raw_b64)
                msg_dict["images"] = img_b64_list
            payload_messages.append(msg_dict)
        options: dict[str, Any] = {"temperature": temperature, "num_ctx": 16384}
        if max_tokens is not None:
            options["num_predict"] = max_tokens

        body: dict[str, Any] = {
            "model": self.model,
            "messages": payload_messages,
            "stream": False,
            "options": options,
        }
        if response_schema is not None:
            body["format"] = sanitize_json_schema(
                response_schema, inline_refs=True, strip_constraints=True
            )

        try:
            async with httpx.AsyncClient(timeout=180.0, transport=self._transport) as client:
                resp = await client.post(
                    f"{self._base_url}/api/chat",
                    json=body,
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"Ollama API request failed ({self._base_url}): {exc}") from exc

        if resp.status_code != 200:
            raise LLMError(f"Ollama API returned HTTP {resp.status_code}: {resp.text[:400]}")

        try:
            data = resp.json()
            text = (data.get("message") or {}).get("content") or ""
        except (ValueError, TypeError) as exc:
            raise LLMError(f"Ollama API returned unexpected payload: {exc}") from exc

        if data.get("done_reason") == "length":
            raise LLMError(
                f"Ollama ({self.model}) output was truncated (done_reason='length'). "
                "Retry or reduce output size."
            )

        prompt_tokens = int(data.get("prompt_eval_count", 0) or 0)
        completion_tokens = int(data.get("eval_count", 0) or 0)
        usage = LLMUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

        parsed: T | None = None
        if response_schema is not None:
            try:
                parsed = response_schema.model_validate_json(strip_json_fences(text))
                text = json.dumps(parsed.model_dump(mode="json"))
            except ValidationError as exc:
                raise LLMError(
                    f"Ollama response failed schema validation ({response_schema.__name__}): {exc}"
                ) from exc

        return LLMResponse[T](
            content=text,
            parsed=parsed,
            usage=usage,
            model=self.model,
            provider=self.provider,
        )
