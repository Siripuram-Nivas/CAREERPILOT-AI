"""Authentication tests against FastAPI + in-memory FakeDatabase (isolated)."""

from app.core.security import create_access_token, verify_password
from tests.helpers import bearer, login_user, register_user


def test_register_success_creates_user_and_profile(client, fake_db):
    response = register_user(
        client,
        email="  New.Student@Example.COM ",
        full_name="New Student",
        college="Example University",
        education_level="undergrad",
        academic_branch="CSE",
    )
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["expires_in"] > 0
    assert data["profile_created"] is True
    assert data["user"]["email"] == "new.student@example.com"
    assert data["user"]["full_name"] == "New Student"
    assert data["user"]["is_active"] is True

    # No password hash / plaintext password anywhere in the response.
    text = response.text.lower()
    assert "password_hash" not in text
    assert "securepass123" not in text
    assert "password" not in data["user"]

    # User persisted with a bcrypt hash, never plaintext.
    assert len(fake_db.users.docs) == 1
    user_doc = fake_db.users.docs[0]
    assert user_doc["email"] == "new.student@example.com"
    assert user_doc["password_hash"] != "SecurePass123"
    assert verify_password("SecurePass123", user_doc["password_hash"]) is True
    assert "password" not in user_doc

    # Exactly one associated profile, linked by ObjectId.
    assert len(fake_db.student_profiles.docs) == 1
    profile = fake_db.student_profiles.docs[0]
    assert profile["user_id"] == user_doc["_id"]
    assert profile["email"] == "new.student@example.com"
    assert profile["college"] == "Example University"
    assert profile["education_level"] == "undergrad"
    assert profile["academic_branch"] == "CSE"
    assert "password_hash" not in profile


def test_duplicate_email_rejected_case_insensitive(client, fake_db):
    register_user(client, email="dup@example.com")
    response = register_user(client, email="DUP@Example.com", expect_status=409)
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ERR_CONFLICT"
    assert "already registered" in body["error"]["message"].lower()
    assert len(fake_db.users.docs) == 1
    assert len(fake_db.student_profiles.docs) == 1


def test_invalid_email_rejected(client, fake_db):
    response = register_user(client, email="not-an-email", expect_status=422)
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ERR_VALIDATION"
    assert any("email" in d["field"] for d in body["error"]["details"])
    assert len(fake_db.users.docs) == 0


def test_weak_passwords_rejected(client, fake_db):
    weak_passwords = ["short1", "alllettersonly", "12345678", "abc123", "        "]
    for password in weak_passwords:
        response = register_user(
            client, email=f"weak{len(password)}@example.com", password=password, expect_status=422
        )
        assert response.json()["error"]["code"] == "ERR_VALIDATION"
    assert len(fake_db.users.docs) == 0


def test_missing_fields_and_confirm_mismatch_rejected(client, fake_db):
    # Missing password
    resp = client.post("/api/v1/auth/register", json={"full_name": "A", "email": "a@example.com"})
    assert resp.status_code == 422
    # Missing email
    resp = client.post("/api/v1/auth/register", json={"full_name": "A", "password": "SecurePass123"})
    assert resp.status_code == 422
    # Missing full name
    resp = client.post("/api/v1/auth/register", json={"email": "a@example.com", "password": "SecurePass123"})
    assert resp.status_code == 422
    # confirm_password mismatch
    resp = register_user(
        client, email="a@example.com", confirm_password="DifferentPass123", expect_status=422
    )
    assert any("match" in d["message"].lower() for d in resp.json()["error"]["details"])
    assert len(fake_db.users.docs) == 0


def test_extra_fields_rejected_on_register(client):
    resp = register_user(client, email="extra@example.com", role="admin", expect_status=422)
    assert resp.json()["error"]["code"] == "ERR_VALIDATION"


def test_login_success_returns_valid_jwt(client):
    register_user(client, email="login@example.com", password="SecurePass123")
    response = login_user(client, "LOGIN@example.com", "SecurePass123")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    data = body["data"]
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["email"] == "login@example.com"
    assert "password_hash" not in response.text

    from app.core.security import decode_access_token
    payload = decode_access_token(data["access_token"])
    assert payload is not None
    assert payload["sub"] == data["user"]["id"]


def test_login_incorrect_password_and_unknown_account_same_error(client):
    register_user(client, email="known@example.com", password="SecurePass123")
    wrong = login_user(client, "known@example.com", "WrongPass123")
    unknown = login_user(client, "nobody@example.com", "WrongPass123")
    assert wrong.status_code == 401
    assert unknown.status_code == 401
    assert wrong.json()["error"] == unknown.json()["error"]
    assert wrong.json()["error"]["code"] == "ERR_UNAUTHORIZED"


