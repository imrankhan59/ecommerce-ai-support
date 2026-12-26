from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from dotenv import dotenv_values
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.core.config import Settings, get_settings
from backend.app.models.customer import Customer
from backend.app.services.conversations import (
    get_active_conversation,
    get_or_create_conversation,
)
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import select, delete, text

from backend.app.models.conversation import Conversation

@pytest.fixture
def db():
    # Read local database configuration.
    local_env = dotenv_values(".env")

    settings = Settings(
        app_env=local_env["APP_ENV"],
        postgres_db=local_env["POSTGRES_DB"],
        postgres_user=local_env["POSTGRES_USER"],
        postgres_password=local_env["POSTGRES_PASSWORD"],
        postgres_host=local_env["POSTGRES_HOST"],
        postgres_port=local_env["POSTGRES_PORT"],
        _env_file=".env",
    )

    # Prevent tests from running against non-local databases.
    if (
        settings.app_env != "development"
        or settings.postgres_host != "127.0.0.1"
        or settings.postgres_port != 5433
        or settings.postgres_db != "ecommerce_support"
    ):
        pytest.fail("These tests require the local development database.")

    engine = create_engine(
        settings.database_url,
        hide_parameters=True,
    )

    try:
        with Session(engine, autoflush=False) as session:
            try:
                yield session
            finally:
                session.rollback()
    finally:
        engine.dispose()


@pytest.fixture
def customer(db):
    # Create a temporary customer for each test.
    customer = Customer(
        id=uuid4(),
        full_name="Temporary Test Customer",
        email=f"test-{uuid4()}@example.com",
        is_active=True,
    )

    db.add(customer)
    db.flush()

    return customer


def test_no_existing_conversation(db, customer):
    assert get_active_conversation(db, customer.id) is None


def test_create_conversation(db, customer):
    conversation = get_or_create_conversation(db, customer.id)

    assert conversation.id is not None
    assert conversation.customer_id == customer.id
    assert conversation.is_active is True


def test_reuse_conversation(db, customer):
    first = get_or_create_conversation(db, customer.id)
    second = get_or_create_conversation(db, customer.id)

    assert first.id == second.id


def test_open_chat_does_not_extend_expiration(db, customer):
    conversation = get_or_create_conversation(db, customer.id)

    original_activity = conversation.last_activity_at

    existing = get_active_conversation(db, customer.id)

    assert existing is not None
    assert existing.id == conversation.id
    assert existing.last_activity_at == original_activity


def test_expired_conversation_not_returned(db, customer):
    conversation = get_or_create_conversation(db, customer.id)

    conversation.last_activity_at = datetime.now(timezone.utc) - timedelta(
        hours=get_settings().conversation_ttl_hours + 1
    )

    db.flush()

    assert get_active_conversation(db, customer.id) is None


def test_new_conversation_after_expiration(db, customer):
    old = get_or_create_conversation(db, customer.id)

    old.last_activity_at = datetime.now(timezone.utc) - timedelta(
        hours=get_settings().conversation_ttl_hours + 1
    )

    db.flush()

    new = get_or_create_conversation(db, customer.id)

    assert old.id != new.id
    assert old.is_active is False
    assert new.is_active is True


def test_customer_conversation_isolation(db, customer):
    second_customer = Customer(
        id=uuid4(),
        full_name="Second Test Customer",
        email=f"test-{uuid4()}@example.com",
        is_active=True,
    )

    db.add(second_customer)
    db.flush()

    first = get_or_create_conversation(db, customer.id)

    assert get_active_conversation(db, second_customer.id) is None

    second = get_or_create_conversation(db, second_customer.id)

    assert first.id != second.id

    assert get_active_conversation(db, customer.id).id == first.id
    assert get_active_conversation(db, second_customer.id).id == second.id


def test_concurrent_conversation_creation(db):
    engine = db.get_bind()
    customer_id = uuid4()

    # Create a committed customer visible to both requests.
    with Session(engine) as session:
        session.add(
            Customer(
                id=customer_id,
                full_name="Concurrency Test Customer",
                email=f"test-{uuid4()}@example.com",
                is_active=True,
            )
        )
        session.commit()

    barrier = Barrier(2)

    def simulate_request():
        with Session(engine, autoflush=False) as session:
            session.execute(
                text("SET LOCAL lock_timeout = '5s'")
            )

            # Wait until both requests are ready.
            barrier.wait(timeout=10)

            conversation = get_or_create_conversation(
                session,
                customer_id,
            )

            conversation_id = conversation.id

            session.commit()

            return conversation_id

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(simulate_request)
            second = executor.submit(simulate_request)

            first_id = first.result(timeout=20)
            second_id = second.result(timeout=20)

        # Both requests must receive the same conversation.
        assert first_id == second_id

        with Session(engine) as session:
            conversations = session.scalars(
                select(Conversation).where(
                    Conversation.customer_id == customer_id,
                    Conversation.is_active.is_(True),
                )
            ).all()

            assert len(conversations) == 1
            assert conversations[0].id == first_id

    finally:
        # Remove only the records created by this test.
        with Session(engine) as session:
            session.execute(
                delete(Conversation).where(
                    Conversation.customer_id == customer_id
                )
            )

            session.execute(
                delete(Customer).where(
                    Customer.id == customer_id
                )
            )

            session.commit()