"""REAL MongoDB integration tests (opt-in).

These tests exercise actual MongoDB behavior: index creation, unique-index
enforcement, upsert idempotency, persistence of auth/profile records, and
token-version revocation. They are SKIPPED by default because no MongoDB
server is available in the current environment.

To run them against a real server (local or Atlas), set:

    # Preferred Phase 4 test config (falls back to MONGODB_URI):
    MONGODB_TEST_URI=mongodb://localhost:27017
    MONGODB_TEST_DATABASE_NAME=careerpilot_test
    RUN_MONGODB_INTEGRATION_TESTS=1

Each test creates and drops an isolated database (``careerpilot_test_*``) so
it never touches production data. A real ping is performed before any test
runs; if the ping fails the tests are skipped (never silently replaced by an
in-memory database).
"""

import asyncio
import os
import uuid

import pytest
from bson import ObjectId
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.api.v1 import auth as auth_routes
from app.api.v1 import profile as profile_routes
from app.core.config import settings
from app.core.security import (
    authenticate_user,
    create_access_token,
    decode_access_token,
    get_password_hash,
    verify_password,
)
from app.database.schemas import (
    INDEX_SPECS,
    create_indexes,
    create_indexes_async,
    serialize_document,
)
from app.database.seed import run_seed
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.profile import ProfileUpdate

RUN_REAL_TESTS = os.environ.get("RUN_MONGODB_INTEGRATION_TESTS", "").strip().lower() in {
    "1",
    "true",
    "yes",
}
# Phase 4: dedicated test configuration, never the application database.
MONGO_URI = (
    os.environ.get("MONGODB_TEST_URI")
    or os.environ.get("MONGODB_URI")
    or settings.MONGODB_URI
)
TEST_DB_BASE = (os.environ.get("MONGODB_TEST_DATABASE_NAME") or "careerpilot_test").strip()

pytestmark = pytest.mark.skipif(
    not RUN_REAL_TESTS,
    reason=(
        "Real MongoDB integration tests are opt-in: set "
        "RUN_MONGODB_INTEGRATION_TESTS=1 and MONGODB_TEST_URI to a reachable server"
    ),
)


@pytest.fixture
def real_db_name():
    """Yield an isolated test database name after verifying a real ping."""
    if TEST_DB_BASE == settings.DATABASE_NAME:
        pytest.skip("MONGODB_TEST_DATABASE_NAME must differ from DATABASE_NAME")
    name = f"{TEST_DB_BASE}_{uuid.uuid4().hex[:10]}"
    client = MongoClient(
        MONGO_URI, serverSelectionTimeoutMS=2000, connectTimeoutMS=2000
    )
    try:
        client.admin.command("ping")
    except PyMongoError as exc:
        client.close()
        pytest.skip(f"Real MongoDB not reachable (ping failed: {type(exc).__name__})")
    try:
        yield name
    finally:
        client.drop_database(name)
        client.close()


def _fake_request():
    """Minimal Request stand-in for direct route calls (rate-limit IP only)."""
    from types import SimpleNamespace

    return SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"), headers={})


def _sync_db(name: str):
    return MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)[name]


def test_real_indexes_are_created_and_unique_email_enforced(real_db_name):
    db = _sync_db(real_db_name)
    try:
        created = create_indexes(db)
        assert len(created) == len(INDEX_SPECS)
        users_indexes = db.users.index_information()
        assert "idx_users_email_unique" in users_indexes
        assert users_indexes["idx_users_email_unique"].get("unique") is True
        for collection, expected in (
            ("careers", "idx_careers_career_id_unique"),
            ("skills", "idx_skills_skill_id_unique"),
            ("student_profiles", "idx_student_profiles_user_id_unique"),
        ):
            assert expected in db[collection].index_information()

        db.users.insert_one({"email": "unique@example.com", "full_name": "One"})
        with pytest.raises(DuplicateKeyError):
            db.users.insert_one({"email": "unique@example.com", "full_name": "Two"})
        assert db.users.count_documents({"email": "unique@example.com"}) == 1
    finally:
        db.client.close()


def test_real_seed_is_idempotent_and_queries_work(real_db_name):
    db = _sync_db(real_db_name)
    try:
        create_indexes(db)
        first = run_seed(db)
        assert first["skills"] == {
            "processed": 18,
            "upserted": 18,
            "matched": 0,
            "modified": 0,
        }
        assert first["careers"] == {
            "processed": 3,
            "upserted": 3,
            "matched": 0,
            "modified": 0,
        }

        # Custom record must survive subsequent seed runs.
        db.skills.insert_one({"skill_id": "custom-real-skill", "name": "Custom"})
        second = run_seed(db)
        assert second["skills"]["upserted"] == 0
        assert second["skills"]["matched"] == 18
        assert second["careers"]["upserted"] == 0
        assert db.skills.count_documents({}) == 19
        assert db.careers.count_documents({}) == 3
        assert db.skills.count_documents({"skill_id": "custom-real-skill"}) == 1
        assert db.users.count_documents({}) == 0
        assert db.student_profiles.count_documents({}) == 0

        career = db.careers.find_one({"career_id": "full-stack-developer"})
        assert career is not None
        assert career["is_demonstration_data"] is True
        assert career["recommended_resources"] == []
        assert len(career["required_skills"]) == 8
        assert len(career["learning_tasks"]) == 8

        skill = db.skills.find_one({"skill_id": "javascript"})
        assert skill is not None
        assert set(skill["proficiency_levels"]) == {
            "beginner",
            "intermediate",
            "advanced",
        }
    finally:
        db.client.close()


