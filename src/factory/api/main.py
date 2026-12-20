"""FastAPI application entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from factory import __version__
from factory.api.routers import (
    agents,
    auth,
    databases,
    docker_env,
    fullstack,
    health,
    inspect,
    programmes,
    runs,
    vault,
)
from factory.auth import bootstrap_admin_if_configured
from factory.config import get_settings
from factory.db.session import get_engine, get_sessionmaker
from factory.orchestrator import recover_interrupted_runs

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logging.basicConfig(level=get_settings().log_level)
    try:
        async with get_sessionmaker()() as session:
            recovered = await recover_interrupted_runs(session)
            if recovered:
                logger.warning("Recovered %d interrupted run(s) left in 'running' state", recovered)
            await bootstrap_admin_if_configured(session, get_settings())
    except Exception as exc:
        logger.debug("Startup recovery skipped (DB may not be initialized yet): %s", exc)
    yield
    await get_engine().dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="Personal AI Software Factory", version=__version__, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(agents.router)
    app.include_router(docker_env.router)
    app.include_router(inspect.router)
    app.include_router(runs.router)
    app.include_router(programmes.router)
    app.include_router(vault.router)
    app.include_router(databases.router)
    app.include_router(fullstack.router)
    return app


app = create_app()
