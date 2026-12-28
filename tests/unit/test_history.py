"""Tests for customer-visible message extraction."""

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from backend.app.ai.memory.history import extract_visible_messages


def test_extract_visible_messages():
    messages = [
        SystemMessage(content="Internal system instructions."),
        HumanMessage(content="Show my orders."),
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "list_customer_orders",
                    "args": {"limit": 5},
                    "id": "call_1",
                }
            ],
        ),
        ToolMessage(
            content='{"orders": []}',
            tool_call_id="call_1",
        ),
        AIMessage(content="You have no recent orders."),
    ]

    result = extract_visible_messages(messages)

    assert [message.model_dump() for message in result] == [
        {
            "role": "user",
            "content": "Show my orders.",
        },
        {
            "role": "assistant",
            "content": "You have no recent orders.",
        },
    ]


def test_empty_history():
    assert extract_visible_messages([]) == []


def test_blank_messages_excluded():
    messages = [
        HumanMessage(content="   "),
        AIMessage(content=""),
    ]

    assert extract_visible_messages(messages) == []


def test_message_order_preserved():
    messages = [
        HumanMessage(content="First question"),
        AIMessage(content="First answer"),
        HumanMessage(content="Second question"),
        AIMessage(content="Second answer"),
    ]

    result = extract_visible_messages(messages)

    assert [message.content for message in result] == [
        "First question",
        "First answer",
        "Second question",
        "Second answer",
    ]


def test_tool_call_with_text_excluded():
    messages = [
        AIMessage(
            content="Let me check internally.",
            tool_calls=[
                {
                    "name": "track_customer_order",
                    "args": {"order_number": "ORD-000001"},
                    "id": "call_1",
                }
            ],
        )
    ]

    assert extract_visible_messages(messages) == []