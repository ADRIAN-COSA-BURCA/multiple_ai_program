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

from factory.api.main import create_app
from factory.db import models  # noqa: F401
from factory.db.base import Base
from factory.db.session import get_engine, get_session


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


async def _client_for(engine: AsyncEngine) -> AsyncClient:
    app = create_app()
    maker = async_sessionmaker(engine, expire_on_commit=False)

    async def _override_session() -> AsyncIterator[AsyncSession]:
        async with maker() as session:
            yield session

    app.dependency_overrides[get_engine] = lambda: engine
    app.dependency_overrides[get_session] = _override_session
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
