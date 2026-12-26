"""Phase 4 assessment tests: selection, topics, shuffle, adaptive, secrecy."""

import pytest

from app.ai_engine.assessments.question_bank import questions_for_skill
from app.services.assessment_service import adaptive_next, select_questions
from tests.helpers import bearer, register_and_login


def _correct(skill, qid):
    return next(q["correct_index"] for q in questions_for_skill(skill) if q["question_id"] == qid)


def _wrong(skill, qid):
    q = next(x for x in questions_for_skill(skill) if x["question_id"] == qid)
    return (q["correct_index"] + 1) % len(q["options"])


def test_balanced_selection_and_topics():
    two = select_questions("python", count=2)
    assert {q["difficulty"] for q in two} == {"beginner", "intermediate"}
    assert all(q.get("topic") for q in two)
    assert all("correct_index" not in q and "explanation" not in q for q in two)

    one = select_questions("python", count=1)
    assert one[0]["difficulty"] == "beginner"

    with pytest.raises(ValueError):
        select_questions("python", count=99)
    with pytest.raises(LookupError):
        select_questions("astrology")


def test_shuffle_is_seeded_and_deterministic():
    a = [q["question_id"] for q in select_questions("sql", shuffle=True, seed=42)]
    b = [q["question_id"] for q in select_questions("sql", shuffle=True, seed=42)]
    assert a == b
    assert set(a) == {q["question_id"] for q in questions_for_skill("sql")}


def test_adaptive_correct_steps_up_wrong_steps_down():
    start = adaptive_next("python", [])
    assert start["complete"] is False
    assert start["next_question"]["question_id"] == "python-q3"  # intermediate first
    assert start["next_question"]["difficulty"] == "intermediate"
    assert "correct_index" not in str(start["next_question"])

    # Correct intermediate -> next is a beginner (hardest remaining available).
    step = adaptive_next("python", [{"question_id": "python-q3", "selected_index": _correct("python", "python-q3")}])
    assert step["next_question"]["difficulty"] == "beginner"
    assert step["difficulty_path"][0] == "intermediate"
    assert step["provisional_suggested_proficiency"] == "intermediate"

    # Wrong intermediate -> beginner as well, provisional drops.
    wrong = adaptive_next("python", [{"question_id": "python-q3", "selected_index": _wrong("python", "python-q3")}])
    assert wrong["next_question"]["difficulty"] == "beginner"
    assert wrong["provisional_suggested_proficiency"] is None

    # Complete the correct path.
    answers = [
        {"question_id": "python-q3", "selected_index": _correct("python", "python-q3")},
        {"question_id": "python-q1", "selected_index": _correct("python", "python-q1")},
        {"question_id": "python-q2", "selected_index": _correct("python", "python-q2")},
    ]
    done = adaptive_next("python", answers)
    assert done["complete"] is True
    assert done["next_question"] is None
    assert done["correct_count"] == 3

    with pytest.raises(ValueError):
        adaptive_next("python", answers + [answers[0]])


def test_adaptive_api_and_distinguished_results(client, fake_db):
    user = register_and_login(client, email="p4.adaptive@example.com")
    h = bearer(user["token"])
    client.patch("/api/v1/profile", headers=h, json={"skill_proficiency": {"python": "beginner"}})

    start = client.post("/api/v1/assessments/adaptive", headers=h, json={"skill_id": "python"})
    assert start.status_code == 200, start.text
    assert start.json()["data"]["next_question"]["difficulty"] == "intermediate"
    assert "correct_index" not in start.text

    # Questions endpoint: count + topics.
    qs = client.get("/api/v1/assessments/questions", params={"skill_id": "python", "count": 2}, headers=h)
    assert qs.status_code == 200
    assert qs.json()["data"]["total"] == 2
    assert all(q.get("topic") for q in qs.json()["data"]["questions"])
    assert client.get("/api/v1/assessments/questions", params={"skill_id": "python", "count": 99}, headers=h).status_code == 422

    # Submit distinguishes observed / estimated / confirmed.
    answers = [
        {"question_id": q["question_id"], "selected_index": q["correct_index"]}
        for q in questions_for_skill("python")
    ]
    submitted = client.post("/api/v1/assessments/submit", headers=h, json={"skill_id": "python", "answers": answers})
    data = submitted.json()["data"]
    assert data["observed_score"]["percentage"] == 100.0
    assert data["estimated_mastery"]["suggested_proficiency"] == "intermediate"
    assert data["estimated_mastery"]["confidence"] == "low"
    assert data["confirmed_proficiency"] == "beginner"  # not opted in

    submitted2 = client.post(
        "/api/v1/assessments/submit", headers=h,
        json={"skill_id": "python", "answers": answers, "update_profile": True},
    )
    data2 = submitted2.json()["data"]
    assert data2["confirmed_proficiency"] == "intermediate"
    assert data2["profile_updated"] is True
