"""Extract structured metrics from agent execution results."""

import json
from dataclasses import dataclass
from typing import Any

from langchain_core.messages import AIMessage, ToolMessage


@dataclass
class ExecutionMetrics:
    final_answer: str
    tool_calls: list[dict[str, Any]]
    tool_results: list[dict[str, Any]]
    model_calls: int
    input_tokens: int
    output_tokens: int
    total_tokens: int


def extract_execution_metrics(
    result: dict[str, Any],
) -> ExecutionMetrics:

    messages = result["messages"]

    tool_calls = []
    tool_results = []

    model_calls = 0
    input_tokens = 0
    output_tokens = 0
    total_tokens = 0

    for message in messages:

        if isinstance(message, AIMessage):
            model_calls += 1

            tool_calls.extend(message.tool_calls)

            usage = message.usage_metadata or {}

            input_tokens += usage.get("input_tokens", 0)
            output_tokens += usage.get("output_tokens", 0)
            total_tokens += usage.get("total_tokens", 0)

        elif isinstance(message, ToolMessage):

            content = message.content

            if isinstance(content, str):
                try:
                    content = json.loads(content)
                except json.JSONDecodeError:
                    pass

            tool_results.append(
                {
                    "name": message.name,
                    "tool_call_id": message.tool_call_id,
                    "content": content,
                    "status": message.status,
                }
            )

    if not messages or not isinstance(messages[-1], AIMessage):
        raise ValueError("Agent execution has no final AI message.")

    if messages[-1].tool_calls:
        raise ValueError("Agent execution has unfinished tool calls.")

    final_answer = messages[-1].content

    if not isinstance(final_answer, str):
        raise ValueError("Expected a text-based final answer.")

    return ExecutionMetrics(
        final_answer=final_answer,
        tool_calls=tool_calls,
        tool_results=tool_results,
        model_calls=model_calls,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
    )