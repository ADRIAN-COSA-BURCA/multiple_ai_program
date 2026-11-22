"""LLM client abstraction, Gemini provider, and offline fake client."""

from decimal import Decimal

from factory.config import Settings
from factory.llm.base import LLMClient, LLMError, LLMMessage, LLMResponse, LLMUsage
from factory.llm.demo import demo_responder
from factory.llm.fake import FakeLLMClient
from factory.llm.gemini import GeminiLLMClient
from factory.llm.pricing import estimate_cost_usd


def create_llm_client(settings: Settings) -> LLMClient:
    """Instantiate the configured LLM client."""
    if settings.llm_provider == "fake":
        # Offline demo mode: canned, schema-valid answers, no network and no cost.
        return FakeLLMClient(fallback=demo_responder, cost_per_call_usd=Decimal("0"))
    if settings.llm_provider == "gemini":
        return GeminiLLMClient(
            api_key=settings.gemini_api_key or "",
            model=settings.gemini_model,
        )
    raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")


__all__ = [
    "FakeLLMClient",
    "GeminiLLMClient",
    "LLMClient",
    "LLMError",
    "LLMMessage",
    "LLMResponse",
    "LLMUsage",
    "create_llm_client",
    "demo_responder",
    "estimate_cost_usd",
]
