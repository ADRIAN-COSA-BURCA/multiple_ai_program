"""Shared fixtures. Tests use SQLite so they run without MySQL."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from factory.api.deps import get_session_factory
from factory.api.main import create_app
from factory.config import Settings, get_settings
from factory.db import models  # noqa: F401
from factory.db.base import Base
from factory.db.session import get_engine, get_session


@pytest.fixture(autouse=True)
def _default_test_runner_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default unit tests to local_disposable runner and auth/adaptive disabled."""
    monkeypatch.setenv("RUNNER_MODE", "local_disposable")
    monkeypatch.setenv("AUTH_ENABLED", "false")
    monkeypatch.setenv("ADAPTIVE_AGENTS_ENABLED", "false")
    monkeypatch.setenv("ADAPTIVE_AGENTS_MODE", "recommend_only")
    monkeypatch.setenv("ADAPTIVE_PARALLEL_EXECUTION_ENABLED", "false")
    monkeypatch.setenv("AGENT_TOOL_LOOP_ENABLED", "false")
    monkeypatch.setenv("PER_TASK_EXECUTION_ENABLED", "false")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
async def sqlite_engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(sqlite_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    maker = async_sessionmaker(sqlite_engine, expire_on_commit=False)
    async with maker() as session:
        yield session


@pytest.fixture
def workspaces_dir(tmp_path: Path) -> Path:
    return tmp_path / "workspaces"


async def _client_for(engine: AsyncEngine, workspaces_dir: Path) -> AsyncClient:
    app = create_app()
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async def _override_session() -> AsyncIterator[AsyncSession]:
        async with maker() as session:
            yield session

    app.dependency_overrides[get_engine] = lambda: engine
    app.dependency_overrides[get_session] = _override_session
    app.dependency_overrides[get_session_factory] = lambda: maker
    # Offline demo LLM and an isolated workspace folder: no network, no real files.
    app.dependency_overrides[get_settings] = lambda: Settings(
        llm_provider="fake",
        workspaces_dir=workspaces_dir,
        runner_mode="local_disposable",
    )
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def client(sqlite_engine: AsyncEngine, workspaces_dir: Path) -> AsyncIterator[AsyncClient]:
    async with await _client_for(sqlite_engine, workspaces_dir) as c:
        yield c


@pytest.fixture
async def broken_client(workspaces_dir: Path) -> AsyncIterator[AsyncClient]:
    # Nothing listens on port 1, so the DB ping fails fast.
    engine = create_async_engine(
        "mysql+aiomysql://nobody:nothing@127.0.0.1:1/none", connect_args={"connect_timeout": 1}
    )
    async with await _client_for(engine, workspaces_dir) as c:
        yield c
    await engine.dispose()
