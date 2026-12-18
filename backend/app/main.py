import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.app.api.router import api_router
from backend.app.core.config import get_settings
from backend.app.core.exception_handlers import (
    register_exception_handlers,
)
from backend.app.core.logging import configure_logging
from backend.app.db.engine import engine


logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    configure_logging()

    logger.info("Application startup completed")

    try:
        yield

    finally:
        engine.dispose()

        logger.info("Database connection pool disposed")
        logger.info("Application shutdown completed")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    register_exception_handlers(app)

    app.include_router(api_router)

    return app


app = create_app()