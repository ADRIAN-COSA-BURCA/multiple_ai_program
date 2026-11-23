"""Shared FastAPI dependencies (overridden in tests)."""

from typing import Annotated, Any, Literal

from fastapi import Depends, Header, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.config import Settings, get_settings
from factory.db.session import get_sessionmaker
from factory.llm import LLMClient, create_llm_client


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Session factory for background work that outlives the request."""
    return get_sessionmaker()


def get_llm_client(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[
        Literal["gemini", "openai", "anthropic", "ollama", "fake"] | None,
        Query(),
    ] = None,
    x_llm_api_key: Annotated[str | None, Header()] = None,
    x_llm_model: Annotated[str | None, Header()] = None,
    x_llm_base_url: Annotated[str | None, Header()] = None,
) -> LLMClient:
    """Instantiate the requested LLM client, with optional ephemeral per-request overrides.

    API keys passed via `X-LLM-API-Key` are kept strictly in memory for this invocation,
    falling back to `.env` settings when omitted or blank.
    """
    active_provider = provider or settings.llm_provider
    updates: dict[str, Any] = {}
    if provider:
        updates["llm_provider"] = provider

    key = (x_llm_api_key or "").strip()
    if key:
        if active_provider == "gemini":
            updates["gemini_api_key"] = key
        elif active_provider == "openai":
            updates["openai_api_key"] = key
        elif active_provider == "anthropic":
            updates["anthropic_api_key"] = key

    model = (x_llm_model or "").strip()
    if model:
        if active_provider == "gemini":
            updates["gemini_model"] = model
        elif active_provider == "openai":
            updates["openai_model"] = model
        elif active_provider == "anthropic":
            updates["anthropic_model"] = model
        elif active_provider == "ollama":
            updates["ollama_model"] = model

    base_url = (x_llm_base_url or "").strip()
    if base_url:
        if active_provider == "openai":
            updates["openai_base_url"] = base_url
        elif active_provider == "anthropic":
            updates["anthropic_base_url"] = base_url
        elif active_provider == "ollama":
            updates["ollama_base_url"] = base_url

    effective = settings.model_copy(update=updates) if updates else settings
    try:
        return create_llm_client(effective)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LLM is not configured: {exc}. Set the key in the UI, .env, or use fake.",
        ) from exc
