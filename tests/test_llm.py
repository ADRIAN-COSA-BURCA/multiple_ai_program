import json
from decimal import Decimal

import httpx
import pytest
from pydantic import BaseModel

from factory.config import Settings
from factory.llm import (
    AnthropicLLMClient,
    FakeLLMClient,
    GeminiLLMClient,
    LLMError,
    LLMMessage,
    OllamaLLMClient,
    OpenAILLMClient,
    create_llm_client,
    estimate_cost_usd,
)


class PlanOutput(BaseModel):
    title: str
    steps: list[str]


async def test_fake_llm_text_and_structured_output():
    llm = FakeLLMClient(
        responses=[
            "hello world",
            {"title": "Todo App", "steps": ["design", "build"]},
        ]
    )

    r1 = await llm.generate([LLMMessage(role="user", content="say hi")])
    assert r1.content == "hello world"
    assert r1.parsed is None
    assert r1.usage.total_tokens == 150

    r2 = await llm.generate(
        [LLMMessage(role="user", content="plan it")],
        response_schema=PlanOutput,
    )
    assert r2.parsed == PlanOutput(title="Todo App", steps=["design", "build"])
    assert len(llm.calls) == 2


async def test_fake_llm_raises_on_invalid_schema_or_empty_queue():
    llm = FakeLLMClient(responses=["{not valid json"])
    with pytest.raises(LLMError):
        await llm.generate([LLMMessage(role="user", content="x")], response_schema=PlanOutput)

    with pytest.raises(LLMError):
        await llm.generate([LLMMessage(role="user", content="y")])


async def test_openai_client_structured_output_and_errors():
    seen_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_payloads.append(json.loads(request.content.decode("utf-8")))
        assert request.headers["authorization"] == "Bearer sk-test"
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '```json\n{"title": "API", "steps": ["s1", "s2"]}\n```'
                        }
                    }
                ],
                "usage": {"prompt_tokens": 200, "completion_tokens": 100},
            },
        )

    client = OpenAILLMClient(
        api_key="sk-test",
        model="gpt-4o-mini",
        transport=httpx.MockTransport(handler),
    )
    resp = await client.generate(
        [
            LLMMessage(role="system", content="Be concise."),
            LLMMessage(role="user", content="Plan an API"),
        ],
        response_schema=PlanOutput,
    )
    assert resp.provider == "openai"
    assert resp.parsed == PlanOutput(title="API", steps=["s1", "s2"])
    assert resp.usage.prompt_tokens == 200
    assert resp.usage.completion_tokens == 100
    assert seen_payloads[0]["response_format"]["type"] == "json_schema"


async def test_anthropic_client_structured_tool_output():
    seen_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_payloads.append(json.loads(request.content.decode("utf-8")))
        assert request.headers["x-api-key"] == "sk-ant-test"
        return httpx.Response(
            200,
            json={
                "content": [
                    {
                        "type": "tool_use",
                        "id": "toolu_1",
                        "name": "emit_structured_output",
                        "input": {"title": "Claude Plan", "steps": ["step1"]},
                    }
                ],
                "usage": {"input_tokens": 150, "output_tokens": 80},
            },
        )

    client = AnthropicLLMClient(
        api_key="sk-ant-test",
        model="claude-sonnet-4-5",
        transport=httpx.MockTransport(handler),
    )
    resp = await client.generate(
        [
            LLMMessage(role="system", content="System rule"),
            LLMMessage(role="user", content="Plan it"),
        ],
        response_schema=PlanOutput,
    )
    assert resp.provider == "anthropic"
    assert resp.parsed == PlanOutput(title="Claude Plan", steps=["step1"])
    assert resp.usage.prompt_tokens == 150
    assert resp.usage.completion_tokens == 80
    assert seen_payloads[0]["system"] == "System rule"
    assert seen_payloads[0]["tool_choice"] == {"type": "tool", "name": "emit_structured_output"}


