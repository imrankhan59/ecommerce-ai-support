"""Tests for ReAct agent middleware enforcement."""

from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from langchain_core.language_models.fake_chat_models import (
    FakeMessagesListChatModel,
)
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from backend.app.ai.agents.react import build_react_agent
from backend.app.ai.context import AgentContext
from backend.app.ai.execution import execute_agent
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException


class FakeToolCallingModel(FakeMessagesListChatModel):
    """Simulate an LLM that supports tool binding."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def context():
    return AgentContext(customer_id=uuid4())


@pytest.fixture
def tracking_tool():
    tracker = MagicMock(return_value="Order shipped.")

    @tool
    def track_order(order_number: str) -> str:
        """Retrieve the status of an order."""
        return tracker(order_number)

    return track_order, tracker


@pytest.mark.anyio
async def test_tool_call_limit(
    input_guardrails, context, tracking_tool, monkeypatch
):
    settings = get_settings()
    monkeypatch.setattr(settings, "agent_max_tool_calls", 1)

    order_tool, tracker = tracking_tool

    llm = FakeToolCallingModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "track_order",
                        "args": {"order_number": "ORD-001"},
                        "id": "call_1",
                    },
                    {
                        "name": "track_order",
                        "args": {"order_number": "ORD-002"},
                        "id": "call_2",
                    },
                ],
            )
        ]
    )

    agent = build_react_agent(
        llm=llm,
        tools=[order_tool],
        system_prompt="You are a customer support assistant.",
    )

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, "Track my orders", context, input_guardrails=input_guardrails)

    assert exc.value.code == "AGENT_TOOL_LIMIT_EXCEEDED"
    tracker.assert_not_called()


@pytest.mark.anyio
async def test_model_call_limit(
    input_guardrails, context, tracking_tool, monkeypatch
):
    settings = get_settings()
    monkeypatch.setattr(settings, "agent_max_model_calls", 1)

    order_tool, tracker = tracking_tool

    llm = FakeToolCallingModel(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "track_order",
                        "args": {"order_number": "ORD-001"},
                        "id": "call_1",
                    }
                ],
            ),
            AIMessage(content="Your order has shipped."),
        ]
    )

    agent = build_react_agent(
        llm=llm,
        tools=[order_tool],
        system_prompt="You are a customer support assistant.",
    )

    with pytest.raises(AppException) as exc:
        await execute_agent(agent, "Track my order", context, input_guardrails=input_guardrails)

    assert exc.value.code == "AGENT_MODEL_LIMIT_EXCEEDED"
    tracker.assert_called_once_with("ORD-001")
    assert llm.i == 1
