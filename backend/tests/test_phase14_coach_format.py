"""Phase 14 tests: AI Career Coach response formatting and RAG output hygiene.

Covers: raw Python dict/internal tokens never in user-facing text, filenames
not shown as conversational text, metadata separated from the answer,
duplicate sentences removed, honest abstention, source metadata preserved,
cross-user isolation (via the Phase 7 ownership flow), and API contract
compatibility. Uses mocked generation units + the FakeDatabase TestClient;
real-MongoDB verification remains gated on the Atlas cluster (Phase 11).
"""

import pytest

from app.ai_engine.rag.generation import _extractive_answer, _sanitize_display_text

BANNED = [
    "learning_tasks",
    "required_skills",
    "skill_proficiency",
    "document_id",
    "chunk_id",
    "source_path",
    "tfidf_vectorizer",
    "DATABASE_NAME",
    "retrieval_status",
    "generation_mode",
    "llm_provider",
    "documents_retrieved",
    ".md",
    ".txt",
    ".pkl",
    '"answer"',
    '"query"',
    "Sources:",
]


def _assert_clean(text: str) -> None:
    for token in BANNED:
        assert token not in text, f"banned internal token leaked into answer: {token!r} in {text!r}"
    assert "{" not in text and "}" not in text
    assert "|" not in text


DIRTY_CHUNKS = [
    {
        "content": (
            '- React (react): reach intermediate, weight 8, prerequisites: html, css, javascript\n'
            '{"skill_id": "react", "learning_tasks": [], "required_skills": ["html"]}\n'
            "Some notes in README.md mention required_skills[] defaults in career_documents.\n"
            "React components let you build reusable user interfaces with props and state.\n"
            "React components let you build reusable user interfaces with props and state.\n"
            "| DATABASE_NAME | careerpilot | Selected on both clients |\n"
            'query="What skills do I need for React?", skill_proficiency={"html": "beginner"}\n'
            "Paths like docs/RAG_DESIGN.md and tfidf_vectorizer.pkl are internal files.\n"
        )
    }
]


def test_dirty_chunks_produce_clean_deduped_answer():
    answer = _extractive_answer("What prerequisites do I need for React?", DIRTY_CHUNKS)
    _assert_clean(answer)
    # Seed requirement line normalized into a readable statement.
    assert "React requires intermediate proficiency; its prerequisites are html, css, javascript." in answer
    # Duplicate sentence appears exactly once.
    assert answer.count("React components let you build reusable user interfaces") == 1
    # Bulleted presentation, no trailing Sources line in the text.
    assert "\n- React requires intermediate proficiency" in answer


def test_chunk_with_only_dirty_content_abstains():
    chunks = [{"content": '{"a": 1}\n| x | y |\nREADME.md required_skills[] learning_tasks[]\n'}]
    assert _extractive_answer("What prerequisites do I need for React?", chunks) == ""


def test_profile_fact_shown_only_when_relevant():
    chunks = [{"content": "React components let you build reusable user interfaces with props and state.\n"}]
    answer = _extractive_answer(
        "What prerequisites do I need for React?",
        chunks,
        profile_facts=["Confirmed skills: react, javascript", "Favourite pasta recipe: spaghetti"],
    )
    assert "From your profile:" in answer
    assert "Confirmed skills" in answer
    assert "pasta" not in answer


def test_sanitize_display_text_strips_debug_and_sources_lines():
    raw = (
        "A clean answer sentence that is long enough to keep.\n"
        "| DATABASE_NAME | careerpilot |\n"
        "required_skills[] should not be shown\n"
        "\nSources: Some Internal Doc § Section"
    )
    cleaned = _sanitize_display_text(raw)
    _assert_clean(cleaned)
    assert "A clean answer sentence" in cleaned


@pytest.fixture
def rag_dir(tmp_path, monkeypatch):
    from app.core.config import settings
    from app.ai_engine.rag.ingest import reset_store_cache

    monkeypatch.setattr(settings, "CHROMA_PERSIST_DIRECTORY", str(tmp_path / "chroma"))
    reset_store_cache()
    yield tmp_path / "chroma"
    reset_store_cache()


def test_chat_end_to_end_clean_response_and_contract(client, rag_dir):
    """Real API path (FakeDatabase): clean text, sources separate, contract intact."""
    from app.ai_engine.rag.ingest import ingest_all

    ingest_all()
    resp = client.post(
        "/api/v1/ai-coach/chat",
        json={"message": "What prerequisites do I need before learning React?"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()

    # Existing contract fields all present, unchanged names/types.
    for field in ("response", "sources", "retrieval_status", "generation_mode", "llm_provider", "documents_retrieved", "confidence"):
        assert field in data, field
    assert data["retrieval_status"] == "ok"
    assert data["sources"], "genuine sources expected for a KB-covered question"
    assert all(s["title"] and s["section"] for s in data["sources"])

    _assert_clean(data["response"])
    # Technical metadata must not be appended to the natural-language answer.
    assert "retrieval: ok" not in data["response"]
    assert "generation: extractive" not in data["response"]


def test_chat_insufficient_evidence_contract(client, rag_dir):
    from app.ai_engine.rag.ingest import ingest_all

    ingest_all()
    resp = client.post(
        "/api/v1/ai-coach/chat",
        json={"message": "How do I bake a sourdough loaf at home?"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["retrieval_status"] == "insufficient_evidence"
    assert data["sources"] == []
    assert data["confidence"] == 0.0
    _assert_clean(data["response"])


def test_chat_empty_message_rejected(client):
    resp = client.post("/api/v1/ai-coach/chat", json={"message": "  "})
    assert resp.status_code == 422
