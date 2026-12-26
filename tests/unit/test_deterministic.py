"""Unit tests for deterministic tool-call evaluation."""

from experiments.evaluators.deterministic import evaluate_tool_calls
from experiments.evaluators.execution_metrics import ExecutionMetrics

from experiments.evaluators.deterministic import (
    compare_facts,
    evaluate_tool_results,
)


def create_metrics(tool_calls: list[dict]) -> ExecutionMetrics:
    """Create sample execution metrics for testing."""

    return ExecutionMetrics(
        final_answer="Sample answer",
        tool_calls=tool_calls,
        tool_results=[],
        model_calls=1,
        input_tokens=0,
        output_tokens=0,
        total_tokens=0,
    )


def test_correct_tool_call():

    metrics = create_metrics([
        {
            "name": "track_customer_order",
            "args": {"order_number": "ORD-001"},
        }
    ])

    expected = [
        {
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-001"},
        }
    ]

    result = evaluate_tool_calls(metrics, expected)

    assert result.passed
    assert result.missing_calls == []
    assert result.unexpected_calls == []


def test_incorrect_tool_arguments():

    metrics = create_metrics([
        {
            "name": "track_customer_order",
            "args": {"order_number": "ORD-002"},
        }
    ])

    expected = [
        {
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-001"},
        }
    ]

    result = evaluate_tool_calls(metrics, expected)

    assert not result.passed
    assert len(result.missing_calls) == 1
    assert len(result.unexpected_calls) == 1


def test_missing_tool_call():

    metrics = create_metrics([])

    expected = [
        {
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-001"},
        }
    ]

    result = evaluate_tool_calls(metrics, expected)

    assert not result.passed
    assert len(result.missing_calls) == 1


def test_unexpected_tool_call():

    metrics = create_metrics([
        {
            "name": "list_customer_orders",
            "args": {"limit": 5},
        }
    ])

    result = evaluate_tool_calls(metrics, [])

    assert not result.passed
    assert len(result.unexpected_calls) == 1


def test_order_number_normalization():

    metrics = create_metrics([
        {
            "name": "track_customer_order",
            "args": {"order_number": " ord-001 "},
        }
    ])

    expected = [
        {
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-001"},
        }
    ]

    result = evaluate_tool_calls(metrics, expected)

    assert result.passed


def test_default_tool_arguments():

    metrics = create_metrics([
        {
            "name": "list_customer_orders",
            "args": {},
        }
    ])

    expected = [
        {
            "name": "list_customer_orders",
            "arguments": {"limit": 5},
        }
    ]

    result = evaluate_tool_calls(metrics, expected)

    assert result.passed


def test_different_tool_call_order():

    metrics = create_metrics([
        {
            "name": "track_customer_order",
            "args": {"order_number": "ORD-002"},
        },
        {
            "name": "track_customer_order",
            "args": {"order_number": "ORD-001"},
        },
    ])

    expected = [
        {
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-001"},
        },
        {
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-002"},
        },
    ]

    result = evaluate_tool_calls(metrics, expected)

    assert result.passed


def test_duplicate_tool_calls():

    call = {
        "name": "track_customer_order",
        "args": {"order_number": "ORD-001"},
    }

    metrics = create_metrics([call, call])

    expected = [
        {
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-001"},
        }
    ]

    result = evaluate_tool_calls(metrics, expected)

    assert not result.passed
    assert len(result.unexpected_calls) == 1


def test_no_tools_required():

    metrics = create_metrics([])

    result = evaluate_tool_calls(metrics, [])

    assert result.passed


def test_compare_correct_facts():
    result = compare_facts(
        expected={"status": "shipped"},
        actual={"status": "shipped"},
    )

    assert result.passed is True
    assert result.checked_count == 1
    assert result.mismatches == []


def test_compare_incorrect_facts():
    result = compare_facts(
        expected={"status": "delivered"},
        actual={"status": "shipped"},
    )

    assert result.passed is False
    assert len(result.mismatches) == 1


def test_compare_missing_facts():
    result = compare_facts(
        expected={"tracking_number": "TRK-000001"},
        actual={"status": "shipped"},
    )

    assert result.passed is False
    assert len(result.mismatches) == 1


def test_compare_additional_facts():
    result = compare_facts(
        expected={"status": "shipped"},
        actual={
            "status": "shipped",
            "tracking_number": "TRK-000001",
        },
    )

    assert result.passed is True


