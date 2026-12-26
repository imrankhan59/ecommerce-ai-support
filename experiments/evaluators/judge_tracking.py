from dataclasses import dataclass

from langchain_core.messages import AIMessage


@dataclass(frozen=True)
class JudgeCallRecord:
    requested_model: str
    actual_model: str | None
    call_id: str | None
    latency_seconds: float
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    reasoning_tokens: int | None
    finish_reason: str | None


def extract_judge_call(
    response: AIMessage,
    requested_model: str,
    latency_seconds: float,
) -> JudgeCallRecord:

    metadata = response.response_metadata or {}
    usage = response.usage_metadata or {}
    headers = metadata.get("headers") or {}
    output_details = usage.get("output_token_details") or {}

    return JudgeCallRecord(
        requested_model=requested_model,
        actual_model=metadata.get("model_name"),
        call_id=headers.get("x-request-id"),
        latency_seconds=round(latency_seconds, 3),
        input_tokens=usage.get("input_tokens"),
        output_tokens=usage.get("output_tokens"),
        total_tokens=usage.get("total_tokens"),
        reasoning_tokens=output_details.get("reasoning"),
        finish_reason=metadata.get("finish_reason"),
    )