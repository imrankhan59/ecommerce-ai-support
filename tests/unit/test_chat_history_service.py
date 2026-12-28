"""Tests for customer conversation history retrieval."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from backend.app.core.exceptions import AppException
from backend.app.services import chat


@pytest.fixture
def mock_customer_lock(monkeypatch):
    lock = MagicMock()

    @asynccontextmanager
    async def acquire(customer_id):
        lock(customer_id)
        yield

    monkeypatch.setattr(
        chat,
        "acquire_customer_lock",
        acquire,
    )

    return lock


@pytest.mark.anyio
async def test_retrieve_customer_history(
    monkeypatch,
    mock_customer_lock,
):
    customer_id = uuid4()
    conversation_id = uuid4()

    lookup = MagicMock(return_value=conversation_id)

    monkeypatch.setattr(
        chat,
        "find_active_conversation_id",
        lookup,
    )

    agent = MagicMock()
    agent.aget_state = AsyncMock(
        return_value=SimpleNamespace(
            values={
                "messages": [
                    HumanMessage(content="Show my orders."),
                    AIMessage(content="Here are your orders."),
                ]
            }
        )
    )

    result = await chat.get_customer_chat_history(
        agent=agent,
        customer_id=customer_id,
    )

    assert result.conversation_id == conversation_id
    assert len(result.messages) == 2

    mock_customer_lock.assert_called_once_with(customer_id)
    lookup.assert_called_once_with(customer_id)

    agent.aget_state.assert_awaited_once_with(
        config={
            "configurable": {
                "thread_id": str(conversation_id),
            }
        }
    )


@pytest.mark.anyio
async def test_no_active_conversation(
    monkeypatch,
    mock_customer_lock,
):
    monkeypatch.setattr(
        chat,
        "find_active_conversation_id",
        MagicMock(return_value=None),
    )

    agent = MagicMock()
    agent.aget_state = AsyncMock()

    result = await chat.get_customer_chat_history(
        agent=agent,
        customer_id=uuid4(),
    )

    assert result.conversation_id is None
    assert result.messages == []

    agent.aget_state.assert_not_awaited()


@pytest.mark.anyio
async def test_conversation_busy(monkeypatch):
    @asynccontextmanager
    async def busy_lock(customer_id):
        raise AppException(
            message="Conversation is busy.",
            code="CONVERSATION_BUSY",
            status_code=409,
        )
        yield

    monkeypatch.setattr(
        chat,
        "acquire_customer_lock",
        busy_lock,
    )

    lookup = MagicMock()

    monkeypatch.setattr(
        chat,
        "find_active_conversation_id",
        lookup,
    )

    agent = MagicMock()
    agent.aget_state = AsyncMock()

    with pytest.raises(AppException) as exc:
        await chat.get_customer_chat_history(
            agent=agent,
            customer_id=uuid4(),
        )

    assert exc.value.status_code == 409

    lookup.assert_not_called()
    agent.aget_state.assert_not_awaited()