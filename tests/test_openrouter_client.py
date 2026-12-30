"""Unit tests for the first-class OpenRouter LLM provider."""

from __future__ import annotations

import json
from decimal import Decimal

import httpx
import pytest
from pydantic import BaseModel

from factory.api.deps import get_llm_client
from factory.config import Settings
from factory.llm import LLMMessage, OpenRouterLLMClient, create_llm_client, estimate_cost_usd


class _SampleOut(BaseModel):
    answer: str
    score: int


def test_create_openrouter_client_and_fallback_pricing():
    settings = Settings(
        llm_provider="openrouter",
        openrouter_api_key="sk-or-v1-test-key",
        openrouter_model="deepseek/deepseek-v4.1-flash",
    )
    client = create_llm_client(settings)
    assert isinstance(client, OpenRouterLLMClient)
    assert client.provider == "openrouter"
    assert client.model == "deepseek/deepseek-v4.1-flash"

    assert estimate_cost_usd("deepseek/deepseek-v4.1-flash", 1_000_000, 1_000_000) == Decimal(
        "0.220000"
    )
    assert estimate_cost_usd("openrouter/free", 500_000, 500_000) == Decimal("0.000000")


def test_openrouter_requires_api_key():
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        OpenRouterLLMClient(api_key="")


async def test_openrouter_sends_attribution_headers_zdr_and_reads_exact_cost():
    captured_headers: dict[str, str] = {}
    captured_body: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured_headers.update(dict(request.headers))
        captured_body.update(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '```json\n{"answer": "42", "score": 99}\n```',
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 120,
                    "completion_tokens": 30,
                    "cost": 0.000123,
                },
            },
        )

    client = OpenRouterLLMClient(
        api_key="sk-or-v1-demo",
        model="qwen/qwen3.8-flash-next",
        site_url="http://localhost:3000",
        app_name="Personal AI Software Factory",
        data_collection="deny",
        transport=httpx.MockTransport(handler),
    )

    resp = await client.generate(
        [LLMMessage(role="user", content="What is the answer?")],
        response_schema=_SampleOut,
    )

    assert captured_headers["authorization"] == "Bearer sk-or-v1-demo"
    assert captured_headers["http-referer"] == "http://localhost:3000"
    assert captured_headers["x-title"] == "Personal AI Software Factory"
    assert captured_body["model"] == "qwen/qwen3.8-flash-next"
    assert captured_body["provider"] == {"data_collection": "deny"}
    assert resp.provider == "openrouter"
    assert resp.parsed == _SampleOut(answer="42", score=99)
    assert resp.usage.prompt_tokens == 120
    assert resp.usage.completion_tokens == 30
    assert resp.usage.estimated_cost_usd == Decimal("0.000123")


def test_get_llm_client_dependency_supports_openrouter_overrides():
    base_settings = Settings(llm_provider="gemini", gemini_api_key="fake-gemini")
    client = get_llm_client(
        settings=base_settings,
        provider="openrouter",
        x_llm_api_key="sk-or-v1-ephemeral",
        x_llm_model="openrouter/free",
    )
    assert isinstance(client, OpenRouterLLMClient)
    assert client.model == "openrouter/free"
