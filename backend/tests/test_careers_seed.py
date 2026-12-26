"""Career/skills API, seed idempotency, index specs, connection and health tests.

API tests use FakeDatabase; seed tests use FakeSyncDatabase. Optional real
MongoDB integration tests live in test_real_mongodb_integration.py.
"""

import asyncio
import json

import pytest
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app import main as main_module
from app.core.config import settings
from app.database import connection
from app.database import seed as seed_module
from app.database.schemas import INDEX_SPECS, create_indexes
from app.database.seed import run_seed
from app.database.seed_data import (
    DATA_SOURCE,
    SEED_VERSION,
    career_documents,
    skill_documents,
)
from tests.fake_mongo import FakeSyncDatabase


def load_seed_into_async_db(fake_db):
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


# ---------------------------------------------------------------------------
# Career / skills API
# ---------------------------------------------------------------------------

def test_list_careers_and_skills(client, fake_db):
    load_seed_into_async_db(fake_db)

    careers = client.get("/api/v1/careers")
    assert careers.status_code == 200
    body = careers.json()
    assert body["success"] is True
    assert body["total"] == 3
    ids = {c["career_id"] for c in body["data"]}
    assert ids == {"full-stack-developer", "data-analyst", "ai-ml-engineer"}
    titles = {c["title"] for c in body["data"]}
    assert "Full Stack Developer" in titles
    for career in body["data"]:
        assert "_id" not in career
        assert career["is_demonstration_data"] is True
        assert career["required_skill_count"] > 0

    skills = client.get("/api/v1/skills")
    assert skills.status_code == 200
    sbody = skills.json()
    assert sbody["success"] is True
    assert sbody["total"] == 18
    skill_ids = {s["skill_id"] for s in sbody["data"]}
    assert {"html", "css", "javascript", "react", "nodejs", "mongodb", "rest-api"} <= skill_ids
    assert {"statistics", "python", "sql", "data-cleaning", "data-visualization"} <= skill_ids
    assert {"mathematics", "machine-learning-fundamentals", "model-evaluation"} <= skill_ids
    for skill in sbody["data"]:
        assert "_id" not in skill
        assert skill["is_demonstration_data"] is True
        assert skill["proficiency_levels"]


def test_career_detail_and_not_found(client, fake_db):
    load_seed_into_async_db(fake_db)

    resp = client.get("/api/v1/careers/full-stack-developer")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    career = body["data"]
    assert career["career_id"] == "full-stack-developer"
    assert "_id" not in career
    assert len(career["required_skills"]) == 8
    assert len(career["learning_tasks"]) == 8
    assert career["is_demonstration_data"] is True
    assert career["data_source"] == DATA_SOURCE
    assert career["seed_version"] == SEED_VERSION
    assert career["skill_proficiency_expectations"]["javascript"] == "intermediate"

    missing = client.get("/api/v1/careers/unknown-career")
    assert missing.status_code == 404
    assert missing.json()["success"] is False
    assert missing.json()["error"]["code"] == "ERR_NOT_FOUND"


def test_career_list_empty_when_no_seed(client):
    resp = client.get("/api/v1/careers")
    assert resp.status_code == 200
    assert resp.json()["total"] == 0
    assert resp.json()["data"] == []
    skills = client.get("/api/v1/skills")
    assert skills.status_code == 200
    assert skills.json()["total"] == 0


# ---------------------------------------------------------------------------
# Seed idempotency (FakeSyncDatabase, mocked persistence)
# ---------------------------------------------------------------------------

