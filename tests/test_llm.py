from decimal import Decimal

import pytest
from pydantic import BaseModel

from factory.config import Settings
from factory.llm import (
    FakeLLMClient,
    GeminiLLMClient,
    LLMError,
    LLMMessage,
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


async def test_offline_demo_client_answers_every_pipeline_schema():
    from factory.agents.architect import ArchitectureOutput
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
