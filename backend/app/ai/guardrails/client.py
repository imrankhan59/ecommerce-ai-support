import logging

import httpx
from pydantic import BaseModel, Field, ValidationError


logger = logging.getLogger(__name__)


class GuardrailServiceError(RuntimeError):
    pass


class GuardrailInputError(ValueError):
    pass


class InjectionPrediction(BaseModel):
    attack_score: float = Field(ge=0, le=1)
    safe_score: float = Field(ge=0, le=1)
    is_attack: bool
    threshold: float = Field(gt=0, lt=1)
    latency_ms: float = Field(ge=0)


class GuardrailClient:

    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def predict(self, text: str) -> InjectionPrediction:
        try:
            response = await self.client.post(
                "/api/v1/predict",
                json={"text": text},
            )

            if response.status_code == 422:
                raise GuardrailInputError(
                    "Message rejected by guardrail validation"
                )

            response.raise_for_status()

            return InjectionPrediction.model_validate(
                response.json()
            )

        except (httpx.HTTPError, ValidationError, ValueError) as exc:
            if isinstance(exc, GuardrailInputError):
                raise

            logger.error(
                "Guardrail request failed: %s",
                type(exc).__name__,
            )

            raise GuardrailServiceError(
                "Guardrail service unavailable"
            ) from exc