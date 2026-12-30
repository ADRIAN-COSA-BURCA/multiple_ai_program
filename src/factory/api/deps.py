"""Shared FastAPI dependencies (overridden in tests) + Phase 4 Auth & RBAC guards."""

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from factory.auth import hash_session_token
from factory.config import Settings, get_settings
from factory.db.models import Run, User, UserSession
from factory.db.session import get_session, get_sessionmaker
from factory.llm import LLMClient, create_llm_client


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Session factory for background work that outlives the request."""
    return get_sessionmaker()


def _is_expired(expires_at: datetime) -> bool:
    now = datetime.now(UTC)
    if expires_at.tzinfo is None:
        return expires_at.replace(tzinfo=UTC) <= now
    return expires_at <= now


async def _resolve_user_from_cookie(
    request: Request,
    session: AsyncSession,
    settings: Settings,
) -> User | None:
    raw_token = request.cookies.get(settings.auth_session_cookie_name)
    if not raw_token:
        return None
    token_hash = hash_session_token(raw_token)
    stmt = (
        select(UserSession, User)
        .join(User, User.id == UserSession.user_id)
        .where(UserSession.token_hash == token_hash, UserSession.revoked_at.is_(None))
    )
    row = (await session.execute(stmt)).first()
    if row is None:
        return None
    user_session, user = row
    if _is_expired(user_session.expires_at) or not user.is_active:
        return None
    return user


async def get_optional_current_user(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User | None:
    """Resolve authenticated user if cookie is valid; never raises 401."""
    if not settings.auth_enabled:
        return None
    return await _resolve_user_from_cookie(request, session, settings)


async def get_current_user(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User | None:
    """Enforce authentication when AUTH_ENABLED=true; returns None in local single-operator mode."""
    if not settings.auth_enabled:
        return None
    user = await _resolve_user_from_cookie(request, session, settings)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in.",
        )
    return user


async def require_admin(
    user: Annotated[User | None, Depends(get_current_user)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User | None:
    """Enforce admin role when AUTH_ENABLED=true; returns None in local single-operator mode."""
    if not settings.auth_enabled:
        return None
    if user is None or user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required.",
        )
    return user


def assert_run_access(run: Run, user: User | None) -> None:
    """Enforce per-user run ownership when AUTH_ENABLED=true (admins access all runs)."""
    if user is None or user.role == "admin":
        return
    if run.owner_user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this project run.",
        )


def get_llm_client(
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[
        Literal["gemini", "openai", "anthropic", "ollama", "openrouter", "fake"] | None,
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
        elif active_provider == "openrouter":
            updates["openrouter_api_key"] = key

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
        elif active_provider == "openrouter":
            updates["openrouter_model"] = model

    base_url = (x_llm_base_url or "").strip()
    if base_url:
        if active_provider == "openai":
            updates["openai_base_url"] = base_url
        elif active_provider == "anthropic":
            updates["anthropic_base_url"] = base_url
        elif active_provider == "ollama":
            updates["ollama_base_url"] = base_url
        elif active_provider == "openrouter":
            updates["openrouter_base_url"] = base_url

    effective = settings.model_copy(update=updates) if updates else settings
    try:
        return create_llm_client(effective)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"LLM is not configured: {exc}. Set the key in the UI, .env, or use fake.",
        ) from exc
