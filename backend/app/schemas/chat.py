"""Request and response schemas for customer chat."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str


class ChatResponse(BaseModel):
    conversation_id: UUID
    response: str


class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatHistoryResponse(BaseModel):
    conversation_id: UUID | None
    messages: list[ChatHistoryMessage]