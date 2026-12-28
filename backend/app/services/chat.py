"""Coordinate customer conversations and agent execution."""

import logging
from uuid import UUID

from anyio import to_thread
from langgraph.graph.state import CompiledStateGraph

from backend.app.ai.context import AgentContext
from backend.app.ai.execution import execute_agent
from backend.app.ai.guardrails.middleware import InputGuardrailMiddleware
from backend.app.ai.memory.history import extract_visible_messages
from backend.app.ai.memory.locking import acquire_customer_lock
from backend.app.ai.response import extract_final_response
from backend.app.ai.validation import validate_message
from backend.app.db.session import SessionLocal
from backend.app.schemas.chat import ChatHistoryResponse
from backend.app.services.conversations import (
    get_active_conversation,
    get_or_create_conversation,
)


logger = logging.getLogger(__name__)


def prepare_conversation(customer_id: UUID) -> UUID:
    """Prepare a conversation and commit the transaction."""

    with SessionLocal.begin() as db:
        conversation = get_or_create_conversation(
            db=db,
            customer_id=customer_id,
        )

        return conversation.id


async def process_customer_message(
    agent: CompiledStateGraph,
    customer_id: UUID,
    message: str,
    *,
    input_guardrails: InputGuardrailMiddleware,
) -> dict:
    """Execute a customer message with isolated persistent memory."""

    message = validate_message(message)

    async with acquire_customer_lock(customer_id):

        conversation_id = await to_thread.run_sync(
            prepare_conversation,
            customer_id,
        )

        context = AgentContext(
            customer_id=customer_id,
        )

        result = await execute_agent(
            agent=agent,
            message=message,
            context=context,
            thread_id=conversation_id,
            input_guardrails=input_guardrails,
        )

        response = extract_final_response(result)

        logger.info("Customer message processed successfully")

        return {
            "conversation_id": str(conversation_id),
            "response": response,
        }


def find_active_conversation_id(
    customer_id: UUID,
) -> UUID | None:
    """Find an unexpired conversation without updating activity."""

    with SessionLocal() as db:
        conversation = get_active_conversation(
            db=db,
            customer_id=customer_id,
        )

        if conversation is None:
            return None

        return conversation.id


async def get_customer_chat_history(
    agent: CompiledStateGraph,
    customer_id: UUID,
) -> ChatHistoryResponse:
    """Retrieve the authenticated customer's visible chat history."""

    async with acquire_customer_lock(customer_id):

        conversation_id = await to_thread.run_sync(
            find_active_conversation_id,
            customer_id,
        )

        if conversation_id is None:
            return ChatHistoryResponse(
                conversation_id=None,
                messages=[],
            )

        state = await agent.aget_state(
            config={
                "configurable": {
                    "thread_id": str(conversation_id),
                }
            }
        )

        messages = extract_visible_messages(
            state.values.get("messages", [])
        )

        return ChatHistoryResponse(
            conversation_id=conversation_id,
            messages=messages,
        )