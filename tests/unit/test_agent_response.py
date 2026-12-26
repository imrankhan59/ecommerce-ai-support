"""Unit tests for customer-facing response extraction."""

import pytest

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)

from backend.app.ai.response import extract_final_response
from backend.app.core.exceptions import AppException


def test_extract_final_response():
    result = {
        "messages": [
            HumanMessage(content="Where is my order?"),
            AIMessage(content="Your order has been shipped."),
        ]
    }

    assert extract_final_response(result) == (
        "Your order has been shipped."
    )


def test_internal_tool_results_not_returned():
    result = {
        "messages": [
            HumanMessage(content="Where is my order?"),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "track_customer_order",
                        "args": {"order_number": "ORD-001"},
                        "id": "call_1",
                    }
                ],
            ),
            ToolMessage(
                content='{"status": "shipped", "internal_id": "123"}',
                tool_call_id="call_1",
            ),
            AIMessage(content="Your order has been shipped."),
        ]
    }

    response = extract_final_response(result)

    assert response == "Your order has been shipped."
    assert "internal_id" not in response


@pytest.mark.parametrize(
    "result",
    [
        {},
        {"messages": []},
        {"messages": [AIMessage(content="")]},
        {"messages": [AIMessage(content="   ")]},
        {"messages": [HumanMessage(content="Hello")]},
        {
            "messages": [
                AIMessage(content="Previous answer"),
                ToolMessage(
                    content="Internal tool result",
                    tool_call_id="call_1",
                ),
            ]
        },
        {
            "messages": [
                AIMessage(
                    content="Checking your order",
                    tool_calls=[
                        {
                            "name": "track_customer_order",
                            "args": {"order_number": "ORD-001"},
                            "id": "call_1",
                        }
                    ],
                )
            ]
        },
    ],
)
def test_invalid_agent_response(result):
    with pytest.raises(AppException) as exc:
        extract_final_response(result)

    assert exc.value.code == "INVALID_AGENT_RESPONSE"
    assert exc.value.status_code == 503