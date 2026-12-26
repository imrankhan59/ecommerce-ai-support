"""Customer-specific distributed locking using PostgreSQL."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from hashlib import sha256
from uuid import UUID

from psycopg import AsyncConnection

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException


logger = logging.getLogger(__name__)


def get_customer_lock_key(customer_id: UUID) -> int:
    """Generate a stable PostgreSQL advisory lock key."""

    value = f"customer_conversation:{customer_id}"

    digest = sha256(value.encode("utf-8")).digest()

    return int.from_bytes(
        digest[:8],
        byteorder="big",
        signed=True,
    )


@asynccontextmanager
async def acquire_customer_lock(
    customer_id: UUID,
) -> AsyncIterator[None]:
    """Prevent simultaneous conversation operations."""

    settings = get_settings()

    lock_key = get_customer_lock_key(customer_id)

    connection = await AsyncConnection.connect(
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        host=settings.postgres_host,
        port=settings.postgres_port,
        connect_timeout=settings.db_connect_timeout,
        autocommit=True,
    )

    try:
        async with connection.cursor() as cursor:
            await cursor.execute(
                "SELECT pg_try_advisory_lock(%s)",
                (lock_key,),
            )

            result = await cursor.fetchone()

        if result is None or not result[0]:
            logger.info("Customer conversation lock unavailable")

            raise AppException(
                message="Your previous request is still processing.",
                code="CONVERSATION_BUSY",
                status_code=409,
            )

        logger.info("Customer conversation lock acquired")

        yield

    finally:
        # Closing the dedicated connection releases its advisory locks.
        await connection.close()

        logger.info("Customer lock connection closed")