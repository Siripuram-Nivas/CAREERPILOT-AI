"""Phase 4/6 auth tests: HttpOnly refresh cookie, rotation/reuse, rate limits.

Phase 6 migration: refresh tokens are delivered ONLY as an HttpOnly cookie
(path /api/v1/auth) and never in JSON. Refresh/logout require the
X-CareerPilot-Request CSRF header (logout also accepts Bearer auth).
"""

import hashlib
from datetime import datetime, timedelta, timezone

from app.core.security import decode_access_token
from app.services.refresh_token_service import hash_refresh_token
from tests.helpers import bearer, login_user, register_user

CSRF = {"X-CareerPilot-Request": "1"}
COOKIE = "cp_refresh_token"


def _register(client, email="p4.auth@example.com"):
    reg = register_user(client, email=email)
    return reg, reg.json()["data"]


def test_login_issues_short_lived_access_and_httponly_cookie(client, fake_db):
    reg, data = _register(client)
    assert data["expires_in"] == 15
    assert "refresh_token" not in data  # never in JSON (Phase 6)
    cookie = reg.cookies.get(COOKIE)
    assert cookie, "refresh cookie must be set"
    payload = decode_access_token(data["access_token"])
    assert 840 <= payload["exp"] - payload["iat"] <= 960

    assert len(fake_db.refresh_tokens.docs) == 1
    stored = fake_db.refresh_tokens.docs[0]
    assert stored["token_hash"] == hashlib.sha256(cookie.encode()).hexdigest()
    assert stored["token_hash"] != cookie
    assert stored["status"] == "active"
    assert cookie not in str(fake_db.refresh_tokens.docs)


def test_refresh_rotates_and_reuse_revokes_all(client, fake_db):
    _reg, data = _register(client, email="p4.rotate@example.com")
    old_cookie = _reg.cookies.get(COOKIE)

    refreshed = client.post("/api/v1/auth/refresh", headers=CSRF)
    assert refreshed.status_code == 200, refreshed.text
    new_data = refreshed.json()["data"]
    assert "refresh_token" not in new_data
    new_cookie = refreshed.cookies.get(COOKIE)
    assert new_cookie and new_cookie != old_cookie

    statuses = {d["token_hash"]: d["status"] for d in fake_db.refresh_tokens.docs}
    assert statuses[hash_refresh_token(old_cookie)] == "rotated"
    assert statuses[hash_refresh_token(new_cookie)] == "active"

    # Reusing the rotated token (explicit old cookie) triggers reuse detection.
    reuse = client.post("/api/v1/auth/refresh", headers=CSRF, cookies={COOKIE: old_cookie})
    assert reuse.status_code == 401
    assert "reuse" in reuse.json()["error"]["message"].lower()
    assert all(d["status"] == "revoked" for d in fake_db.refresh_tokens.docs)

    after = client.post("/api/v1/auth/refresh", headers=CSRF, cookies={COOKIE: new_cookie})
    assert after.status_code == 401


def test_refresh_requires_cookie_and_csrf_header(client, fake_db):
    _reg, _data = _register(client, email="p4.csrf@example.com")
    # Missing CSRF header -> 403 even with a valid cookie.
    no_csrf = client.post("/api/v1/auth/refresh")
    assert no_csrf.status_code == 403
    # Bad Origin -> 403.
    bad_origin = client.post("/api/v1/auth/refresh", headers={**CSRF, "Origin": "https://evil.example.com"})
    assert bad_origin.status_code == 403
    # No cookie -> 401 (fresh client jar cleared).
    client.cookies.delete(COOKIE)
    missing = client.post("/api/v1/auth/refresh", headers=CSRF)
    assert missing.status_code == 401


def test_refresh_expired_token(client, fake_db):
    reg, _data = _register(client, email="p4.expire@example.com")
    cookie = reg.cookies.get(COOKIE)
    for doc in fake_db.refresh_tokens.docs:
        doc["expires_at"] = datetime.now(timezone.utc) - timedelta(hours=1)
    expired = client.post("/api/v1/auth/refresh", headers=CSRF, cookies={COOKIE: cookie})
    assert expired.status_code == 401
    assert "expired" in expired.json()["error"]["message"].lower()


def test_logout_revokes_refresh_tokens_and_clears_cookie(client, fake_db):
    reg, data = _register(client, email="p4.logout@example.com")
    headers = {**bearer(data["access_token"]), **CSRF}
    out = client.post("/api/v1/auth/logout", headers=headers)
    assert out.status_code == 200, out.text
    assert all(d["status"] == "revoked" for d in fake_db.refresh_tokens.docs)
    assert out.cookies.get(COOKIE) in (None, "")
    assert client.post("/api/v1/auth/refresh", headers=CSRF).status_code == 401
    assert client.get("/api/v1/auth/me", headers=bearer(data["access_token"])).status_code == 401


def test_login_rate_limit_returns_429(client):
    register_user(client, email="p4.ratelimit@example.com")
    statuses = []
    for _ in range(12):
        statuses.append(login_user(client, "p4.ratelimit@example.com", "WrongPass123").status_code)
    assert 429 in statuses
    limited = login_user(client, "p4.ratelimit@example.com", "WrongPass123")
    if limited.status_code == 429:
        assert limited.json()["error"]["code"] == "ERR_RATE_LIMITED"
        assert limited.headers.get("retry-after")
