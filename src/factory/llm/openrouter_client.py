"""OpenRouter Chat Completions LLM client (OpenAI-compatible with exact cost & routing)."""

from __future__ import annotations

from typing import Any

import httpx

from factory.llm.openai_client import OpenAILLMClient


class OpenRouterLLMClient(OpenAILLMClient):
    """First-class OpenRouter client supporting 300+ models (DeepSeek, Qwen, Kimi, Free, etc.)."""

    provider = "openrouter"

    def __init__(
        self,
        api_key: str,
        model: str = "deepseek/deepseek-v4.1-flash",
        *,
        base_url: str = "https://openrouter.ai/api/v1",
        site_url: str = "http://localhost:3000",
        app_name: str = "Personal AI Software Factory",
        data_collection: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        extra_headers: dict[str, str] = {}
        if site_url.strip():
            extra_headers["HTTP-Referer"] = site_url.strip()
        if app_name.strip():
            extra_headers["X-Title"] = app_name.strip()

        extra_body: dict[str, Any] = {}
        if data_collection in {"allow", "deny"}:
            extra_body["provider"] = {"data_collection": data_collection}

        super().__init__(
            api_key=api_key,
            model=model,
            base_url=base_url,
            transport=transport,
            extra_headers=extra_headers,
            extra_body=extra_body,
            missing_key_error="OPENROUTER_API_KEY is required when LLM_PROVIDER=openrouter",
        )
