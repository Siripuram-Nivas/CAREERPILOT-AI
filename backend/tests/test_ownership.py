"""Ownership tests for skill gaps, recommendations, roadmaps, assessments and progress.

All tests use FastAPI + FakeDatabase (isolated); no real MongoDB required.
"""

import asyncio

from bson import ObjectId

from app.database.seed_data import career_documents, skill_documents
from tests.helpers import bearer, register_and_login


def load_seed(fake_db):
    async def _load():
        for doc in skill_documents():
            d = dict(doc)
            d["_id"] = ObjectId()
            await fake_db.skills.insert_one(d)
        for doc in career_documents():
            d = dict(doc)
            d["_id"] = ObjectId()
            await fake_db.careers.insert_one(d)

    asyncio.run(_load())


def test_skill_gap_analysis_uses_only_authenticated_users_profile(client, fake_db):
    load_seed(fake_db)
    alice = register_and_login(client, email="alice.skills@example.com")
    bob = register_and_login(client, email="bob.skills@example.com")
    alice_h = bearer(alice["token"])
    bob_h = bearer(bob["token"])

    # Alice has strong Python; Bob has strong SQL.
    client.patch(
        "/api/v1/profile",
        headers=alice_h,
        json={"skill_proficiency": {"python": "advanced", "sql": "beginner"}},
    )
    client.patch(
        "/api/v1/profile",
        headers=bob_h,
        json={"skill_proficiency": {"sql": "advanced"}},
    )

    # Unauthenticated request rejected.
    assert (
        client.post(
            "/api/v1/skill-gaps/analyze", json={"target_career_id": "data-analyst"}
        ).status_code
        == 401
    )

    alice_resp = client.post(
        "/api/v1/skill-gaps/analyze",
        headers=alice_h,
        json={"target_career_id": "data-analyst", "user_id": bob["user_id"]},
    )
    assert alice_resp.status_code == 200, alice_resp.text
    alice_data = alice_resp.json()["data"]
    assert alice_data["student_skills"] == {"python": "advanced", "sql": "beginner"}
    assert "python" not in {
        g["skill_id"] for g in alice_data["gaps"] if g["priority"] == "high"
    }

    bob_resp = client.post(
        "/api/v1/skill-gaps/analyze",
        headers=bob_h,
        json={"target_career_id": "data-analyst"},
    )
    assert bob_resp.status_code == 200
    bob_data = bob_resp.json()["data"]
    # Bob never sees Alice's profile skills.
    assert bob_data["student_skills"] == {"sql": "advanced"}
    assert bob_data["summary"]["skills_met"] == 1
    assert bob_data["summary"]["total_skills"] == 6

    missing = client.post(
        "/api/v1/skill-gaps/analyze",
        headers=alice_h,
        json={"target_career_id": "does-not-exist"},
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "ERR_NOT_FOUND"

    bad = client.post("/api/v1/skill-gaps/analyze", headers=alice_h, json={})
    assert bad.status_code == 400


def test_recommendations_use_own_profile_and_history_is_private(client, fake_db):
    load_seed(fake_db)
    alice = register_and_login(client, email="alice.recs@example.com")
    bob = register_and_login(client, email="bob.recs@example.com")
    alice_h = bearer(alice["token"])
    bob_h = bearer(bob["token"])

    client.patch(
        "/api/v1/profile",
        headers=alice_h,
        json={
            "skill_proficiency": {
                "python": "intermediate",
                "sql": "intermediate",
                "statistics": "advanced",
            }
        },
    )
    client.patch(
        "/api/v1/profile",
        headers=bob_h,
        json={"skill_proficiency": {"html": "advanced", "css": "advanced"}},
    )

    assert client.post("/api/v1/recommendations", json={}).status_code == 401
    assert client.get("/api/v1/recommendations/history").status_code == 401

    # Client tries to impersonate Bob via user_id/student_id: must be ignored.
    resp = client.post(
        "/api/v1/recommendations",
        headers=alice_h,
        json={
            "user_id": bob["user_id"],
            "student_id": bob["user_id"],
            "target_preferences": ["Data Analyst"],
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert [r["career_id"] for r in data["recommendations"]] == ["data-analyst"]
    rec = data["recommendations"][0]
    assert set(rec["matched_skills"]) == {"python", "sql", "statistics"}
    assert rec["match_score"] > 0
    assert rec["is_demonstration_data"] is True

    # History record is bound to Alice's ObjectId, not the supplied id.
    history_docs = fake_db.recommendation_history.docs
    assert len(history_docs) == 1
    assert history_docs[0]["student_id"] == ObjectId(alice["user_id"])
    assert history_docs[0]["student_id"] != ObjectId(bob["user_id"])
    assert history_docs[0]["analysis_id"] == data["analysis_id"]

    # Alias path /generate works for Bob and returns all 3 careers ranked.
    bob_resp = client.post(
        "/api/v1/recommendations/generate", headers=bob_h, json={}
    )
    assert bob_resp.status_code == 200, bob_resp.text
    bob_recs = bob_resp.json()["data"]["recommendations"]
    assert {r["career_id"] for r in bob_recs} == {
        "full-stack-developer",
        "data-analyst",
        "ai-ml-engineer",
    }
    scores = [r["match_score"] for r in bob_recs]
    assert scores == sorted(scores, reverse=True)
    fullstack = next(r for r in bob_recs if r["career_id"] == "full-stack-developer")
    assert set(fullstack["matched_skills"]) == {"html", "css"}

    # History is private: each user sees only their own entries.
    alice_history = client.get(
        "/api/v1/recommendations/history", headers=alice_h
    ).json()["data"]
    bob_history = client.get(
        "/api/v1/recommendations/history", headers=bob_h
    ).json()["data"]
    assert len(alice_history) == 1
    assert alice_history[0]["career_id"] == "data-analyst"
    assert alice_history[0]["analysis_id"] == data["analysis_id"]
    assert len(bob_history) == 3
    assert {h["analysis_id"] for h in bob_history} == {
        bob_resp.json()["data"]["analysis_id"]
    }

    invalid = client.post(
        "/api/v1/recommendations",
        headers=alice_h,
        json={"target_preferences": ["Astronaut"]},
    )
    assert invalid.status_code == 400


def test_roadmaps_are_user_scoped_and_task_updates_work(client, fake_db):
    load_seed(fake_db)
    alice = register_and_login(client, email="alice.road@example.com")
    bob = register_and_login(client, email="bob.road@example.com")
    alice_h = bearer(alice["token"])
    bob_h = bearer(bob["token"])

    assert client.post("/api/v1/roadmaps/generate", json={}).status_code == 401
    assert client.get("/api/v1/roadmaps/current").status_code == 401

    # No roadmap yet -> empty structure.
    empty = client.get("/api/v1/roadmaps/current", headers=alice_h)
    assert empty.status_code == 200
    assert empty.json()["data"]["tasks"] == []
    assert empty.json()["data"]["roadmap_id"] == ""

    resp = client.post(
        "/api/v1/roadmaps/generate",
        headers=alice_h,
        json={
            "target_career_id": "full-stack-developer",
            "available_hours_per_week": 10,
            "student_id": bob["user_id"],
        },
    )
    assert resp.status_code == 200, resp.text
    roadmap = resp.json()["data"]
    assert roadmap["target_career"] == "full-stack-developer"
    assert roadmap["roadmap_name"] == "Full Stack Developer Roadmap"
    assert len(roadmap["tasks"]) == 8
    assert roadmap["total_tasks"] == 8
    assert roadmap["completion_percentage"] == 0
    assert roadmap["total_estimated_hours"] == 134
    task = roadmap["tasks"][0]
    assert task["task_id"] == "fs-01-html"
    assert task["prerequisite_task_ids"] == []
    assert task["estimated_weeks"] == 0.8
    roadmap_id = roadmap["roadmap_id"]

    # Stored document is owned by Alice despite the client-supplied student_id.
    stored = next(d for d in fake_db.roadmaps.docs if d["roadmap_id"] == roadmap_id)
    assert stored["student_id"] == ObjectId(alice["user_id"])
    assert stored["created_by"] == ObjectId(alice["user_id"])

    # Bob cannot read or generate/update Alice's roadmap.
    assert client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=bob_h).status_code == 404
    assert (
        client.get(f"/api/v1/roadmaps/{roadmap_id}", headers=alice_h).status_code == 200
    )
    bob_patch = client.patch(
        "/api/v1/roadmaps/tasks/fs-01-html",
        headers=bob_h,
        json={"completion_status": "complete"},
    )
    assert bob_patch.status_code == 404

    # Alice marks a task complete.
    patch = client.patch(
        "/api/v1/roadmaps/tasks/fs-01-html",
        headers=alice_h,
        json={"completion_status": "complete"},
    )
    assert patch.status_code == 200, patch.text
    pdata = patch.json()["data"]
    assert pdata["task_id"] == "fs-01-html"
    assert pdata["completion_status"] == "complete"
    assert pdata["completed_tasks"] == 1
    assert pdata["completion_percentage"] == 12.5

    current = client.get("/api/v1/roadmaps/current", headers=alice_h).json()["data"]
    assert current["roadmap_id"] == roadmap_id
    statuses = {t["task_id"]: t["completion_status"] for t in current["tasks"]}
    assert statuses["fs-01-html"] == "complete"
    assert statuses["fs-02-css"] == "not_started"

    # Invalid status and unknown task are rejected; invalid career is 404.
    bad_status = client.patch(
        "/api/v1/roadmaps/tasks/fs-01-html",
        headers=alice_h,
        json={"completion_status": "done"},
    )
    assert bad_status.status_code == 422
    unknown_task = client.patch(
        "/api/v1/roadmaps/tasks/nope",
        headers=alice_h,
        json={"completion_status": "complete"},
    )
    assert unknown_task.status_code == 404
    bad_career = client.post(
        "/api/v1/roadmaps/generate",
        headers=alice_h,
        json={"target_career_id": "astronaut"},
    )
    assert bad_career.status_code == 404

    # Bob's own roadmap is separate and unaffected by Alice's task update.
    bob_resp = client.post(
        "/api/v1/roadmaps/generate",
        headers=bob_h,
        json={"target_career_id": "full-stack-developer"},
    )
    assert bob_resp.status_code == 200
    bob_roadmap = bob_resp.json()["data"]
    assert bob_roadmap["roadmap_id"] != roadmap_id
    assert bob_roadmap["completion_percentage"] == 0
    bob_current = client.get("/api/v1/roadmaps/current", headers=bob_h).json()["data"]
    assert bob_current["completed_tasks"] == 0
    alice_current = client.get("/api/v1/roadmaps/current", headers=alice_h).json()["data"]
    assert alice_current["completed_tasks"] == 1


def test_assessments_are_user_scoped(client, fake_db):
    alice = register_and_login(client, email="alice.assess@example.com")
    bob = register_and_login(client, email="bob.assess@example.com")
    alice_h = bearer(alice["token"])
    bob_h = bearer(bob["token"])

    assert client.get("/api/v1/assessments").status_code == 401
    assert client.get("/api/v1/assessments/history").status_code == 401
    assert client.post("/api/v1/assessments", json={}).status_code == 401

    # Client-supplied student_id is ignored; ownership comes from the JWT.
    created = client.post(
        "/api/v1/assessments",
        headers=alice_h,
        json={
            "student_id": bob["user_id"],
            "user_id": bob["user_id"],
            "assessment_type": "coding_challenge",
            "skill_id": "JavaScript",
            "score": 85,
            "max_score": 100,
            "result": "pass",
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()["data"]
    assessment_id = body["assessment_id"]
    assert body["recorded_at"]

    stored = next(d for d in fake_db.assessments.docs if d["assessment_id"] == assessment_id)
    assert stored["student_id"] == ObjectId(alice["user_id"])
    assert stored["skill_id"] == "javascript"

    # Bob cannot read Alice's assessment or see it in his lists.
    assert (
        client.get(f"/api/v1/assessments/{assessment_id}", headers=bob_h).status_code
        == 404
    )
    bob_history = client.get("/api/v1/assessments/history", headers=bob_h).json()
    assert bob_history["data"] == []
    bob_list = client.get("/api/v1/assessments", headers=bob_h).json()
    assert bob_list["data"] == []

    # Alice can read her own; internal owner id is not exposed.
    own = client.get(f"/api/v1/assessments/{assessment_id}", headers=alice_h)
    assert own.status_code == 200
    own_data = own.json()["data"]
    assert own_data["assessment_id"] == assessment_id
    assert own_data["score"] == 85
    assert "student_id" not in own_data
    assert "_id" not in own_data
    assert "user_id" not in own_data

    alice_history = client.get("/api/v1/assessments/history", headers=alice_h).json()
    assert len(alice_history["data"]) == 1
    assert alice_history["data"][0]["skill_id"] == "javascript"

    # Validation: score > max_score rejected; missing auth rejected.
    invalid = client.post(
        "/api/v1/assessments",
        headers=alice_h,
        json={"assessment_type": "quiz", "score": 120, "max_score": 100},
    )
    assert invalid.status_code == 422


def test_progress_records_are_user_scoped(client, fake_db):
    alice = register_and_login(client, email="alice.prog@example.com")
    bob = register_and_login(client, email="bob.prog@example.com")
    alice_h = bearer(alice["token"])
    bob_h = bearer(bob["token"])

    assert client.get("/api/v1/progress").status_code == 401
    assert client.post("/api/v1/progress", json={"task_id": "x"}).status_code == 401

    created = client.post(
        "/api/v1/progress",
        headers=alice_h,
        json={
            "student_id": bob["user_id"],
            "task_id": "fs-01-html",
            "completion_status": "complete",
            "completion_percentage": 100,
        },
    )
    assert created.status_code == 200, created.text
    record = created.json()["data"]
    progress_id = record["progress_id"]
    assert record["task_id"] == "fs-01-html"
    assert "student_id" not in record

    stored = next(d for d in fake_db.progress.docs if d["progress_id"] == progress_id)
    assert stored["student_id"] == ObjectId(alice["user_id"])

    # Bob cannot read Alice's record; his list is empty.
    assert client.get(f"/api/v1/progress/{progress_id}", headers=bob_h).status_code == 404
    bob_list = client.get("/api/v1/progress", headers=bob_h).json()
    assert bob_list["data"] == []
    assert bob_list["total"] == 0

    own = client.get(f"/api/v1/progress/{progress_id}", headers=alice_h)
    assert own.status_code == 200
    assert own.json()["data"]["progress_id"] == progress_id

    alice_list = client.get("/api/v1/progress", headers=alice_h).json()
    assert alice_list["total"] == 1
    assert alice_list["summary"]["completed_records"] == 1
    assert alice_list["summary"]["in_progress_records"] == 0
