"""Unit tests for agent execution metrics extraction."""

import pytest

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage,
)

from experiments.evaluators.execution_metrics import (
    extract_execution_metrics,
)


def test_extract_execution_metrics():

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
                usage_metadata={
                    "input_tokens": 100,
                    "output_tokens": 20,
                    "total_tokens": 120,
                },
            ),

            ToolMessage(
                content='{"status": "shipped"}',
                name="track_customer_order",
                tool_call_id="call_1",
            ),

            AIMessage(
                content="Your order has shipped.",
                usage_metadata={
                    "input_tokens": 150,
                    "output_tokens": 30,
                    "total_tokens": 180,
                },
            ),
        ]
    }

    metrics = extract_execution_metrics(result)

    assert metrics.model_calls == 2
    assert len(metrics.tool_calls) == 1
    assert len(metrics.tool_results) == 1

    assert metrics.input_tokens == 250
    assert metrics.output_tokens == 50
    assert metrics.total_tokens == 300

    assert metrics.tool_calls[0]["args"] == {
        "order_number": "ORD-001"
    }

    assert metrics.tool_results[0]["content"] == {
        "status": "shipped"
    }

    assert metrics.final_answer == "Your order has shipped."


def test_execution_without_tool_calls():

    result = {
        "messages": [
            HumanMessage(content="Hello"),
            AIMessage(content="How can I help you?"),
        ]
    }

    metrics = extract_execution_metrics(result)

    assert metrics.model_calls == 1
    assert metrics.tool_calls == []
    assert metrics.tool_results == []
    assert metrics.final_answer == "How can I help you?"


def test_execution_without_token_metadata():

    result = {
        "messages": [
            AIMessage(content="Hello")
        ]
    }

    metrics = extract_execution_metrics(result)

    assert metrics.input_tokens == 0
    assert metrics.output_tokens == 0
    assert metrics.total_tokens == 0


def test_execution_without_final_answer():

    result = {
        "messages": [
            HumanMessage(content="Track my order")
        ]
    }

    with pytest.raises(ValueError):
        extract_execution_metrics(result)


def test_execution_with_unfinished_tool_calls():

    result = {
        "messages": [
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "track_customer_order",
                        "args": {"order_number": "ORD-001"},
                        "id": "call_1",
                    }
                ],
            )
        ]
    }

    with pytest.raises(ValueError):
        extract_execution_metrics(result)