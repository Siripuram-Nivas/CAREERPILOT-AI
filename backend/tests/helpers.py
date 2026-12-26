"""Shared helper functions for tests."""

from typing import Any, Dict, Optional

DEFAULT_PASSWORD = "SecurePass123"


def register_user(
    client,
    email: str = "student@example.com",
    password: str = DEFAULT_PASSWORD,
    full_name: str = "Test Student",
    expect_status: int = 201,
    **extra: Any,
):
    payload: Dict[str, Any] = {
        "full_name": full_name,
        "email": email,
        "password": password,
    }
    payload.update(extra)
    response = client.post("/api/v1/auth/register", json=payload)
    if expect_status is not None:
        assert response.status_code == expect_status, response.text
    return response


def login_user(client, email: str, password: str):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def bearer(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def register_and_login(client, email: str = "student@example.com", **kwargs) -> Dict[str, Any]:
    register_resp = register_user(client, email=email, **kwargs)
    data = register_resp.json()["data"]
    return {
        "token": data["access_token"],
        "user_id": data["user"]["id"],
        "email": data["user"]["email"],
        "register_response": register_resp,
    }