def test_real_register_login_profile_logout_flow(real_db_name):
    async def scenario():
        client = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        db = client[real_db_name]
        try:
            await create_indexes_async(db)

            register_payload = RegisterRequest(
                full_name="Real Student",
                email="Real.Student@Example.com",
                password="SecurePass123",
                college="Real College",
                education_level="undergrad",
                academic_branch="CSE",
            )
            reg = await auth_routes.register(register_payload, request=_fake_request(), db=db)
            assert reg["success"] is True
            reg_data = reg["data"]
            user_id = reg_data["user"]["id"]
            assert reg_data["user"]["email"] == "real.student@example.com"
            assert reg_data["profile_created"] is True
            assert "password_hash" not in str(reg_data["user"])
            token = reg_data["access_token"]
            payload = decode_access_token(token)
            assert payload["sub"] == user_id

            # Stored user has bcrypt hash (never plaintext), profile is linked.
            user_doc = await db.users.find_one({"_id": ObjectId(user_id)})
            assert user_doc["password_hash"].startswith("$2")
            assert verify_password("SecurePass123", user_doc["password_hash"])
            assert "password" not in user_doc
            profile_doc = await db.student_profiles.find_one({"user_id": user_doc["_id"]})
            assert profile_doc is not None
            assert profile_doc["college"] == "Real College"
            assert await db.student_profiles.count_documents({}) == 1

            # Real unique index rejects a duplicate email (case-normalized).
            duplicate = RegisterRequest(
                full_name="Other Name",
                email="real.student@example.com",
                password="SecurePass123",
            )
            with pytest.raises(HTTPException) as exc_info:
                await auth_routes.register(duplicate, request=_fake_request(), db=db)
            assert exc_info.value.status_code == 409
            assert await db.users.count_documents({}) == 1
            assert await db.student_profiles.count_documents({}) == 1

            # Profile update persists; unrelated fields are preserved.
            updated = await profile_routes.update_profile_patch(
                ProfileUpdate(
                    college="Updated College",
                    skill_proficiency={"Python": "intermediate"},
                    available_hours_per_week=12,
                ),
                current_user=user_doc,
                db=db,
            )
            assert updated["data"]["college"] == "Updated College"
            assert updated["data"]["skill_proficiency"] == {"python": "intermediate"}
            assert updated["data"]["academic_branch"] == "CSE"
            refetched = await db.student_profiles.find_one({"user_id": user_doc["_id"]})
            assert refetched["college"] == "Updated College"
            assert refetched["available_hours_per_week"] == 12
            assert refetched["academic_branch"] == "CSE"
            assert refetched["created_at"] <= refetched["updated_at"]

            # Login: right password succeeds, wrong password fails generically.
            login = await auth_routes.login(
                LoginRequest(email="REAL.STUDENT@example.com", password="SecurePass123"),
                request=_fake_request(),
                db=db,
            )
            assert login["data"]["access_token"]
            with pytest.raises(HTTPException) as wrong_exc:
                await auth_routes.login(
                    LoginRequest(email="real.student@example.com", password="WrongPass123"),
                    request=_fake_request(),
                    db=db,
                )
            assert wrong_exc.value.status_code == 401
            assert await authenticate_user(db, "real.student@example.com", "SecurePass123")
            assert await authenticate_user(db, "real.student@example.com", "nope") is None
            assert await authenticate_user(db, "missing@example.com", "SecurePass123") is None

            # Logout increments jwt_token_version in MongoDB -> old token revoked.
            logout = await auth_routes.logout(current_user=user_doc, db=db)
            assert logout["data"]["tokens_revoked"] is True
            after_logout = await db.users.find_one({"_id": user_doc["_id"]})
            assert after_logout["jwt_token_version"] == 1
            assert payload.get("ver", 0) != after_logout["jwt_token_version"]

            # New token issued after logout carries the new version.
            relogin = await auth_routes.login(
                LoginRequest(email="real.student@example.com", password="SecurePass123"),
                request=_fake_request(),
                db=db,
            )
            assert decode_access_token(relogin["data"]["access_token"])["ver"] == 1
        finally:
            client.close()

    asyncio.run(scenario())


