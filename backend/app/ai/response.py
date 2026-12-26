"""Extract customer-facing responses from agent state."""

from langchain_core.messages import AIMessage

from backend.app.core.exceptions import AppException


def extract_final_response(result: dict) -> str:
    """Extract the final assistant text from a completed execution."""

    messages = result.get("messages", [])

    if messages:
        final_message = messages[-1]

        if (
            isinstance(final_message, AIMessage)
            and not final_message.tool_calls
        ):
            response = final_message.text.strip()

            if response:
                return response

    raise AppException(
        message="The assistant could not generate a response.",
        code="INVALID_AGENT_RESPONSE",
        status_code=503,
    )