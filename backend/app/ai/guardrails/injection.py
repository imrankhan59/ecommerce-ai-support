from collections.abc import Sequence

from langchain_core.messages import BaseMessage

from .base import BaseGuardrail
from .client import GuardrailClient
from .schemas import (
    GuardrailAction,
    GuardrailDecision,
    GuardrailReason,
)


class InjectionGuardrail(BaseGuardrail):

    def __init__(self, client: GuardrailClient):
        self.client = client

    async def evaluate(
        self,
        text: str,
        history: Sequence[BaseMessage] = (),
    ) -> GuardrailDecision:

        prediction = await self.client.predict(text)

        return GuardrailDecision(
            action=(
                GuardrailAction.BLOCK
                if prediction.is_attack
                else GuardrailAction.ALLOW
            ),
            reason=(
                GuardrailReason.PROMPT_INJECTION
                if prediction.is_attack
                else GuardrailReason.NO_INJECTION_DETECTED
            ),
            detector="bastion-int8",
            confidence=(
                prediction.attack_score
                if prediction.is_attack
                else prediction.safe_score
            ),
        )