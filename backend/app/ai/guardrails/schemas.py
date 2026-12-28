"""Standard schemas for guardrail decisions."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class GuardrailAction(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"


class GuardrailReason(StrEnum):
    IN_SCOPE = "in_scope"
    PROMPT_INJECTION = "prompt_injection"
    OUT_OF_SCOPE = "out_of_scope"
    UNAUTHORIZED_ACCESS = "unauthorized_access"
    SENSITIVE_DATA = "sensitive_data"
    UNSAFE_OUTPUT = "unsafe_output"
    NO_INJECTION_DETECTED = "no_injection_detected"


class GuardrailDecision(BaseModel):
    """Standard result returned by a guardrail."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    action: GuardrailAction
    reason: GuardrailReason
    detector: str = Field(min_length=1)
    confidence: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
    )