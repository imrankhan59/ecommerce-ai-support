"""Integration tests for PostgreSQL customer advisory locks."""

import asyncio
from uuid import uuid4

import pytest
from dotenv import dotenv_values

from backend.app.ai.memory.locking import (
    acquire_customer_lock,
    get_customer_lock_key,
)
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def local_database(monkeypatch):
    """Use only the local development database."""

    local_env = dotenv_values(".env")

    if (
        local_env.get("APP_ENV") != "development"
        or local_env.get("POSTGRES_HOST") != "127.0.0.1"
        or local_env.get("POSTGRES_PORT") != "5433"
        or local_env.get("POSTGRES_DB") != "ecommerce_support"
    ):
        pytest.fail("Locking tests require the local development database.")

    for key in (
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
    ):
        monkeypatch.setenv(key, local_env[key])

    get_settings.cache_clear()

    yield

    get_settings.cache_clear()


def test_customer_lock_key_is_stable():
    customer_id = uuid4()

    assert (
        get_customer_lock_key(customer_id)
        == get_customer_lock_key(customer_id)
    )


@pytest.mark.anyio
async def test_lock_acquisition(local_database):
    customer_id = uuid4()

    async with acquire_customer_lock(customer_id):
        pass


@pytest.mark.anyio
async def test_same_customer_concurrent_request(local_database):
    customer_id = uuid4()

    async with acquire_customer_lock(customer_id):

        with pytest.raises(AppException) as exc:
            async with acquire_customer_lock(customer_id):
                pytest.fail("Second request should not acquire the lock.")

        assert exc.value.code == "CONVERSATION_BUSY"
        assert exc.value.status_code == 409


@pytest.mark.anyio
async def test_different_customers(local_database):
    first_customer = uuid4()
    second_customer = uuid4()

    async with acquire_customer_lock(first_customer):
        async with acquire_customer_lock(second_customer):
            pass


@pytest.mark.anyio
async def test_lock_released_after_completion(local_database):
    customer_id = uuid4()

    async with acquire_customer_lock(customer_id):
        pass

    # The same customer must be able to acquire the lock again.
    async with acquire_customer_lock(customer_id):
        pass


@pytest.mark.anyio
async def test_lock_released_after_exception(local_database):
    customer_id = uuid4()

    with pytest.raises(RuntimeError, match="Simulated failure"):
        async with acquire_customer_lock(customer_id):
            raise RuntimeError("Simulated failure")

    # The previous failure must not leave the customer locked.
    async with acquire_customer_lock(customer_id):
        pass


@pytest.mark.anyio
async def test_lock_released_after_cancellation(local_database):
    customer_id = uuid4()

    lock_acquired = asyncio.Event()

    async def simulate_execution():
        async with acquire_customer_lock(customer_id):
            lock_acquired.set()
            await asyncio.sleep(60)

    task = asyncio.create_task(simulate_execution())

    try:
        await asyncio.wait_for(
            lock_acquired.wait(),
            timeout=10,
        )
    finally:
        task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await task

    # Cancellation must not leave the customer locked.
    async with acquire_customer_lock(customer_id):
        pass