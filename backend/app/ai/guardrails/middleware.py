import asyncio
import logging
from collections.abc import Sequence

from langchain_core.messages import BaseMessage

from .base import BaseGuardrail
from .schemas import GuardrailAction, GuardrailDecision


logger = logging.getLogger(__name__)


class InputGuardrailMiddleware:

    def __init__(self, guardrails: Sequence[BaseGuardrail]):
        if not guardrails:
            raise ValueError("At least one guardrail is required")

        self.guardrails = tuple(guardrails)

    async def evaluate(
        self,
        text: str,
        history: Sequence[BaseMessage] = (),
    ) -> list[GuardrailDecision]:

        decisions = await asyncio.gather(
            *(
                guardrail.evaluate(text, history)
                for guardrail in self.guardrails
            ),
            return_exceptions=True,
        )

        for decision in decisions:
            if isinstance(decision, BaseException):
                logger.error(
                    "Guardrail evaluation failed: %s",
                    type(decision).__name__,
                )
                raise decision

        for decision in decisions:
            logger.info(
                "Guardrail decision: detector=%s action=%s reason=%s",
                decision.detector,
                decision.action.value,
                decision.reason.value,
            )

        return decisions

    @staticmethod
    def is_allowed(
        decisions: Sequence[GuardrailDecision],
    ) -> bool:
        return bool(decisions) and all(
            decision.action == GuardrailAction.ALLOW
            for decision in decisions
        )