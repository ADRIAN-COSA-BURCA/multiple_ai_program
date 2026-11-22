"""Shared fixtures. Tests use SQLite so they run without MySQL."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from factory.api.main import create_app
from factory.db.session import get_engine


@pytest.fixture
async def sqlite_engine(tmp_path: Path) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    yield engine
    await engine.dispose()


async def _client_for(engine: AsyncEngine) -> AsyncClient:
    app = create_app()
    app.dependency_overrides[get_engine] = lambda: engine
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def client(sqlite_engine: AsyncEngine) -> AsyncIterator[AsyncClient]:
    async with await _client_for(sqlite_engine) as c:
        yield c


@pytest.fixture
async def broken_client() -> AsyncIterator[AsyncClient]:
    # Nothing listens on port 1, so the DB ping fails fast.
    engine = create_async_engine(
        "mysql+aiomysql://nobody:nothing@127.0.0.1:1/none", connect_args={"connect_timeout": 1}
    )
    async with await _client_for(engine) as c:
        yield c
    await engine.dispose()
