"""LLM client abstraction, Gemini provider, and offline fake client."""

from factory.config import Settings
from factory.llm.base import LLMClient, LLMError, LLMMessage, LLMResponse, LLMUsage
from factory.llm.fake import FakeLLMClient
from factory.llm.gemini import GeminiLLMClient
from factory.llm.pricing import estimate_cost_usd


def create_llm_client(settings: Settings) -> LLMClient:
    """Instantiate the configured LLM client."""
    if settings.llm_provider == "fake":
        return FakeLLMClient()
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
    "estimate_cost_usd",
]
