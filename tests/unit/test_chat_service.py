"""Unit tests for customer chat orchestration."""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from langchain_core.messages import AIMessage

from backend.app.core.exceptions import AppException
from backend.app.services import chat


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def chat_dependencies(monkeypatch):
    """Replace external dependencies and track workflow behavior."""

    customer_id = uuid4()
    conversation_id = uuid4()

    lock_state = {"held": False}
    events = []

    @asynccontextmanager
    async def mock_customer_lock(received_customer_id):
        assert received_customer_id == customer_id

        events.append("lock_acquired")
        lock_state["held"] = True

        try:
            yield
        finally:
            lock_state["held"] = False
            events.append("lock_released")

    def mock_prepare_conversation(received_customer_id):
        assert received_customer_id == customer_id
        assert lock_state["held"] is True

        events.append("conversation_prepared")

        return conversation_id

    async def mock_execute_agent(**kwargs):
        assert lock_state["held"] is True

        events.append("agent_executed")

        return {
            "messages": [
                AIMessage(content="Your order has been shipped.")
            ]
        }

    prepare = Mock(side_effect=mock_prepare_conversation)

    execute = AsyncMock(side_effect=mock_execute_agent)

    lock = Mock(side_effect=mock_customer_lock)

    monkeypatch.setattr(
        chat,
        "acquire_customer_lock",
        lock,
    )

    monkeypatch.setattr(
        chat,
        "prepare_conversation",
        prepare,
    )

    monkeypatch.setattr(
        chat,
        "execute_agent",
        execute,
    )

    return {
        "customer_id": customer_id,
        "conversation_id": conversation_id,
        "agent": Mock(),
        "prepare": prepare,
        "execute": execute,
        "lock": lock,
        "lock_state": lock_state,
        "events": events,
    }


@pytest.mark.anyio
async def test_successful_chat_execution(input_guardrails, chat_dependencies):
    deps = chat_dependencies

    result = await chat.process_customer_message(
        agent=deps["agent"],
        customer_id=deps["customer_id"],
        message="Where is my order?",
        input_guardrails=input_guardrails,
    )

    assert result == {
        "conversation_id": str(deps["conversation_id"]),
        "response": "Your order has been shipped.",
    }

    deps["prepare"].assert_called_once_with(
        deps["customer_id"]
    )

    deps["execute"].assert_awaited_once()

    assert deps["lock_state"]["held"] is False


@pytest.mark.anyio
async def test_invalid_input_does_not_prepare_conversation(
    input_guardrails, chat_dependencies,
):
    deps = chat_dependencies

    with pytest.raises(AppException) as exc:
        await chat.process_customer_message(
            agent=deps["agent"],
            customer_id=deps["customer_id"],
            message="   ",
            input_guardrails=input_guardrails,
        )

    assert exc.value.code == "EMPTY_MESSAGE"

    deps["lock"].assert_not_called()
    deps["prepare"].assert_not_called()
    deps["execute"].assert_not_awaited()


@pytest.mark.anyio
async def test_correct_customer_and_thread_context(
    input_guardrails, chat_dependencies,
):
    deps = chat_dependencies

    await chat.process_customer_message(
        agent=deps["agent"],
        customer_id=deps["customer_id"],
        message="  Where is my order?  ",
        input_guardrails=input_guardrails,
    )

    kwargs = deps["execute"].await_args.kwargs

    assert kwargs["agent"] is deps["agent"]
    assert kwargs["input_guardrails"] is input_guardrails
    assert kwargs["context"].customer_id == deps["customer_id"]
    assert kwargs["thread_id"] == deps["conversation_id"]
    assert kwargs["message"] == "Where is my order?"


@pytest.mark.anyio
async def test_chat_workflow_execution_order(input_guardrails, chat_dependencies):
    deps = chat_dependencies

    await chat.process_customer_message(
        agent=deps["agent"],
        customer_id=deps["customer_id"],
        message="Where is my order?",
        input_guardrails=input_guardrails,
    )

    assert deps["events"] == [
        "lock_acquired",
        "conversation_prepared",
        "agent_executed",
        "lock_released",
    ]


@pytest.mark.anyio
async def test_lock_released_after_agent_failure(input_guardrails, chat_dependencies):
    deps = chat_dependencies

    deps["execute"].side_effect = AppException(
        message="The assistant is temporarily unavailable.",
        code="AGENT_EXECUTION_FAILED",
        status_code=503,
    )

    with pytest.raises(AppException) as exc:
        await chat.process_customer_message(
            agent=deps["agent"],
            customer_id=deps["customer_id"],
            message="Where is my order?",
            input_guardrails=input_guardrails,
        )

    assert exc.value.code == "AGENT_EXECUTION_FAILED"
    assert deps["lock_state"]["held"] is False


@pytest.mark.anyio
async def test_lock_released_after_invalid_response(input_guardrails, chat_dependencies):
    deps = chat_dependencies

    deps["execute"].side_effect = None
    deps["execute"].return_value = {
        "messages": [AIMessage(content="")]
    }

    with pytest.raises(AppException) as exc:
        await chat.process_customer_message(
            agent=deps["agent"],
            customer_id=deps["customer_id"],
            message="Where is my order?",
            input_guardrails=input_guardrails,
        )

    assert exc.value.code == "INVALID_AGENT_RESPONSE"
    assert deps["lock_state"]["held"] is False


@pytest.mark.anyio
async def test_conversation_preparation_failure(input_guardrails, chat_dependencies):
    deps = chat_dependencies

    deps["prepare"].side_effect = RuntimeError(
        "Database operation failed"
    )

    with pytest.raises(RuntimeError):
        await chat.process_customer_message(
            agent=deps["agent"],
            customer_id=deps["customer_id"],
            message="Where is my order?",
            input_guardrails=input_guardrails,
        )

    deps["execute"].assert_not_awaited()

    assert deps["lock_state"]["held"] is False
