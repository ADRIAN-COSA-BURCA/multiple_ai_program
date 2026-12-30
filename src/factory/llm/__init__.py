"""LLM client abstraction, Gemini/OpenAI/Anthropic/Ollama providers, and offline fake client."""

from decimal import Decimal

from factory.config import Settings
from factory.llm.anthropic_client import AnthropicLLMClient
from factory.llm.base import LLMClient, LLMError, LLMMessage, LLMResponse, LLMUsage
from factory.llm.demo import demo_responder
from factory.llm.fake import FakeLLMClient
from factory.llm.gemini import GeminiLLMClient
from factory.llm.ollama_client import OllamaLLMClient
from factory.llm.openai_client import OpenAILLMClient
from factory.llm.openrouter_client import OpenRouterLLMClient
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
    if settings.llm_provider == "openai":
        return OpenAILLMClient(
            api_key=settings.openai_api_key or "",
            model=settings.openai_model,
            base_url=settings.openai_base_url,
        )
    if settings.llm_provider == "anthropic":
        return AnthropicLLMClient(
            api_key=settings.anthropic_api_key or "",
            model=settings.anthropic_model,
            base_url=settings.anthropic_base_url,
        )
    if settings.llm_provider == "ollama":
        return OllamaLLMClient(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
        )
    if settings.llm_provider == "openrouter":
        return OpenRouterLLMClient(
            api_key=settings.openrouter_api_key or "",
            model=settings.openrouter_model,
            base_url=settings.openrouter_base_url,
            site_url=settings.openrouter_site_url,
            app_name=settings.openrouter_app_name,
            data_collection=settings.openrouter_data_collection,
        )
    raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")


__all__ = [
    "AnthropicLLMClient",
    "FakeLLMClient",
    "GeminiLLMClient",
    "LLMClient",
    "LLMError",
    "LLMMessage",
    "LLMResponse",
    "LLMUsage",
    "OllamaLLMClient",
    "OpenAILLMClient",
    "OpenRouterLLMClient",
    "create_llm_client",
    "demo_responder",
    "estimate_cost_usd",
]
