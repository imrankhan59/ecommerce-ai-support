import uuid

import jwt
import pytest

from backend.app.core.config import get_settings
from backend.app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


def test_password_hashing():
    password = "TestPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong-password", hashed)


def test_valid_access_token():
    customer_id = uuid.uuid4()

    token = create_access_token(customer_id)

    assert decode_access_token(token) == customer_id


def test_invalid_access_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid-token")


def test_modified_access_token():
    token = create_access_token(uuid.uuid4())

    header, payload, signature = token.split(".")

    modified_signature = (
        ("A" if signature[0] != "A" else "B")
        + signature[1:]
    )

    modified_token = (
        f"{header}.{payload}.{modified_signature}"
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(modified_token)


def test_expired_access_token():
    settings = get_settings()

    token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "iat": 1000,
            "exp": 2000,
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
        },
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_token_signed_with_wrong_secret():
    token = create_access_token(uuid.uuid4())

    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(
            token,
            "b" * 64,
            algorithms=["HS256"],
            audience=get_settings().jwt_audience,
            issuer=get_settings().jwt_issuer,
        )