def test_seed_documents_integrity():
    skills = skill_documents()
    careers = career_documents()
    assert len(skills) == 18
    assert len(careers) == 3
    assert len({s["skill_id"] for s in skills}) == len(skills)
    assert len({c["career_id"] for c in careers}) == len(careers)

    skill_ids = {s["skill_id"] for s in skills}
    for skill in skills:
        assert skill["name"] and skill["category"] and skill["description"]
        assert set(skill["proficiency_levels"]) == {"beginner", "intermediate", "advanced"}
        assert set(skill["prerequisite_skills"]) <= skill_ids
        assert skill["is_demonstration_data"] is True
        assert skill["data_source"] == DATA_SOURCE
        assert skill["seed_version"] == SEED_VERSION
        assert skill["difficulty_weight"] > 0

    for career in careers:
        required_ids = [req["skill_id"] for req in career["required_skills"]]
        assert set(required_ids) <= skill_ids
        assert len(required_ids) >= 6
        total_weight = sum(req["weight"] for req in career["required_skills"])
        assert total_weight > 0
        for req in career["required_skills"]:
            assert req["required_proficiency"] in {"beginner", "intermediate", "advanced"}
            assert req["weight"] > 0
            assert set(req["prerequisites"]) <= skill_ids

        task_ids = [task["task_id"] for task in career["learning_tasks"]]
        assert len(task_ids) == len(set(task_ids))
        assert set(required_ids) == {task["skill_id"] for task in career["learning_tasks"]}
        for task in career["learning_tasks"]:
            assert task["title"] and task["description"]
            assert task["estimated_hours"] > 0
            assert set(task["prerequisites"]) <= set(task_ids)
        assert career["suggested_projects"]
        assert career["recommended_resources"] == []  # no invented external URLs
        assert career["is_demonstration_data"] is True
        assert career["data_source"] == DATA_SOURCE
        assert career["seed_version"] == SEED_VERSION
        assert career["estimated_total_hours"] > 0

    # No external URLs invented anywhere in seed content.
    serialized = json.dumps({"skills": skills, "careers": careers})
    assert "http://" not in serialized and "https://" not in serialized


def test_index_specs_and_unique_enforcement_in_fake():
    names = {opts["name"]: (collection, keys, opts) for collection, keys, opts in INDEX_SPECS}
    expected_unique = {
        "idx_users_email_unique": ("users", ["email"]),
        "idx_student_profiles_user_id_unique": ("student_profiles", ["user_id"]),
        "idx_careers_career_id_unique": ("careers", ["career_id"]),
        "idx_skills_skill_id_unique": ("skills", ["skill_id"]),
        "idx_rec_history_analysis_id": ("recommendation_history", ["analysis_id"]),
        "idx_ai_logs_request_id": ("ai_execution_logs", ["request_id"]),
    }
    for name, (collection, fields) in expected_unique.items():
        assert name in names
        assert names[name][0] == collection
        assert [k for k, _ in names[name][1]] == fields
        assert names[name][2].get("unique") is True
    for _, _, opts in INDEX_SPECS:
        assert "unique_name" not in opts  # formerly invalid PyMongo kwarg
        assert opts.get("name")

    db = FakeSyncDatabase()
    created = create_indexes(db)  # ensure it is callable twice
    assert len(created) == len(INDEX_SPECS)
    create_indexes(db)

    db.users.insert_one({"email": "unique@example.com"})
    with pytest.raises(DuplicateKeyError):
        db.users.insert_one({"email": "unique@example.com"})


def test_seed_is_idempotent_and_preserves_custom_records():
    db = FakeSyncDatabase()
    create_indexes(db)

    first = run_seed(db)
    assert first["skills"] == {"processed": 18, "upserted": 18, "matched": 0, "modified": 0}
    assert first["careers"] == {"processed": 3, "upserted": 3, "matched": 0, "modified": 0}
    assert len(db.skills.docs) == 18
    assert len(db.careers.docs) == 3
    # Seed never creates student accounts/profiles (collections may already
    # exist because create_indexes() touched them, but they must stay empty).
    assert len(db.users.docs) == 0
    assert len(db.student_profiles.docs) == 0

    skill_ids = {d["skill_id"]: d["_id"] for d in db.skills.docs}
    career_ids = {d["career_id"]: d["_id"] for d in db.careers.docs}
    created_at = {d["skill_id"]: d["created_at"] for d in db.skills.docs}
    for doc in db.skills.docs:
        assert doc["is_demonstration_data"] is True
        assert doc["data_source"] == DATA_SOURCE

    # Add custom records that the seed must never delete or overwrite.
    db.skills.insert_one({"skill_id": "custom-skill", "name": "Custom Skill", "custom_field": "keep"})
    db.careers.insert_one({"career_id": "custom-career", "title": "Custom Career", "custom_field": "keep"})

    second = run_seed(db)
    assert second["skills"]["upserted"] == 0
    assert second["careers"]["upserted"] == 0
    assert second["skills"]["matched"] == 18
    assert second["careers"]["matched"] == 3
    assert len(db.skills.docs) == 19  # 18 seeded + 1 custom, no duplicates
    assert len(db.careers.docs) == 4  # 3 seeded + 1 custom, no duplicates
    assert {d["_id"] for d in db.skills.docs if d["skill_id"] != "custom-skill"} == set(skill_ids.values())
    assert {d["_id"] for d in db.careers.docs if d["career_id"] != "custom-career"} == set(career_ids.values())
    # created_at is set-on-insert only; timestamps for seed records are preserved.
    for doc in db.skills.docs:
        if doc["skill_id"] in created_at:
            assert doc["created_at"] == created_at[doc["skill_id"]]

    custom_skill = db.skills.find_one({"skill_id": "custom-skill"})
    assert custom_skill["name"] == "Custom Skill" and custom_skill["custom_field"] == "keep"
    custom_career = db.careers.find_one({"career_id": "custom-career"})
    assert custom_career["title"] == "Custom Career" and custom_career["custom_field"] == "keep"