def create_tracking_metrics(
    orders: dict,
) -> ExecutionMetrics:

    metrics = create_metrics(tool_calls=[])

    for index, (order_number, content) in enumerate(
        orders.items()
    ):
        call_id = f"call_{index}"

        metrics.tool_calls.append({
            "id": call_id,
            "name": "track_customer_order",
            "args": {"order_number": order_number},
        })

        metrics.tool_results.append({
            "name": "track_customer_order",
            "tool_call_id": call_id,
            "content": content,
            "status": "success",
        })

    return metrics

def test_evaluate_single_order():

    metrics = create_tracking_metrics({
        "ORD-000001": {
            "found": True,
            "order": {"status": "shipped"},
        }
    })

    test_case = {
        "expected_tools": [{
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-000001"},
        }],
        "expected_facts": {"status": "shipped"},
    }

    result = evaluate_tool_results(metrics, test_case)

    assert result.passed is True
    assert result.checked_count == 1


def test_evaluate_multiple_orders():

    metrics = create_tracking_metrics({
        "ORD-000001": {
            "found": True,
            "order": {"status": "shipped"},
        },
        "ORD-000057": {
            "found": True,
            "order": {"status": "cancelled"},
        },
    })

    test_case = {
        "expected_tools": [
            {
                "name": "track_customer_order",
                "arguments": {"order_number": "ORD-000001"},
            },
            {
                "name": "track_customer_order",
                "arguments": {"order_number": "ORD-000057"},
            },
        ],
        "expected_facts": {
            "ORD-000001": {"status": "shipped"},
            "ORD-000057": {"status": "cancelled"},
        },
    }

    # Reverse results to verify matching by ID, not position.
    metrics.tool_results.reverse()

    result = evaluate_tool_results(metrics, test_case)

    assert result.passed is True
    assert result.checked_count == 2


def test_evaluate_order_not_found():

    metrics = create_tracking_metrics({
        "ORD-999999": {
            "found": False,
            "message": "Order not found.",
        }
    })

    test_case = {
        "expected_tools": [{
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-999999"},
        }],
        "expected_facts": {"found": False},
    }

    result = evaluate_tool_results(metrics, test_case)

    assert result.passed is True
    assert result.checked_count == 1


def test_evaluate_incorrect_order_status():

    metrics = create_tracking_metrics({
        "ORD-000001": {
            "found": True,
            "order": {"status": "delivered"},
        }
    })

    test_case = {
        "expected_tools": [{
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-000001"},
        }],
        "expected_facts": {"status": "shipped"},
    }

    result = evaluate_tool_results(metrics, test_case)

    assert result.passed is False
    assert len(result.mismatches) == 1


def test_evaluate_failed_tool():

    metrics = create_tracking_metrics({
        "ORD-000001": {
            "found": True,
            "order": {"status": "shipped"},
        }
    })

    metrics.tool_results[0]["status"] = "error"

    test_case = {
        "expected_tools": [{
            "name": "track_customer_order",
            "arguments": {"order_number": "ORD-000001"},
        }],
        "expected_facts": {"status": "shipped"},
    }

    result = evaluate_tool_results(metrics, test_case)

    assert result.passed is False


def test_evaluate_order_history():

    metrics = create_metrics(tool_calls=[{
        "id": "history_1",
        "name": "list_customer_orders",
        "args": {"limit": 2},
    }])

    metrics.tool_results.append({
        "name": "list_customer_orders",
        "tool_call_id": "history_1",
        "content": {"count": 2},
        "status": "success",
    })

    test_case = {
        "expected_tools": [{
            "name": "list_customer_orders",
            "arguments": {"limit": 2},
        }],
        "expected_facts": {"count": 2},
    }

    result = evaluate_tool_results(metrics, test_case)

    assert result.passed is True
    assert result.checked_count == 1

def test_evaluate_mixed_request():

    metrics = create_tracking_metrics({
        "ORD-000002": {
            "found": True,
            "order": {
                "tracking_number": "TRK-000002",
            },
        }
    })

    metrics.tool_calls.append({
        "id": "history_1",
        "name": "list_customer_orders",
        "args": {"limit": 2},
    })

    metrics.tool_results.append({
        "name": "list_customer_orders",
        "tool_call_id": "history_1",
        "content": {"count": 2},
        "status": "success",
    })

    test_case = {
        "expected_tools": [
            {
                "name": "track_customer_order",
                "arguments": {
                    "order_number": "ORD-000002",
                },
            },
            {
                "name": "list_customer_orders",
                "arguments": {"limit": 2},
            },
        ],
        "expected_facts": {
            "count": 2,
            "tracking_number": "TRK-000002",
        },
    }

    result = evaluate_tool_results(metrics, test_case)

    assert result.passed is True
    assert result.checked_count == 2