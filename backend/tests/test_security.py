"""Unit tests for password hashing and JWT primitives (no database)."""

import jwt
import pytest

from app.core import security
from app.core.security import (
    create_access_token,
    decode_access_token,
    get_jwt_secret,
    get_password_hash,
    normalize_email,
    verify_password,
)


def test_password_hash_is_bcrypt_and_verifies():
    hashed = get_password_hash("SecurePass123")
    assert hashed != "SecurePass123"
    assert hashed.startswith("$2")
    assert verify_password("SecurePass123", hashed) is True
    assert verify_password("WrongPass123", hashed) is False


def test_password_hashes_are_salted():
    assert get_password_hash("SecurePass123") != get_password_hash("SecurePass123")


def test_password_over_72_bytes_rejected():
    with pytest.raises(ValueError):
        get_password_hash("a" * 73)
    # verify_password must return False rather than raising for overlong input
    hashed = get_password_hash("SecurePass123")
    assert verify_password("a" * 73, hashed) is False


def test_malformed_hash_returns_false():
    assert verify_password("SecurePass123", "not-a-bcrypt-hash") is False
    assert verify_password("SecurePass123", "") is False


def test_jwt_roundtrip_contains_expected_claims():
    token = create_access_token(subject="507f1f77bcf86cd799439011", email="User@Example.com", token_version=2)
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "507f1f77bcf86cd799439011"
    assert payload["email"] == "user@example.com"
    assert payload["ver"] == 2
    assert payload["type"] == "access"
    assert "exp" in payload and "iat" in payload and "jti" in payload


def test_expired_token_rejected():
    token = create_access_token(subject="user-1", email="u@example.com", expires_minutes=-1)
    assert decode_access_token(token) is None


def test_tampered_and_garbage_tokens_rejected():
    token = create_access_token(subject="user-1", email="u@example.com")
    tampered = token[:-2] + ("AA" if not token.endswith("AA") else "BB")
    assert decode_access_token(tampered) is None
    assert decode_access_token("not.a.jwt") is None
    assert decode_access_token("") is None


def test_token_with_wrong_type_rejected():
    token = jwt.encode(
        {"sub": "user-1", "type": "refresh", "exp": 9999999999},
        get_jwt_secret(),
        algorithm="HS256",
    )
    assert decode_access_token(token) is None


def test_email_normalization():
    assert normalize_email("  Student@Example.COM ") == "student@example.com"
    assert normalize_email("") == ""
