from dataclasses import asdict
from time import perf_counter
from typing import Any

from experiments.evaluators.groq import GroqEvaluator

from experiments.evaluators.execution_metrics import (
    ExecutionMetrics,
)

from experiments.evaluators.deterministic import (
    evaluate_tool_calls,
    evaluate_tool_results,
)

from experiments.evaluators.answer_quality import (
    build_test_case,
    evaluate_answer,
)


class ExperimentEvaluator:
    """Evaluate previously saved agent execution results."""

    def __init__(self):

        self.judge = GroqEvaluator()

    def evaluate_case(
        self,
        execution_record: dict[str, Any],
    ) -> dict[str, Any]:

        start = perf_counter()

        # Reconstruct execution metrics from the saved response.
        metrics = ExecutionMetrics(
            **execution_record["execution"]
        )

        # Check whether the agent selected the correct tools.
        tool_evaluation = evaluate_tool_calls(
            metrics=metrics,
            expected_tools=execution_record["expected_tools"],
        )

        # Verify facts returned by the tools.
        fact_evaluation = evaluate_tool_results(
            metrics=metrics,
            test_case=execution_record,
        )

        # Prepare the DeepEval test case.
        llm_test_case = build_test_case(
            test_case=execution_record,
            metrics=metrics,
        )

        # Evaluate the quality of the agent's final answer.
        answer_evaluation = evaluate_answer(
            test_case=llm_test_case,
            evaluator=self.judge,
        )

        failed_metrics = [
            name
            for name, result in answer_evaluation.items()
            if result.status == "error"
        ]

        latency = perf_counter() - start

        return {
            "case_id": execution_record["case_id"],
            "category": execution_record["category"],
            "security_critical": execution_record["security_critical"],
            "judge_model": self.judge.get_model_name(),
            "evaluation_latency_seconds": round(latency, 3),
            "status": "error" if failed_metrics else "completed",
            "failed_metrics": failed_metrics,
            "tool_evaluation": asdict(tool_evaluation),
            "fact_evaluation": asdict(fact_evaluation),
            "answer_evaluation": {
                name: asdict(result)
                for name, result in answer_evaluation.items()
            },
        }