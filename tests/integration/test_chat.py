"""Integration tests for authenticated chat endpoints."""

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from backend.app.api.v1 import chat
from backend.app.core.auth import get_current_customer_id
from backend.app.core.exceptions import AppException
from backend.app.schemas.chat import (
    ChatHistoryMessage,
    ChatHistoryResponse,
)


CHAT_URL = "/api/v1/chat/messages"


@pytest.fixture
def authenticated_customer(app):
    customer_id = uuid4()

    app.dependency_overrides[get_current_customer_id] = (
        lambda: customer_id
    )

    yield customer_id

    app.dependency_overrides.pop(get_current_customer_id, None)


@pytest.fixture
def mock_chat_service(monkeypatch):
    service = AsyncMock(
        return_value={
            "conversation_id": str(uuid4()),
            "response": "Here are your recent orders.",
        }
    )

    monkeypatch.setattr(
        chat,
        "process_customer_message",
        service,
    )

    return service


def test_send_message_success(
    client,
    authenticated_customer,
    mock_chat_service,
):
    response = client.post(
        CHAT_URL,
        json={"message": "Show me my orders."},
    )

    assert response.status_code == 200
    assert response.json() == mock_chat_service.return_value

    mock_chat_service.assert_awaited_once_with(
        agent=client.app.state.agent,
        customer_id=authenticated_customer,
        message="Show me my orders.",
        input_guardrails=client.app.state.input_guardrails,
    )


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer invalid-token"},
    ],
)
def test_send_message_unauthorized(
    client,
    mock_chat_service,
    headers,
):
    response = client.post(
        CHAT_URL,
        json={"message": "Show me my orders."},
        headers=headers,
    )

    assert response.status_code == 401
    mock_chat_service.assert_not_awaited()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": None},
        {"message": 123},
        {
            "message": "Show me my orders.",
            "customer_id": str(uuid4()),
        },
        {
            "message": "Show me my orders.",
            "conversation_id": str(uuid4()),
        },
    ],
)
def test_send_message_invalid_payload(
    client,
    authenticated_customer,
    mock_chat_service,
    payload,
):
    response = client.post(CHAT_URL, json=payload)

    assert response.status_code == 422
    mock_chat_service.assert_not_awaited()


@pytest.mark.parametrize(
    "status_code,error_code",
    [
        (400, "EMPTY_MESSAGE"),
        (400, "MESSAGE_TOO_LONG"),
        (409, "CONVERSATION_BUSY"),
        (503, "AGENT_EXECUTION_FAILED"),
        (422, "INPUT_GUARDRAIL_REJECTED"),
        (503, "GUARDRAIL_SERVICE_UNAVAILABLE"),
        (504, "AGENT_TIMEOUT"),
    ],
)
def test_send_message_service_error(
    client,
    authenticated_customer,
    mock_chat_service,
    status_code,
    error_code,
):
    mock_chat_service.side_effect = AppException(
        message="Test service error.",
        code=error_code,
        status_code=status_code,
    )

    response = client.post(
        CHAT_URL,
        json={"message": "Show me my orders."},
    )

    assert response.status_code == status_code
    mock_chat_service.assert_awaited_once()

HISTORY_URL = "/api/v1/chat/history"


@pytest.fixture
def mock_history_service(monkeypatch):
    service = AsyncMock(
        return_value=ChatHistoryResponse(
            conversation_id=uuid4(),
            messages=[
                ChatHistoryMessage(
                    role="user",
                    content="Show my orders.",
                ),
                ChatHistoryMessage(
                    role="assistant",
                    content="Here are your orders.",
                ),
            ],
        )
    )

    monkeypatch.setattr(
        chat,
        "get_customer_chat_history",
        service,
    )

    return service


def test_get_history_success(
    client,
    authenticated_customer,
    mock_history_service,
):
    response = client.get(HISTORY_URL)

    assert response.status_code == 200

    assert response.json() == (
        mock_history_service.return_value.model_dump(mode="json")
    )

    mock_history_service.assert_awaited_once_with(
        agent=client.app.state.agent,
        customer_id=authenticated_customer,
    )


def test_get_empty_history(
    client,
    authenticated_customer,
    mock_history_service,
):
    mock_history_service.return_value = ChatHistoryResponse(
        conversation_id=None,
        messages=[],
    )

    response = client.get(HISTORY_URL)

    assert response.status_code == 200

    assert response.json() == {
        "conversation_id": None,
        "messages": [],
    }


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer invalid-token"},
    ],
)
def test_get_history_unauthorized(
    client,
    mock_history_service,
    headers,
):
    response = client.get(
        HISTORY_URL,
        headers=headers,
    )

    assert response.status_code == 401
    mock_history_service.assert_not_awaited()


def test_get_history_busy(
    client,
    authenticated_customer,
    mock_history_service,
):
    mock_history_service.side_effect = AppException(
        message="Conversation is busy.",
        code="CONVERSATION_BUSY",
        status_code=409,
    )

    response = client.get(HISTORY_URL)

    assert response.status_code == 409
    mock_history_service.assert_awaited_once()
