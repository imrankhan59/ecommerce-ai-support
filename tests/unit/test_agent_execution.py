"""Unit tests for centralized agent execution."""

import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from langchain.agents.middleware.model_call_limit import (
    ModelCallLimitExceededError,
)
from langchain.agents.middleware.tool_call_limit import (
    ToolCallLimitExceededError,
)
from langchain_core.messages import AIMessage
from langgraph.errors import GraphRecursionError

from backend.app.ai.context import AgentContext
from backend.app.ai.execution import execute_agent
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException


@pytest.fixture
def agent():
    """Provide a fake stateless agent without LLM API calls."""
    agent = AsyncMock()
    agent.checkpointer = None

    return agent


@pytest.fixture
def context():
    """Provide a simulated authenticated customer context."""
    return AgentContext(customer_id=uuid4())


@pytest.mark.anyio
async def test_successful_execution(agent, context):
    agent.ainvoke.return_value = {
        "messages": [AIMessage(content="Your order has shipped.")]
    }

    result = await execute_agent(
        agent=agent,
        message="Where is my order?",
        context=context,
    )

    assert result["messages"][-1].content == "Your order has shipped."
    agent.ainvoke.assert_awaited_once()


@pytest.mark.anyio
@pytest.mark.parametrize("message", ["", "   "])
async def test_empty_message(agent, context, message):
    with pytest.raises(AppException) as exc:
        await execute_agent(agent, message, context)

    assert exc.value.code == "EMPTY_MESSAGE"
    agent.ainvoke.assert_not_awaited()


@pytest.mark.anyio
async def test_message_too_long(agent, context):
    settings = get_settings()
    message = "a" * (settings.agent_max_input_length + 1)

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, message, context)

    assert exc.value.code == "MESSAGE_TOO_LONG"
    agent.ainvoke.assert_not_awaited()


@pytest.mark.anyio
async def test_unexpected_agent_failure(agent, context):
    agent.ainvoke.side_effect = RuntimeError("Internal failure")

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, "Where is my order?", context)

    assert exc.value.code == "AGENT_EXECUTION_FAILED"
    assert exc.value.status_code == 503


@pytest.mark.anyio
async def test_execution_timeout(agent, context, monkeypatch):
    settings = get_settings()

    monkeypatch.setattr(settings, "agent_execution_timeout", 1)

    async def slow_execution(*args, **kwargs):
        await asyncio.sleep(5)

    agent.ainvoke.side_effect = slow_execution

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, "Where is my order?", context)

    assert exc.value.code == "AGENT_TIMEOUT"
    assert exc.value.status_code == 504


@pytest.mark.anyio
async def test_recursion_limit_exceeded(agent, context):
    agent.ainvoke.side_effect = GraphRecursionError(
        "Recursion limit exceeded"
    )

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, "Where is my order?", context)

    assert exc.value.code == "AGENT_RECURSION_LIMIT"
    assert exc.value.status_code == 503


@pytest.mark.anyio
async def test_tool_call_limit_exceeded(agent, context):
    agent.ainvoke.side_effect = ToolCallLimitExceededError(
        thread_count=6,
        run_count=6,
        thread_limit=None,
        run_limit=5,
        tool_name=None,
    )

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, "Where is my order?", context)

    assert exc.value.code == "AGENT_TOOL_LIMIT_EXCEEDED"
    assert exc.value.status_code == 422


@pytest.mark.anyio
async def test_model_call_limit_exceeded(agent, context):
    agent.ainvoke.side_effect = ModelCallLimitExceededError(
        thread_count=10,
        run_count=10,
        thread_limit=None,
        run_limit=10,
    )

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, "Where is my order?", context)

    assert exc.value.code == "AGENT_MODEL_LIMIT_EXCEEDED"
    assert exc.value.status_code == 503


@pytest.mark.anyio
async def test_memory_enabled_execution(agent, context):
    agent.checkpointer = object()
    thread_id = uuid4()

    agent.ainvoke.return_value = {
        "messages": [AIMessage(content="Order information retrieved.")]
    }

    await execute_agent(
        agent=agent,
        message="Where is my order?",
        context=context,
        thread_id=thread_id,
    )

    config = agent.ainvoke.call_args.kwargs["config"]

    assert config["configurable"]["thread_id"] == str(thread_id)

    agent.ainvoke.assert_awaited_once()


@pytest.mark.anyio
async def test_memory_enabled_agent_requires_thread_id(agent, context):
    agent.checkpointer = object()

    with pytest.raises(ValueError, match="A thread ID is required"):
        await execute_agent(
            agent=agent,
            message="Where is my order?",
            context=context,
        )

    agent.ainvoke.assert_not_awaited()


@pytest.mark.anyio
async def test_stateless_agent_rejects_thread_id(agent, context):
    agent.checkpointer = None

    with pytest.raises(ValueError, match="A thread ID requires"):
        await execute_agent(
            agent=agent,
            message="Where is my order?",
            context=context,
            thread_id=uuid4(),
        )

    agent.ainvoke.assert_not_awaited()