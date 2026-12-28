"""Common interfaces for replaceable guardrail implementations."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from langchain_core.messages import BaseMessage

from backend.app.ai.guardrails.schemas import GuardrailDecision


class BaseGuardrail(ABC):
    """Contract implemented by all guardrail detectors."""

    @abstractmethod
    async def evaluate(
        self,
        text: str,
        history: Sequence[BaseMessage] = (),
    ) -> GuardrailDecision:
        """Evaluate text and return a standardized decision."""
        raise NotImplementedError