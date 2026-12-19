import uuid
from unittest.mock import MagicMock

import pytest

from backend.app.core.security import (
    create_access_token,
    hash_password,
)
from backend.app.db.session import get_db
from backend.app.models.customer import Customer


@pytest.fixture
def customer():
    return Customer(
        id=uuid.uuid4(),
        full_name="Test Customer",
        email="customer001@example.com",
        password_hash=hash_password("TestPassword123!"),
        is_active=True,
    )


@pytest.fixture
def mock_db(app, customer):
    db = MagicMock()

    db.scalar.return_value = customer
    db.get.return_value = customer

    app.dependency_overrides[get_db] = lambda: db

    yield db

    app.dependency_overrides.pop(get_db, None)


def test_successful_login(client, mock_db):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "customer001@example.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_incorrect_password(client, mock_db):
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "customer001@example.com",
            "password": "wrong-password",
        },
    )

    assert response.status_code == 401


def test_nonexistent_customer(client, mock_db):
    mock_db.scalar.return_value = None

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 401


def test_authenticated_customer(client, mock_db, customer):
    token = create_access_token(customer.id)

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(customer.id)
    assert "password_hash" not in response.json()

    mock_db.get.assert_called_once_with(Customer, customer.id)


def test_missing_token(client, mock_db):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_invalid_token(client, mock_db):
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_inactive_customer(client, mock_db, customer):
    customer.is_active = False

    token = create_access_token(customer.id)

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401