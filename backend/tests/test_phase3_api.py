"""Phase 3 API tests: compatibility, enriched gaps, personalized roadmaps,
progress sync, assessment engine (FastAPI + FakeDatabase, isolated)."""

import asyncio

from bson import ObjectId

from app.ai_engine.agent import CareerCoachAgent
from app.ai_engine.assessments.question_bank import questions_for_skill
from app.ai_engine.recommendations.engine import RecommendationEngine
from app.database.seed_data import career_documents, skill_documents
from tests.helpers import bearer, register_and_login


def load_seed(fake_db):
    async def _load():
        for doc in skill_documents():
            d = dict(doc); d["_id"] = ObjectId()
            await fake_db.skills.insert_one(d)
        for doc in career_documents():
            d = dict(doc); d["_id"] = ObjectId()
            await fake_db.careers.insert_one(d)
    asyncio.run(_load())


def correct_answers(skill):
    return [
        {"question_id": q["question_id"], "selected_index": q["correct_index"]}
        for q in questions_for_skill(skill)
    ]


def wrong_answers(skill):
    return [
        {"question_id": q["question_id"], "selected_index": (q["correct_index"] + 1) % len(q["options"])}
        for q in questions_for_skill(skill)
    ]


def test_recommendations_include_transparent_breakdown(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p3.recs@example.com")
    h = bearer(user["token"])
    client.patch(
        "/api/v1/profile", headers=h,
        json={
            "skill_proficiency": {"python": "intermediate", "sql": "intermediate", "statistics": "advanced"},
            "target_career": "data-analyst",
            "projects": [{"title": "Sales dashboard", "technologies": ["Python"]}],
        },
    )
    resp = client.post("/api/v1/recommendations", headers=h, json={})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    top = data["recommendations"][0]
    assert top["career_id"] == "data-analyst"
    assert top["skill_score"] == 58.7
    assert top["score_breakdown"]["preference"]["score"] == 100.0
    assert top["score_breakdown"]["evidence"]["matched_skill_ids"] == ["python"]
    weights_used = sum(c["weight_used"] for c in top["score_breakdown"].values())
    assert abs(weights_used - 1.0) < 1e-6
    assert top["top_priority_gaps"]
    assert data["algorithm_version"] == "structured-engine-v2"

    # Custom weights: skill-only makes compatibility equal the skill score.
    custom = client.post(
        "/api/v1/recommendations", headers=h,
        json={"weights": {"skill": 1, "preference": 0, "evidence": 0}},
    )
    top_custom = custom.json()["data"]["recommendations"][0]
    assert top_custom["compatibility_score"] == top_custom["skill_score"]
    assert custom.json()["data"]["analysis_id"] != data["analysis_id"]

    bad_weights = client.post(
        "/api/v1/recommendations", headers=h, json={"weights": {"skill": -1}}
    )
    assert bad_weights.status_code == 422


def test_recommendations_update_when_skills_change_and_empty_profile(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p3.update@example.com")
    h = bearer(user["token"])

    empty = client.post("/api/v1/recommendations", headers=h, json={})
    assert empty.status_code == 200
    empty_recs = empty.json()["data"]["recommendations"]
    assert {r["compatibility_score"] for r in empty_recs} == {0.0}
    assert [r["career_id"] for r in empty_recs] == sorted(r["career_id"] for r in empty_recs)

    client.patch("/api/v1/profile", headers=h, json={"skill_proficiency": {"html": "advanced", "css": "advanced", "javascript": "intermediate"}})
    after = client.post("/api/v1/recommendations", headers=h, json={}).json()["data"]
    assert after["recommendations"][0]["career_id"] == "full-stack-developer"
    assert after["recommendations"][0]["compatibility_score"] > 0

    history = client.get("/api/v1/recommendations/history", headers=h).json()["data"]
    assert len(history) >= 3  # flattened per-career entries across both runs
    assert all("compatibility_score" in item for item in history)


def test_career_compatibility_endpoint(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p3.compat@example.com")
    h = bearer(user["token"])
    client.patch("/api/v1/profile", headers=h, json={"skill_proficiency": {"python": "advanced"}})

    resp = client.get("/api/v1/recommendations/data-analyst/compatibility", headers=h)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["career_id"] == "data-analyst"
    assert data["skill_score"] > 0
    assert data["algorithm_version"] == "structured-engine-v2"

    assert client.get("/api/v1/recommendations/data-analyst/compatibility").status_code == 401
    assert client.get("/api/v1/recommendations/nope/compatibility", headers=h).status_code == 404


def test_skill_gaps_enriched_with_weights_and_real_tasks(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p3.gaps@example.com")
    h = bearer(user["token"])
    client.patch("/api/v1/profile", headers=h, json={"skill_proficiency": {"python": "beginner", "statistics": "intermediate"}})

    resp = client.post("/api/v1/skill-gaps/analyze", headers=h, json={"target_career_id": "data-analyst"})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    by_id = {g["skill_id"]: g for g in data["gaps"]}

    stats = by_id["statistics"]
    assert stats["is_met"] is True and stats["priority_score"] == 0.0

    python_gap = by_id["python"]
    assert python_gap["gap_levels"] == 1 and python_gap["severity"] == "low"
    assert python_gap["learning_task_id"] == "da-02-python"
    assert python_gap["recommended_learning_task"] == "Python for data analysis"
    assert python_gap["weight"] == 9

    sql_gap = by_id["sql"]
    assert sql_gap["gap"] == "not_assessed" and sql_gap["priority_score"] > python_gap["priority_score"]
    assert data["priority_gaps"][0] == "sql"
    assert data["summary"]["weighted_gap"] > 0


def test_personalized_roadmap_generation_and_duplicates(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p3.road@example.com")
    h = bearer(user["token"])
    client.patch(
        "/api/v1/profile", headers=h,
        json={"skill_proficiency": {"html": "advanced", "javascript": "advanced", "mongodb": "intermediate"}},
    )
    resp = client.post(
        "/api/v1/roadmaps/generate", headers=h,
        json={"target_career_id": "full-stack-developer", "available_hours_per_week": 10},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    mastered = {t["task_id"] for t in data["already_mastered_tasks"]}
    assert mastered == {"fs-01-html", "fs-03-javascript", "fs-06-mongodb"}
    assert data["phases"] and data["milestones"]
    assert data["total_tasks"] == 5
    assert data["weighted_completion_percentage"] == 0.0
    assert all(t.get("learning_objectives") and t.get("completion_criteria") for t in data["tasks"])

    # Duplicate generation is allowed as a new explicit request; ids differ.
    second = client.post(
        "/api/v1/roadmaps/generate", headers=h,
        json={"target_career_id": "full-stack-developer"},
    )
    assert second.status_code == 200
    assert second.json()["data"]["roadmap_id"] != data["roadmap_id"]
    current = client.get("/api/v1/roadmaps/current", headers=h).json()["data"]
    assert current["roadmap_id"] == second.json()["data"]["roadmap_id"]


def test_progress_syncs_with_roadmap_and_resume_view(client, fake_db):
    load_seed(fake_db)
    alice = register_and_login(client, email="p3.prog.alice@example.com")
    bob = register_and_login(client, email="p3.prog.bob@example.com")
    ah, bh = bearer(alice["token"]), bearer(bob["token"])

    client.post("/api/v1/roadmaps/generate", headers=ah, json={"target_career_id": "full-stack-developer"})

    patched = client.patch(
        "/api/v1/roadmaps/tasks/fs-01-html", headers=ah, json={"completion_status": "complete"}
    )
    assert patched.status_code == 200, patched.text
    pdata = patched.json()["data"]
    assert pdata["completion_percentage"] == 12.5
    assert pdata["progress_id"]
    assert "fs-06-mongodb" in pdata["next_task_ids"]  # phase-1 parallel task now available

    overview = client.get("/api/v1/progress", headers=ah)
    assert overview.status_code == 200
    body = overview.json()
    assert body["summary"]["roadmap_completion_percentage"] == 12.5
    assert body["summary"]["completed_tasks"] == 1
    assert body["summary"]["next_task_ids"]
    assert any(r.get("source") == "roadmap_task_update" for r in body["data"])

    # Progress POST also syncs the roadmap task.
    logged = client.post(
        "/api/v1/progress", headers=ah,
        json={"task_id": "fs-06-mongodb", "completion_status": "in_progress"},
    )
    assert logged.status_code == 200, logged.text
    assert logged.json()["data"]["roadmap_sync"]["updated"] is True
    current = client.get("/api/v1/roadmaps/current", headers=ah).json()["data"]
    status_by_id = {t["task_id"]: t["completion_status"] for t in current["tasks"]}
    assert status_by_id["fs-06-mongodb"] == "in_progress"

    # Invalid status rejected; Bob sees none of Alice's progress.
    assert client.post("/api/v1/progress", headers=ah, json={"task_id": "x", "completion_status": "done"}).status_code == 422
    bob_view = client.get("/api/v1/progress", headers=bh).json()
    assert bob_view["data"] == [] and bob_view["roadmap_progress"] is None
    assert client.get(f"/api/v1/progress/{logged.json()['data']['progress_id']}", headers=bh).status_code == 404


def test_assessment_questions_hide_answers(client, fake_db):
    user = register_and_login(client, email="p3.quiz@example.com")
    h = bearer(user["token"])
    assert client.get("/api/v1/assessments/questions", params={"skill_id": "python"}).status_code == 401
    resp = client.get("/api/v1/assessments/questions", params={"skill_id": "Python"}, headers=h)
    assert resp.status_code == 200, resp.text
    assert "correct_index" not in resp.text
    assert "explanation" not in resp.text
    assert resp.json()["data"]["total"] == 3
    assert client.get("/api/v1/assessments/questions", params={"skill_id": "astrology"}, headers=h).status_code == 404


def test_assessment_submit_scoring_and_profile_update(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p3.submit@example.com")
    h = bearer(user["token"])
    client.patch("/api/v1/profile", headers=h, json={"skill_proficiency": {"javascript": "beginner"}})

    resp = client.post(
        "/api/v1/assessments/submit", headers=h,
        json={"skill_id": "javascript", "answers": correct_answers("javascript")},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()["data"]
    assert data["score"] == 3 and data["max_score"] == 3 and data["percentage"] == 100.0
    assert data["result"] == "pass" and data["suggested_proficiency"] == "intermediate"
    assert data["profile_updated"] is False  # opt-in only
    assert "correct_index" not in resp.text
    assert data["career_recommendations"]
    profile = client.get("/api/v1/profile", headers=h).json()["data"]
    assert profile["skill_proficiency"]["javascript"] == "beginner"

    # Opt-in update raises proficiency.
    resp2 = client.post(
        "/api/v1/assessments/submit", headers=h,
        json={"skill_id": "javascript", "answers": correct_answers("javascript"), "update_profile": True},
    )
    assert resp2.json()["data"]["profile_updated"] is True
    profile2 = client.get("/api/v1/profile", headers=h).json()["data"]
    assert profile2["skill_proficiency"]["javascript"] == "intermediate"

    # Failing attempt never downgrades an existing proficiency.
    client.patch("/api/v1/profile", headers=h, json={"skill_proficiency": {"javascript": "advanced"}})
    resp3 = client.post(
        "/api/v1/assessments/submit", headers=h,
        json={"skill_id": "javascript", "answers": wrong_answers("javascript"), "update_profile": True},
    )
    fail_data = resp3.json()["data"]
    assert fail_data["result"] == "fail" and fail_data["suggested_proficiency"] is None
    assert fail_data["profile_updated"] is False
    profile3 = client.get("/api/v1/profile", headers=h).json()["data"]
    assert profile3["skill_proficiency"]["javascript"] == "advanced"

    # History is owned and private.
    other = register_and_login(client, email="p3.other@example.com")
    assert client.get(f"/api/v1/assessments/{data['assessment_id']}", headers=bearer(other["token"])).status_code == 404
    history = client.get("/api/v1/assessments/history", headers=h).json()
    assert history["total"] == 3
    assert "correct_index" not in client.get("/api/v1/assessments/history", headers=h).text


def test_assessment_invalid_submissions(client, fake_db):
    user = register_and_login(client, email="p3.invalid@example.com")
    h = bearer(user["token"])
    good = correct_answers("python")

    duplicate = client.post("/api/v1/assessments/submit", headers=h, json={"skill_id": "python", "answers": good + [good[0]]})
    assert duplicate.status_code == 422

    missing = client.post("/api/v1/assessments/submit", headers=h, json={"skill_id": "python", "answers": good[:2]})
    assert missing.status_code == 422

    unknown_q = client.post(
        "/api/v1/assessments/submit", headers=h,
        json={"skill_id": "python", "answers": [{"question_id": "python-q99", "selected_index": 0}] + good[1:]},
    )
    assert unknown_q.status_code == 422

    out_of_range = good.copy()
    out_of_range[0] = {"question_id": good[0]["question_id"], "selected_index": 99}
    assert client.post("/api/v1/assessments/submit", headers=h, json={"skill_id": "python", "answers": out_of_range}).status_code == 422

    assert client.post("/api/v1/assessments/submit", headers=h, json={"skill_id": "astrology", "answers": good}).status_code == 404
    assert client.post("/api/v1/assessments/submit", json={"skill_id": "python", "answers": good}).status_code == 401
    assert client.get("/api/v1/assessments/history", headers=h).json()["total"] == 0


def test_agent_and_engine_use_real_scores_not_hardcoded(client, fake_db):
    agent = CareerCoachAgent()
    result = agent.analyze({"skill_proficiency": {"python": "advanced", "sql": "advanced", "statistics": "intermediate"}})
    scores = [r["match_score"] for r in result["recommendations"]]
    assert not all(s == 75 for s in scores)
    assert result["recommendations"][0]["career_id"] == "data-analyst"

    engine = RecommendationEngine()
    engine_result = engine.run({"skill_proficiency": {"html": "beginner"}}, target_careers=["full-stack-developer"])
    assert engine_result["recommendations"][0]["career_id"] == "full-stack-developer"
    assert engine_result["algorithm_version"] == "structured-engine-v2"
