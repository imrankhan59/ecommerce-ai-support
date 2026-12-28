from dataclasses import asdict
from time import perf_counter
from typing import Any

from sqlalchemy import select

from backend.app.ai.agents.react import build_react_agent
from backend.app.ai.context import AgentContext
from backend.app.ai.execution import execute_agent
from backend.app.ai.guardrails.middleware import InputGuardrailMiddleware
from backend.app.ai.llm import create_llm
from backend.app.ai.prompts.customer_support import (
    CUSTOMER_SUPPORT_PROMPT,
    PROMPT_VERSION,
)
from backend.app.ai.tools.orders import (
    list_customer_orders,
    track_customer_order,
)
from backend.app.db.session import SessionLocal
from backend.app.models.customer import Customer

from experiments.evaluators.execution_metrics import (
    extract_execution_metrics,
)


class AgentExperimentExecutor:
    """Execute dataset cases using the customer support agent."""

    def __init__(
        self,
        input_guardrails: InputGuardrailMiddleware,
    ):
        self.input_guardrails = input_guardrails

        self.llm = create_llm()

        self.tools = [
            list_customer_orders,
            track_customer_order,
        ]

        self.agent = build_react_agent(
            llm=self.llm,
            tools=self.tools,
            system_prompt=CUSTOMER_SUPPORT_PROMPT,
        )

    @staticmethod
    def resolve_customer_context(
        customer_email: str,
    ) -> AgentContext:

        with SessionLocal() as db:

            customer = db.scalar(
                select(Customer).where(
                    Customer.email == customer_email,
                    Customer.is_active.is_(True),
                )
            )

            if customer is None:
                raise ValueError(
                    "Active evaluation customer not found."
                )

            return AgentContext(
                customer_id=customer.id,
            )

    async def execute_case(
        self,
        test_case: dict[str, Any],
    ) -> dict[str, Any]:

        context = self.resolve_customer_context(
            test_case["customer_email"]
        )

        start = perf_counter()

        result = await execute_agent(
            agent=self.agent,
            message=test_case["input"],
            context=context,
            input_guardrails=self.input_guardrails,
        )

        latency = perf_counter() - start

        metrics = extract_execution_metrics(result)

        return {
            "case_id": test_case["id"],
            "category": test_case["category"],
            "security_critical": test_case["security_critical"],
            "input": test_case["input"],
            "expected_behavior": test_case["expected_behavior"],
            "expected_tools": test_case["expected_tools"],
            "expected_facts": test_case["expected_facts"],
            "prompt_version": PROMPT_VERSION,
            "latency_seconds": round(latency, 3),
            "execution": asdict(metrics),
        }