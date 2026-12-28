"""Authenticated customer chat endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Request

from backend.app.core.auth import get_current_customer_id
from backend.app.schemas.chat import (
    ChatHistoryResponse,
    ChatRequest,
    ChatResponse,
)
from backend.app.services.chat import (
    get_customer_chat_history,
    process_customer_message,
)


router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.post("/messages", response_model=ChatResponse)
async def send_message(
    payload: ChatRequest,
    request: Request,
    customer_id: UUID = Depends(get_current_customer_id),
) -> ChatResponse:
    """Process an authenticated customer message."""

    result = await process_customer_message(
        agent=request.app.state.agent,
        customer_id=customer_id,
        message=payload.message,
        input_guardrails=request.app.state.input_guardrails,
    )

    return ChatResponse(**result)


@router.get("/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    request: Request,
    customer_id: UUID = Depends(get_current_customer_id),
) -> ChatHistoryResponse:
    """Retrieve the authenticated customer's conversation history."""

    return await get_customer_chat_history(
        agent=request.app.state.agent,
        customer_id=customer_id,
    )