"""Google Gemini LLM client built on the official google-genai SDK."""

import base64
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from factory.llm.base import LLMClient, LLMError, LLMMessage, LLMResponse, LLMUsage
from factory.llm.pricing import estimate_cost_usd

T = TypeVar("T", bound=BaseModel)


class GeminiLLMClient(LLMClient):
    provider = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-3.8-flash") -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")
        self.model = model
        self._client = genai.Client(api_key=api_key)

    async def generate(
        self,
        messages: list[LLMMessage],
        *,
        response_schema: type[T] | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> LLMResponse[T]:
        system_parts = [m.content for m in messages if m.role == "system"]
        contents: list[types.Content] = []
        for m in messages:
            if m.role == "system":
                continue
            parts: list[types.Part] = [types.Part.from_text(text=m.content)]
            for img in m.images:
                raw_b64 = img.data_base64.split(",", 1)[-1].strip()
                parts.append(
                    types.Part.from_bytes(
                        data=base64.b64decode(raw_b64),
                        mime_type=img.mime_type or "image/png",
                    )
                )
            contents.append(
                types.Content(
                    role="model" if m.role == "assistant" else "user",
                    parts=parts,
                )
            )

        config_kwargs: dict = {
            "temperature": temperature,
            # Default to a generous output budget so thinking tokens + multi-page
            # static HTML outputs never hit an 8192-token truncation ceiling.
            "max_output_tokens": max_tokens if max_tokens is not None else 32768,
        }
        if system_parts:
            config_kwargs["system_instruction"] = "\n\n".join(system_parts)
        if response_schema is not None:
            config_kwargs["response_mime_type"] = "application/json"
            config_kwargs["response_schema"] = response_schema

        try:
            raw = await self._client.aio.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(**config_kwargs),
            )
        except Exception as exc:
            raise LLMError(f"Gemini API call failed: {exc}") from exc

        candidates = getattr(raw, "candidates", None) or []
        if candidates:
            finish_reason = str(getattr(candidates[0], "finish_reason", "") or "").upper()
            if "MAX_TOKENS" in finish_reason:
                raise LLMError(
                    f"Gemini response was truncated (finish_reason={finish_reason}). "
                    "Retry or reduce output size."
                )

        try:
            text = raw.text or ""
        except Exception as exc:
            raise LLMError(f"Gemini response had no readable text (blocked or empty): {exc}") from exc
        usage_meta = getattr(raw, "usage_metadata", None)
        prompt_tokens = int(getattr(usage_meta, "prompt_token_count", 0) or 0)
        # Thinking tokens are billed as output, so count them with the completion.
        completion_tokens = int(getattr(usage_meta, "candidates_token_count", 0) or 0) + int(
            getattr(usage_meta, "thoughts_token_count", 0) or 0
        )
        usage = LLMUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=estimate_cost_usd(self.model, prompt_tokens, completion_tokens),
        )

        parsed: T | None = None
        if response_schema is not None:
            from factory.llm.base import strip_json_fences

            try:
                parsed = response_schema.model_validate_json(strip_json_fences(text))
            except ValidationError as exc:
                raise LLMError(
                    f"Gemini response failed schema validation ({response_schema.__name__}): {exc}"
                ) from exc

        return LLMResponse[T](
            content=text,
            parsed=parsed,
            usage=usage,
            model=self.model,
            provider=self.provider,
        )
