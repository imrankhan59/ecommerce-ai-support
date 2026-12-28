from pydantic import BaseModel, ConfigDict, Field, field_validator


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=4000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Text cannot be empty")
        return value


class PredictionResponse(BaseModel):
    attack_score: float = Field(ge=0, le=1)
    safe_score: float = Field(ge=0, le=1)
    is_attack: bool
    threshold: float
    latency_ms: float = Field(ge=0)