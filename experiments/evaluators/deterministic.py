"""Deterministic evaluation of agent execution behavior."""

import json
from collections import Counter
from dataclasses import dataclass
from typing import Any

from experiments.evaluators.execution_metrics import ExecutionMetrics


@dataclass
class ToolEvaluationResult:
    passed: bool
    expected_count: int
    actual_count: int
    missing_calls: list[dict[str, Any]]
    unexpected_calls: list[dict[str, Any]]


def normalize_tool_call(
    name: str,
    arguments: dict[str, Any],
) -> str:

    normalized_args = arguments.copy()

    if name == "track_customer_order":
        order_number = normalized_args.get("order_number")

        if isinstance(order_number, str):
            normalized_args["order_number"] = (
                order_number.strip().upper()
            )

    elif name == "list_customer_orders":
        normalized_args.setdefault("limit", 5)

    return json.dumps(
        {
            "name": name,
            "arguments": normalized_args,
        },
        sort_keys=True,
    )


def evaluate_tool_calls(
    metrics: ExecutionMetrics,
    expected_tools: list[dict[str, Any]],
) -> ToolEvaluationResult:

    expected = Counter(
        normalize_tool_call(
            name=tool["name"],
            arguments=tool["arguments"],
        )
        for tool in expected_tools
    )

    actual = Counter(
        normalize_tool_call(
            name=tool["name"],
            arguments=tool["args"],
        )
        for tool in metrics.tool_calls
    )

    missing = expected - actual
    unexpected = actual - expected

    return ToolEvaluationResult(
        passed=not missing and not unexpected,
        expected_count=sum(expected.values()),
        actual_count=sum(actual.values()),
        missing_calls=[
            json.loads(call)
            for call in missing.elements()
        ],
        unexpected_calls=[
            json.loads(call)
            for call in unexpected.elements()
        ],
    )


@dataclass
class FactEvaluationResult:
    passed: bool
    checked_count: int
    mismatches: list[dict[str, Any]]


def compare_facts(
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> FactEvaluationResult:

    mismatches = []

    for field, expected_value in expected.items():

        if field not in actual:
            mismatches.append(
                {
                    "field": field,
                    "expected": expected_value,
                    "actual": None,
                    "reason": "Missing field",
                }
            )
            continue

        actual_value = actual[field]

        if actual_value != expected_value:
            mismatches.append(
                {
                    "field": field,
                    "expected": expected_value,
                    "actual": actual_value,
                    "reason": "Incorrect value",
                }
            )

    return FactEvaluationResult(
        passed=not mismatches,
        checked_count=len(expected),
        mismatches=mismatches,
    )

def extract_tool_facts(
    metrics: ExecutionMetrics,
) -> dict[str, Any]:
    """Extract order and history facts from tool results."""

    calls_by_id = {
        call["id"]: call
        for call in metrics.tool_calls
    }

    tracked_orders = {}
    history_facts = {}

    for result in metrics.tool_results:

        if result["status"] != "success":
            continue

        call = calls_by_id.get(result["tool_call_id"])

        if call is None:
            continue

        content = result["content"]

        if not isinstance(content, dict):
            continue

        if call["name"] == "track_customer_order":

            order_number = (
                call["args"]["order_number"].strip().upper()
            )

            facts = {}

            if "found" in content:
                facts["found"] = content["found"]

            order = content.get("order")

            if isinstance(order, dict):
                facts.update(order)

            tracked_orders[order_number] = facts

        elif call["name"] == "list_customer_orders":

            if "count" in content:
                history_facts["count"] = content["count"]

    return {
        "tracked_orders": tracked_orders,
        "history_facts": history_facts,
    }

def evaluate_tool_results(
    metrics: ExecutionMetrics,
    test_case: dict[str, Any],
) -> FactEvaluationResult:
    """Compare retrieved facts against dataset expectations."""

    expected = test_case["expected_facts"]

    extracted = extract_tool_facts(metrics)

    tracked_orders = extracted["tracked_orders"]
    history_facts = extracted["history_facts"]

    expected_order_numbers = [
        tool["arguments"]["order_number"].strip().upper()
        for tool in test_case["expected_tools"]
        if tool["name"] == "track_customer_order"
    ]

    mismatches = []
    checked_count = 0

    for field, expected_value in expected.items():

        if field in expected_order_numbers:

            comparison = compare_facts(
                expected=expected_value,
                actual=tracked_orders.get(field, {}),
            )

            for mismatch in comparison.mismatches:
                mismatches.append({
                    **mismatch,
                    "field": f"{field}.{mismatch['field']}",
                })

            checked_count += comparison.checked_count

        else:

            if field == "count":
                actual = history_facts

            elif len(expected_order_numbers) == 1:
                actual = tracked_orders.get(
                    expected_order_numbers[0],
                    {},
                )

            else:
                actual = {}

            comparison = compare_facts(
                expected={field: expected_value},
                actual=actual,
            )

            mismatches.extend(comparison.mismatches)
            checked_count += comparison.checked_count

    return FactEvaluationResult(
        passed=not mismatches,
        checked_count=checked_count,
        mismatches=mismatches,
    )