def test_real_phase3_intelligence_flow(real_db_name):
    """Seed -> register -> recommendations -> gaps -> roadmap -> quiz -> progress."""
    db_sync = _sync_db(real_db_name)
    try:
        create_indexes(db_sync)
        run_seed(db_sync)
    finally:
        db_sync.client.close()

    async def scenario():
        from app.api.v1 import assessments as assessment_routes
        from app.api.v1 import recommendations as rec_routes
        from app.api.v1 import roadmaps as roadmap_routes
        from app.api.v1 import skill_gaps as gap_routes
        from app.ai_engine.assessments.question_bank import questions_for_skill
        from app.schemas.profile import ProfileUpdate

        client = AsyncIOMotorClient(MONGO_URI, serverSelectionTimeoutMS=2000)
        db = client[real_db_name]
        try:
            reg = await auth_routes.register(
                RegisterRequest(
                    full_name="Phase Three Student",
                    email="phase3@example.com",
                    password="SecurePass123",
                ),
                request=_fake_request(),
                db=db,
            )
            user_id = reg["data"]["user"]["id"]
            user_doc = await db.users.find_one({"_id": ObjectId(user_id)})

            await profile_routes.update_profile_patch(
                ProfileUpdate(
                    skill_proficiency={"html": "advanced", "css": "intermediate"},
                    target_career="full-stack-developer",
                ),
                current_user=user_doc,
                db=db,
            )

            recs = await rec_routes.generate_recommendations(
                rec_routes.RecommendationRequest(), current_user=user_doc, db=db
            )
            top = recs["data"]["recommendations"][0]
            assert top["career_id"] == "full-stack-developer"
            assert "skill" in top["score_breakdown"]
            assert await db.recommendation_history.count_documents(
                {"student_id": user_doc["_id"]}
            ) == 1

            gaps = await gap_routes.analyze_skill_gaps(
                {"target_career_id": "full-stack-developer"}, current_user=user_doc, db=db
            )
            by_id = {g["skill_id"]: g for g in gaps["data"]["gaps"]}
            assert by_id["html"]["is_met"] is True
            assert by_id["javascript"]["learning_task_id"] == "fs-03-javascript"

            roadmap = await roadmap_routes.generate_roadmap(
                roadmap_routes.RoadmapGenerateRequest(
                    target_career_id="full-stack-developer", available_hours_per_week=10
                ),
                current_user=user_doc,
                db=db,
            )
            # html advanced>=beginner and css intermediate>=beginner are both mastered.
            assert {t["task_id"] for t in roadmap["data"]["already_mastered_tasks"]} == {"fs-01-html", "fs-02-css"}
            assert roadmap["data"]["phases"]

            answers = [
                {"question_id": q["question_id"], "selected_index": q["correct_index"]}
                for q in questions_for_skill("javascript")
            ]
            submitted = await assessment_routes.submit_assessment(
                assessment_routes.AssessmentSubmit(
                    skill_id="javascript", answers=answers, update_profile=True
                ),
                current_user=user_doc,
                db=db,
            )
            assert submitted["data"]["result"] == "pass"
            assert submitted["data"]["profile_updated"] is True
            profile_doc = await db.student_profiles.find_one({"user_id": user_doc["_id"]})
            assert profile_doc["skill_proficiency"]["javascript"] == "intermediate"

            pending_task = roadmap["data"]["tasks"][0]["task_id"]
            patched = await roadmap_routes.update_task_status(
                pending_task,
                roadmap_routes.TaskStatusUpdate(completion_status="complete"),
                current_user=user_doc,
                db=db,
            )
            assert patched["data"]["completed_tasks"] >= 1
            assert await db.progress.count_documents({"student_id": user_doc["_id"]}) >= 1
        finally:
            client.close()

    asyncio.run(scenario())


def test_real_authenticate_user_and_serialization(real_db_name):
    db = _sync_db(real_db_name)
    try:
        create_indexes(db)
        db.users.insert_one(
            {
                "email": "hash@example.com",
                "full_name": "Hash User",
                "password_hash": get_password_hash("SecurePass123"),
                "is_active": True,
                "jwt_token_version": 0,
            }
        )
        user = db.users.find_one({"email": "hash@example.com"})
        public = serialize_document(user, include_id=True)
        assert "password_hash" not in public
        assert "jwt_token_version" not in public
        assert public["id"] == str(user["_id"])
        assert "_id" not in public

        # A token signed with the configured/ephemeral secret round-trips.
        token = create_access_token(
            subject=str(user["_id"]), email=user["email"], token_version=0
        )
        decoded = decode_access_token(token)
        assert decoded["sub"] == str(user["_id"])
        assert decoded["ver"] == 0
    finally:
        db.client.close()

def test_real_persistence_across_client_restart(real_db_name):
    """Data written through one client survives closing + reopening clients."""
    first = _sync_db(real_db_name)
    try:
        create_indexes(first)
        oid = ObjectId()
        first.users.insert_one({"_id": oid, "email": "persist@example.com", "full_name": "Persist User"})
    finally:
        first.client.close()

    second = _sync_db(real_db_name)
    try:
        found = second.users.find_one({"email": "persist@example.com"})
        assert found is not None
        assert found["_id"] == oid
        # Update + delete in the reopened client, then verify once more.
        second.users.update_one({"_id": oid}, {"$set": {"full_name": "Renamed User"}})
        assert second.users.find_one({"_id": oid})["full_name"] == "Renamed User"
        second.users.delete_one({"_id": oid})
        assert second.users.find_one({"_id": oid}) is None
    finally:
        second.client.close()
