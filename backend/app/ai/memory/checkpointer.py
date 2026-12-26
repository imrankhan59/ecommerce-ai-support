import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from backend.app.core.config import get_settings


logger = logging.getLogger(__name__)


@asynccontextmanager
async def create_checkpointer() -> AsyncIterator[AsyncPostgresSaver]:
    settings = get_settings()

    async with AsyncConnectionPool(
        kwargs={
            "dbname": settings.postgres_db,
            "user": settings.postgres_user,
            "password": settings.postgres_password.get_secret_value(),
            "host": settings.postgres_host,
            "port": settings.postgres_port,
            "connect_timeout": settings.db_connect_timeout,
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
        },
        min_size=settings.checkpoint_pool_min_size,
        max_size=settings.checkpoint_pool_max_size,
        timeout=settings.checkpoint_pool_timeout,
        open=False,
    ) as pool:
        await pool.wait(
            timeout=settings.checkpoint_pool_timeout
        )

        checkpointer = AsyncPostgresSaver(pool)

        logger.info("Checkpoint connection pool initialized")

        try:
            yield checkpointer
        finally:
            logger.info("Closing checkpoint connection pool")