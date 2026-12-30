"""Phase 8 ops tests: health/readiness, LLM gating, config defaults."""

import os

import pytest

from app import main as main_module
from app.core.config import settings


def test_liveness_needs_no_dependencies(client):
    resp = client.get("/api/v1/health/live")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_readiness_reports_components_without_secrets(client, monkeypatch):
    async def fake_ping():
        return True

    monkeypatch.setattr(main_module, "ping_database", fake_ping)
    resp = client.get("/api/v1/health/ready")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ready"
    assert body["database"]["status"] == "connected"
    assert "vector_store" in body and "llm" in body
    # No credential material anywhere in the payload.
    text = resp.text.lower()
    assert "mongodb" not in text and "secret" not in text and "api_key" not in text


def test_readiness_not_ready_when_db_down(client, monkeypatch):
    async def fake_ping():
        return False

    monkeypatch.setattr(main_module, "ping_database", fake_ping)
    resp = client.get("/api/v1/health/ready")
    assert resp.status_code == 503
    assert resp.json()["status"] == "not_ready"


def test_cookie_and_runtime_defaults():
    # Production runtime is pinned to 3.12 in Docker/CI; defaults are dev-safe.
    assert settings.COOKIE_SAMESITE in {"lax", "strict", "none"}
    assert settings.REFRESH_COOKIE_PATH == "/api/v1/auth"
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 15
    assert settings.RAG_TOP_K >= 1


@pytest.mark.skipif(
    not (os.environ.get("LLM_PROVIDER") == "openai" and os.environ.get("LLM_API_KEY")),
    reason="Real LLM verification requires LLM_PROVIDER=openai + LLM_API_KEY",
)
def test_real_llm_generation_when_configured():
    from app.ai_engine.rag.generation import answer_question

    result = answer_question("What prerequisites do I need before learning React?")
    assert result["generation_mode"] == "llm"
    assert result["sources"]


def test_secure_cookie_flags_when_configured(client, fake_db, monkeypatch):
    """With COOKIE_SECURE=true the refresh cookie carries Secure+HttpOnly+Path."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "COOKIE_SECURE", True)
    monkeypatch.setattr(settings, "COOKIE_SAMESITE", "none")
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Prod Cookie", "email": "prod.cookie@example.com", "password": "SecurePass123"},
    )
    assert resp.status_code == 201
    set_cookie = resp.headers.get("set-cookie", "")
    assert "cp_refresh_token=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "Secure" in set_cookie
    assert "samesite=none" in set_cookie.lower()
    assert "Path=/api/v1/auth" in set_cookie


def test_chroma_persistence_across_reopen(tmp_path, monkeypatch):
    """Ingest, drop in-process caches, reopen the same store: data survives."""
    from app.core.config import settings
    from app.ai_engine.rag.ingest import ingest_all, index_stats, reset_store_cache
    from app.ai_engine.rag.generation import retrieve

    monkeypatch.setattr(settings, "CHROMA_PERSIST_DIRECTORY", str(tmp_path / "chroma"))
    reset_store_cache()
    stats = ingest_all()
    assert stats["chunks"] > 0
    reset_store_cache()  # simulate process restart (fresh client objects)

    after = index_stats()
    assert after["chunks"] == stats["chunks"]
    hits = retrieve("What prerequisites do I need before learning React?", k=2)
    assert hits and hits[0]["document_id"]
