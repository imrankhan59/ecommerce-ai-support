from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from backend.app.core.exceptions import AppException


def test_http_exception(client: TestClient):
    response = client.get("/api/v1/unknown")

    assert response.status_code == 404

    assert response.json() == {
        "error": {
            "code": "HTTP_404",
            "message": "HTTP request failed.",
        }
    }


def test_application_exception(app: FastAPI):

    @app.get("/test/application-error")
    def application_error():
        raise AppException(
            message="Order not found.",
            code="ORDER_NOT_FOUND",
            status_code=404,
        )

    with TestClient(app) as client:
        response = client.get("/test/application-error")

    assert response.status_code == 404

    assert response.json() == {
        "error": {
            "code": "ORDER_NOT_FOUND",
            "message": "Order not found.",
        }
    }


def test_validation_exception(app: FastAPI):

    class TicketRequest(BaseModel):
        message: str

    @app.post("/test/validation")
    def validation_error(ticket: TicketRequest):
        return ticket

    with TestClient(app) as client:
        response = client.post(
            "/test/validation",
            json={"message": None},
        )

    assert response.status_code == 422

    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Invalid request data.",
        }
    }


def test_unexpected_exception(app: FastAPI):

    @app.get("/test/unexpected-error")
    def unexpected_error():
        raise RuntimeError("Sensitive internal information")

    with TestClient(
        app,
        raise_server_exceptions=False,
    ) as client:
        response = client.get("/test/unexpected-error")

    assert response.status_code == 500

    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred.",
        }
    }

    assert "Sensitive internal information" not in response.text
    