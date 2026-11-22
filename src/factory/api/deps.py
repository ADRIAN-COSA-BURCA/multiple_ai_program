"""Shared FastAPI dependencies (overridden in tests)."""

from typing import Annotated, Literal

from fastapi import Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.config import Settings, get_settings
from factory.db.session import get_sessionmaker
from factory.llm import LLMClient, create_llm_client


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Session factory for background work that outlives the request."""
    return get_sessionmaker()


def get_llm_client(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[Literal["gemini", "fake"] | None, Query()] = None,
) -> LLMClient:
    effective = settings.model_copy(update={"llm_provider": provider}) if provider else settings
    try:
        return create_llm_client(effective)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LLM is not configured: {exc}. Set GEMINI_API_KEY or LLM_PROVIDER=fake.",
        ) from exc
