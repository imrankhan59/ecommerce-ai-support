"""Extract customer-visible messages from agent memory."""

from collections.abc import Sequence

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
)

from backend.app.schemas.chat import ChatHistoryMessage


def extract_visible_messages(
    messages: Sequence[BaseMessage],
) -> list[ChatHistoryMessage]:
    """Return only customer messages and final assistant responses."""

    history: list[ChatHistoryMessage] = []

    for message in messages:
        if isinstance(message, HumanMessage):
            role = "user"

        elif isinstance(message, AIMessage):
            if message.tool_calls or message.invalid_tool_calls:
                continue

            role = "assistant"

        else:
            continue

        content = message.text.strip()

        if content:
            history.append(
                ChatHistoryMessage(
                    role=role,
                    content=content,
                )
            )

    return history