def test_inactive_user_cannot_login_or_use_token(client, fake_db):
    reg = register_user(client, email="inactive@example.com", password="SecurePass123")
    user_id = reg.json()["data"]["user"]["id"]
    # Deactivate directly in fake DB (no API to deactivate)
    for doc in fake_db.users.docs:
        if str(doc["_id"]) == user_id:
            doc["is_active"] = False

    login = login_user(client, "inactive@example.com", "SecurePass123")
    assert login.status_code == 401
    assert login.json()["error"]["message"] == "Incorrect email or password"

    token = create_access_token(subject=user_id, email="inactive@example.com", token_version=0)
    resp = client.get("/api/v1/auth/me", headers=bearer(token))
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "ERR_FORBIDDEN"


def test_me_requires_valid_token(client):
    no_header = client.get("/api/v1/auth/me")
    assert no_header.status_code == 401
    assert no_header.json()["success"] is False
    assert no_header.json()["error"]["code"] == "ERR_UNAUTHORIZED"
    assert "bearer" in no_header.headers.get("www-authenticate", "").lower()

    bad = client.get("/api/v1/auth/me", headers=bearer("invalid.token.value"))
    assert bad.status_code == 401

    wrong_scheme = client.get("/api/v1/auth/me", headers={"Authorization": "Basic abc"})
    assert wrong_scheme.status_code == 401

    missing_token = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer "})
    assert missing_token.status_code == 401


def test_expired_token_rejected(client):
    reg = register_user(client, email="expired@example.com")
    user_id = reg.json()["data"]["user"]["id"]
    token = create_access_token(subject=user_id, email="expired@example.com", expires_minutes=-1)
    resp = client.get("/api/v1/auth/me", headers=bearer(token))
    assert resp.status_code == 401
    assert resp.json()["error"]["message"] == "Invalid or expired token"


def test_me_returns_user_and_profile_without_secrets(client):
    reg = register_user(client, email="me@example.com", full_name="Me Student")
    token = reg.json()["data"]["access_token"]
    resp = client.get("/api/v1/auth/me", headers=bearer(token))
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["user"]["email"] == "me@example.com"
    assert body["data"]["profile"]["full_name"] == "Me Student"
    assert body["data"]["profile"]["email"] == "me@example.com"
    assert "password_hash" not in resp.text
    assert "jwt_token_version" not in resp.text


def test_logout_revokes_tokens_and_relogin_works(client, fake_db):
    reg = register_user(client, email="logout@example.com", password="SecurePass123")
    token = reg.json()["data"]["access_token"]
    user_id = reg.json()["data"]["user"]["id"]

    assert client.get("/api/v1/auth/me", headers=bearer(token)).status_code == 200

    logout = client.post("/api/v1/auth/logout", headers=bearer(token))
    assert logout.status_code == 200
    assert logout.json()["data"]["tokens_revoked"] is True

    revoked = client.get("/api/v1/auth/me", headers=bearer(token))
    assert revoked.status_code == 401
    assert revoked.json()["error"]["message"] == "Token has been revoked"

    user_doc = next(d for d in fake_db.users.docs if str(d["_id"]) == user_id)
    assert user_doc["jwt_token_version"] == 1

    relogin = login_user(client, "logout@example.com", "SecurePass123")
    assert relogin.status_code == 200
    new_token = relogin.json()["data"]["access_token"]
    assert new_token != token
    assert client.get("/api/v1/auth/me", headers=bearer(new_token)).status_code == 200


def test_logout_requires_authentication(client):
    resp = client.post("/api/v1/auth/logout")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "ERR_UNAUTHORIZED"


def test_profile_creation_failure_rolls_back_user(client, fake_db, monkeypatch):
    from app.api.v1 import auth as auth_module

    async def broken_create_profile(*args, **kwargs):
        raise RuntimeError("simulated profile failure")

    monkeypatch.setattr(auth_module, "create_profile_for_user", broken_create_profile)
    resp = register_user(client, email="rollback@example.com", expect_status=None)
    assert resp.status_code == 500
    assert resp.json()["error"]["code"] == "ERR_INTERNAL"
    assert "RuntimeError" not in resp.text
    # Compensating rollback removed the user.
    assert len(fake_db.users.docs) == 0
    assert len(fake_db.student_profiles.docs) == 0