def test_seed_script_main_fails_cleanly_when_mongodb_unavailable(monkeypatch, capsys):
    class UnreachableClient:
        class _Admin:
            def command(self, name):
                raise RuntimeError("no mongodb server")

        admin = _Admin()

    monkeypatch.setattr(connection, "get_mongodb_sync_client", lambda: UnreachableClient())
    monkeypatch.setattr(seed_module, "close_mongodb_client", lambda: None)
    code = seed_module.main()
    assert code == 1
    captured = capsys.readouterr()
    assert "Cannot seed because MongoDB is not reachable" in captured.err
    assert "RuntimeError" in captured.err


# ---------------------------------------------------------------------------
# Connection / health (actual ping semantics)
# ---------------------------------------------------------------------------

def test_get_db_returns_configured_database_and_close_resets():
    connection.close_mongodb_client()
    db = connection.get_db()
    assert db.name == settings.DATABASE_NAME
    assert connection.get_db() is db
    assert connection.mongodb_client is not None
    connection.close_mongodb_client()
    assert connection.mongodb_client is None
    assert connection.db is None


def test_ping_database_awaits_and_reports_failure(monkeypatch):
    class Admin:
        def __init__(self):
            self.called = False

        async def command(self, name):
            assert name == "ping"
            self.called = True
            return {"ok": 1}

    class Client:
        def __init__(self):
            self.admin = Admin()

    client = Client()
    monkeypatch.setattr(connection, "get_mongodb_client", lambda: client)
    assert asyncio.run(connection.ping_database()) is True
    assert client.admin.called is True  # proves the coroutine was actually awaited

    class FailingAdmin:
        async def command(self, name):
            raise RuntimeError("unreachable")

    class FailingClient:
        admin = FailingAdmin()

    monkeypatch.setattr(connection, "get_mongodb_client", lambda: FailingClient())
    assert asyncio.run(connection.ping_database()) is False


def test_health_endpoint_reports_actual_ping_result(client, monkeypatch):
    calls = []

    async def ok_ping():
        calls.append("ok")
        return True

    monkeypatch.setattr(main_module, "ping_database", ok_ping)
    healthy = client.get("/api/v1/health")
    assert healthy.status_code == 200
    body = healthy.json()
    assert body["status"] == "healthy"
    assert body["database"] == {"status": "connected", "name": settings.DATABASE_NAME}
    assert calls == ["ok"]

    async def failing_ping():
        calls.append("fail")
        return False

    monkeypatch.setattr(main_module, "ping_database", failing_ping)
    degraded = client.get("/api/v1/health")
    body = degraded.json()
    assert body["status"] == "degraded"
    assert body["database"]["status"] == "disconnected"
    assert calls == ["ok", "fail"]


def test_root_and_ai_lab_endpoints_preserved(client):
    root = client.get("/")
    assert root.status_code == 200
    assert root.json()["status"] == "operational"

    bfs = client.post(
        "/api/v1/ai-lab/bfs",
        json={
            "initial_state": "A",
            "goal_state": "D",
            "graph": {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []},
        },
    )
    assert bfs.status_code == 200, bfs.text

    astar = client.post(
        "/api/v1/ai-lab/astar",
        json={
            "initial_state": "A",
            "goal_state": "D",
            "graph": {
                "A": [["B", 1], ["C", 2]],
                "B": [["D", 1]],
                "C": [["D", 1]],
                "D": [],
            },
            "heuristic": {"A": 3, "B": 2, "C": 1, "D": 0},
        },
    )
    assert astar.status_code == 200, astar.text

    bayes = client.post(
        "/api/v1/ai-lab/bayesian",
        json={"prior_mastery": "high", "assessment_performance": "good"},
    )
    assert bayes.status_code == 200, bayes.text
