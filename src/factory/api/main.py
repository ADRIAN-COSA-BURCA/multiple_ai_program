"""FastAPI application entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from factory import __version__
from factory.api.routers import health, runs
from factory.config import get_settings
from factory.db.session import get_engine


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logging.basicConfig(level=get_settings().log_level)
    yield
    await get_engine().dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="Personal AI Software Factory", version=__version__, lifespan=lifespan)
    app.include_router(health.router)
    app.include_router(runs.router)
    return app


app = create_app()