async def test_ollama_client_structured_output_and_error_handling():
    seen_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_payloads.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(
            200,
            json={
                "message": {"content": '{"title": "Local Plan", "steps": ["local1"]}'},
                "prompt_eval_count": 90,
                "eval_count": 45,
            },
        )

    client = OllamaLLMClient(
        model="qwen2.5-coder:7b",
        base_url="http://localhost:11434",
        transport=httpx.MockTransport(handler),
    )
    resp = await client.generate(
        [LLMMessage(role="user", content="Plan locally")],
        response_schema=PlanOutput,
    )
    assert resp.provider == "ollama"
    assert resp.parsed == PlanOutput(title="Local Plan", steps=["local1"])
    assert resp.usage.prompt_tokens == 90
    assert resp.usage.completion_tokens == 45
    assert resp.usage.estimated_cost_usd == Decimal("0.000000")
    assert "properties" in seen_payloads[0]["format"]

    def bad_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="model not found")

    bad_client = OllamaLLMClient(transport=httpx.MockTransport(bad_handler))
    with pytest.raises(LLMError, match="HTTP 500"):
        await bad_client.generate([LLMMessage(role="user", content="hi")])


def test_pricing_and_factory():
    cost = estimate_cost_usd("gemini-3.5-flash-lite", 1_000_000, 500_000)
    assert cost == Decimal("1.550000")
    assert estimate_cost_usd("unknown-model", 1000, 1000) == Decimal("0.000000")
    # The "models/" prefix Gemini accepts must not silently zero the cost.
    assert estimate_cost_usd("models/gemini-3.5-flash-lite", 1_000_000, 500_000) == cost

    fake = create_llm_client(Settings(llm_provider="fake"))
    assert isinstance(fake, FakeLLMClient)

    gemini = create_llm_client(Settings(llm_provider="gemini", gemini_api_key="test-key"))
    assert isinstance(gemini, GeminiLLMClient)
    assert gemini.model == "gemini-3.8-flash"

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        create_llm_client(Settings(llm_provider="gemini", gemini_api_key=""))

    openai_client = create_llm_client(Settings(llm_provider="openai", openai_api_key="sk-test"))
    assert isinstance(openai_client, OpenAILLMClient)
    assert openai_client.model == "gpt-4o-mini"
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        create_llm_client(Settings(llm_provider="openai", openai_api_key=""))

    anthropic_client = create_llm_client(
        Settings(llm_provider="anthropic", anthropic_api_key="sk-ant-test")
    )
    assert isinstance(anthropic_client, AnthropicLLMClient)
    assert anthropic_client.model == "claude-sonnet-4-5"
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        create_llm_client(Settings(llm_provider="anthropic", anthropic_api_key=""))

    ollama_client = create_llm_client(Settings(llm_provider="ollama"))
    assert isinstance(ollama_client, OllamaLLMClient)
    assert ollama_client.model == "qwen2.5-coder:7b"

    assert estimate_cost_usd("gpt-4o-mini", 1_000_000, 1_000_000) == Decimal("0.750000")
    assert estimate_cost_usd("claude-sonnet-4-5", 1_000_000, 1_000_000) == Decimal("18.000000")


async def test_offline_demo_client_answers_every_pipeline_schema():
    from factory.agents.architect import ArchitectureOutput
    from factory.agents.auth import AuthOutput
    from factory.agents.backend import BackendOutput
    from factory.agents.code_analyst import GapAnalysisOutput
    from factory.agents.frontend import FrontendOutput
    from factory.agents.product_manager import PRDOutput
    from factory.agents.security import SecurityReviewOutput
    from factory.agents.tech_lead import TaskPlanOutput

    llm = create_llm_client(Settings(llm_provider="fake"))
    for schema in (
        PRDOutput,
        ArchitectureOutput,
        AuthOutput,
        TaskPlanOutput,
        GapAnalysisOutput,
        SecurityReviewOutput,
        FrontendOutput,
        BackendOutput,
    ):
        resp = await llm.generate([LLMMessage(role="user", content="x")], response_schema=schema)
        assert isinstance(resp.parsed, schema)
        assert resp.usage.estimated_cost_usd == Decimal("0")

    # The canned backend code must at least be valid Python.
    for file in resp.parsed.files:
        if file.path.endswith(".py"):
            compile(file.content, file.path, "exec")

    with pytest.raises(LLMError):
        await llm.generate([LLMMessage(role="user", content="x")], response_schema=PlanOutput)
