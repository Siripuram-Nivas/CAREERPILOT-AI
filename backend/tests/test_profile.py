"""Student profile tests against FastAPI + FakeDatabase (isolated)."""

from datetime import datetime

from app.services.profile_service import compute_profile_completion
from tests.helpers import bearer, register_and_login, register_user


def test_registration_creates_profile_retrievable_with_jwt(client):
    reg = register_user(
        client,
        email="profile@example.com",
        full_name="Profile Student",
        college="Tech College",
        education_level="undergrad",
        academic_branch="CSE",
    )
    data = reg.json()["data"]
    headers = bearer(data["access_token"])

    resp = client.get("/api/v1/profile", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    profile = body["data"]
    assert profile["user_id"] == data["user"]["id"]
    assert profile["full_name"] == "Profile Student"
    assert profile["email"] == "profile@example.com"
    assert profile["college"] == "Tech College"
    assert profile["education_level"] == "undergrad"
    assert profile["academic_branch"] == "CSE"
    assert profile["skill_proficiency"] == {}
    assert profile["available_hours_per_week"] == 0
    assert profile["created_at"] and profile["updated_at"]
    assert "_id" not in profile


def test_guest_get_profile_returns_empty_profile_without_registration(client):
    resp = client.get("/api/v1/profile")

    assert resp.status_code == 200
    profile = resp.json()["data"]
    assert profile["full_name"] == "Student"
    assert profile["email"] == "student@careerpilot.local"
    assert profile["college"] == ""
    assert profile["technical_skills"] == []


def test_profile_requires_authentication(client):
    for method in ("get", "put", "patch"):
        if method == "get":
            resp = client.get("/api/v1/profile")
        else:
            resp = getattr(client, method)("/api/v1/profile", json={})
        assert resp.status_code == 401, (method, resp.text)
        assert resp.json()["error"]["code"] == "ERR_UNAUTHORIZED"
    comp = client.get("/api/v1/profile/completion")
    assert comp.status_code == 401


def test_put_updates_and_persists_profile(client, fake_db):
    info = register_and_login(client, email="put@example.com", full_name="Old Name", college="Old College")
    headers = bearer(info["token"])
    user_id = info["user_id"]

    payload = {
        "full_name": "New Name",
        "college": "New College",
        "current_year": 3,
        "education_level": "undergrad",
        "programming_languages": ["Python", "python", "JavaScript"],
        "technical_skills": ["MongoDB", "mongodb", "FastAPI"],
        "skill_proficiency": {"JavaScript": "intermediate", "node js": "beginner", "Pandas": "advanced"},
        "tools_and_frameworks": ["FastAPI", "React"],
        "projects": [
            {"title": "Portfolio", "description": "Personal site", "technologies": ["React", "react"]},
            "CLI task manager",
        ],
        "certifications": ["Cloud Fundamentals"],
        "interests": ["AI", "Web Development"],
        "target_career": "Full-Stack-Developer",
        "preferred_learning_path": "Project-Based",
        "career_preferences": ["Full Stack Developer", "AI/ML Engineer"],
        "available_hours_per_week": 15,
        "learning_preferences": "practical",
        "completed_courses": ["Intro to CS"],
        "assessment_ids": ["assessment-1"],
        "learning_goals": ["Build two portfolio projects"],
    }
    resp = client.put("/api/v1/profile", headers=headers, json=payload)
    assert resp.status_code == 200, resp.text
    profile = resp.json()["data"]

    assert profile["full_name"] == "New Name"
    assert profile["college"] == "New College"
    assert profile["current_year"] == 3
    # list de-duplication (case-insensitive) and whitespace trimming
    assert profile["programming_languages"] == ["Python", "JavaScript"]
    assert profile["technical_skills"] == ["MongoDB", "FastAPI"]
    # skill ids normalized; levels validated
    assert profile["skill_proficiency"] == {
        "javascript": "intermediate",
        "node-js": "beginner",
        "pandas": "advanced",
    }
    assert profile["projects"][0]["technologies"] == ["React"]
    assert profile["projects"][1]["title"] == "CLI task manager"
    assert profile["target_career"] == "full-stack-developer"
    assert profile["preferred_learning_path"] == "project-based"
    assert profile["available_hours_per_week"] == 15

    # Persisted in fake DB with ownership and timestamps preserved.
    doc = fake_db.student_profiles.docs[0]
    assert str(doc["user_id"]) == user_id
    assert doc["college"] == "New College"
    assert doc["created_at"] <= doc["updated_at"]
    assert isinstance(doc["updated_at"], datetime)

    # users.full_name stayed in sync.
    user_doc = fake_db.users.docs[0]
    assert user_doc["full_name"] == "New Name"

    # Retrieved later (persistence in same fake DB).
    again = client.get("/api/v1/profile", headers=headers)
    assert again.status_code == 200
    assert again.json()["data"]["college"] == "New College"
    assert again.json()["data"]["skill_proficiency"]["node-js"] == "beginner"


def test_put_does_not_wipe_omitted_or_null_fields(client):
    info = register_and_login(
        client, email="preserve@example.com", college="Keep College", academic_branch="ECE"
    )
    headers = bearer(info["token"])
    # First store extra fields.
    client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"technical_skills": ["Python"], "career_preferences": ["Data Analyst"]},
    )
    # PUT with only college and an explicit null for academic_branch.
    resp = client.put(
        "/api/v1/profile",
        headers=headers,
        json={"college": "Changed College", "academic_branch": None},
    )
    assert resp.status_code == 200
    profile = resp.json()["data"]
    assert profile["college"] == "Changed College"
    assert profile["academic_branch"] == "ECE"  # null did not overwrite
    assert profile["technical_skills"] == ["Python"]
    assert profile["career_preferences"] == ["Data Analyst"]


def test_patch_partial_update_leaves_unrelated_fields(client, fake_db):
    info = register_and_login(client, email="patch@example.com", full_name="Patch Student", college="Initial")
    headers = bearer(info["token"])
    first = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "programming_languages": ["Python"],
            "skill_proficiency": {"python": "intermediate"},
            "available_hours_per_week": 10,
        },
    )
    assert first.status_code == 200
    created_at = first.json()["data"]["created_at"]

    resp = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"target_career": "data-analyst", "current_year": 2, "college": None},
    )
    assert resp.status_code == 200
    profile = resp.json()["data"]
    assert profile["target_career"] == "data-analyst"
    assert profile["current_year"] == 2
    assert profile["college"] == "Initial"  # untouched
    assert profile["programming_languages"] == ["Python"]  # untouched
    assert profile["skill_proficiency"] == {"python": "intermediate"}  # untouched
    assert profile["available_hours_per_week"] == 10  # untouched
    assert profile["created_at"] == created_at
    doc = fake_db.student_profiles.docs[0]
    assert doc["programming_languages"] == ["Python"]


def test_invalid_skill_level_and_malformed_skill_rejected(client, fake_db):
    info = register_and_login(client, email="badskill@example.com")
    headers = bearer(info["token"])

    invalid_level = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"skill_proficiency": {"python": "guru"}},
    )
    assert invalid_level.status_code == 422
    assert invalid_level.json()["error"]["code"] == "ERR_VALIDATION"

    malformed_id = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"skill_proficiency": {"not a valid skill id!!": "beginner"}},
    )
    assert malformed_id.status_code == 422

    duplicate_normalized = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"skill_proficiency": {"JavaScript": "beginner", "javascript ": "advanced"}},
    )
    assert duplicate_normalized.status_code == 422
    assert any("duplicate" in d["message"].lower() for d in duplicate_normalized.json()["error"]["details"])

    non_string_level = client.patch(
        "/api/v1/profile", headers=headers, json={"skill_proficiency": {"python": 3}}
    )
    assert non_string_level.status_code == 422

    # Nothing invalid was persisted.
    assert fake_db.student_profiles.docs[0]["skill_proficiency"] == {}


def test_profile_field_validation(client):
    info = register_and_login(client, email="validation@example.com")
    headers = bearer(info["token"])

    cases = [
        {"available_hours_per_week": 99},
        {"available_hours_per_week": -1},
        {"current_year": 0},
        {"current_year": 9},
        {"full_name": "   "},
        {"programming_languages": ["Python", "   "]},
        {"programming_languages": "Python"},
        {"projects": [{"title": "Bad link", "link": "javascript:alert(1)"}]},
        {"skill_proficiency": ["python"]},
    ]
    for payload in cases:
        resp = client.patch("/api/v1/profile", headers=headers, json=payload)
        assert resp.status_code == 422, (payload, resp.text)
        assert resp.json()["error"]["code"] == "ERR_VALIDATION"


def test_client_supplied_identity_fields_are_rejected(client):
    info = register_and_login(client, email="nosupply@example.com")
    headers = bearer(info["token"])
    for payload in (
        {"user_id": "someone-else", "college": "X"},
        {"email": "other@example.com"},
        {"_id": "abc"},
    ):
        resp = client.patch("/api/v1/profile", headers=headers, json=payload)
        assert resp.status_code == 422, (payload, resp.text)
        assert resp.json()["error"]["code"] == "ERR_VALIDATION"


def test_profile_completion_calculation(client):
    info = register_and_login(
        client, email="complete@example.com", full_name="Complete Student"
    )
    headers = bearer(info["token"])

    # After registration only full_name and email are filled -> 2/12 = 17%.
    resp = client.get("/api/v1/profile/completion", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["completion_percentage"] == 17
    assert data["total_fields"] == 12
    assert set(data["completed_fields"]) == {"full_name", "email"}
    assert data["is_complete"] is False

    # Partial update increases completion proportionally.
    client.patch(
        "/api/v1/profile",
        headers=headers,
        json={
            "college": "College",
            "academic_branch": "CSE",
            "current_year": 2,
            "education_level": "undergrad",
        },
    )
    partial = client.get("/api/v1/profile/completion", headers=headers).json()["data"]
    assert partial["completion_percentage"] == 50  # 6/12
    assert partial["missing_fields"] == [
        "programming_languages",
        "technical_skills",
        "skill_proficiency",
        "career_preferences",
        "target_career",
        "available_hours_per_week",
    ]

    # Fill remaining required fields.
    full = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "programming_languages": ["Python"],
            "technical_skills": ["Git"],
            "skill_proficiency": {"python": "beginner"},
            "career_preferences": ["Data Analyst"],
            "target_career": "data-analyst",
            "available_hours_per_week": 8,
        },
    )
    assert full.status_code == 200
    complete = client.get("/api/v1/profile/completion", headers=headers).json()["data"]
    assert complete["completion_percentage"] == 100
    assert complete["missing_fields"] == []
    assert complete["is_complete"] is True


def test_completion_service_edge_cases():
    empty = compute_profile_completion(None)
    assert empty.completion_percentage == 0
    assert empty.is_complete is False
    zero_hours = compute_profile_completion(
        {
            "full_name": "A", "email": "a@example.com", "college": "C",
            "academic_branch": "B", "current_year": 1, "education_level": "e",
            "programming_languages": ["Python"], "technical_skills": ["SQL"],
            "skill_proficiency": {"python": "beginner"}, "career_preferences": ["x"],
            "target_career": "data-analyst", "available_hours_per_week": 0,
        }
    )
    assert "available_hours_per_week" in zero_hours.missing_fields
    assert zero_hours.completion_percentage == 92


def test_missing_profile_returns_404_and_can_be_recreated(client, fake_db):
    info = register_and_login(client, email="missingprofile@example.com")
    headers = bearer(info["token"])
    fake_db.student_profiles.docs.clear()

    missing = client.get("/api/v1/profile", headers=headers)
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "ERR_NOT_FOUND"

    # Completion still responds using user identity fields.
    comp = client.get("/api/v1/profile/completion", headers=headers)
    assert comp.status_code == 200
    assert comp.json()["data"]["completion_percentage"] == 17

    # PATCH recreates the profile tied to the authenticated user.
    recreated = client.patch("/api/v1/profile", headers=headers, json={"college": "Recovered College"})
    assert recreated.status_code == 200
    assert recreated.json()["data"]["college"] == "Recovered College"
    assert str(fake_db.student_profiles.docs[0]["user_id"]) == info["user_id"]
    assert len(fake_db.student_profiles.docs) == 1


def test_cross_user_profile_access_prevented(client, fake_db):
    alice = register_and_login(client, email="alice@example.com", full_name="Alice")
    bob = register_and_login(client, email="bob@example.com", full_name="Bob")
    alice_headers = bearer(alice["token"])
    bob_headers = bearer(bob["token"])

    client.patch("/api/v1/profile", headers=alice_headers, json={"college": "Alice College"})
    client.patch("/api/v1/profile", headers=bob_headers, json={"college": "Bob College"})

    alice_profile = client.get("/api/v1/profile", headers=alice_headers).json()["data"]
    bob_profile = client.get("/api/v1/profile", headers=bob_headers).json()["data"]
    assert alice_profile["user_id"] == alice["user_id"]
    assert bob_profile["user_id"] == bob["user_id"]
    assert alice_profile["id"] != bob_profile["id"]
    assert alice_profile["college"] == "Alice College"
    assert bob_profile["college"] == "Bob College"

    # Alice cannot supply Bob's user_id or profile id in the body.
    attempt = client.patch(
        "/api/v1/profile",
        headers=alice_headers,
        json={"user_id": bob["user_id"], "id": bob_profile["id"], "college": "Hacked"},
    )
    assert attempt.status_code == 422

    # Alice's updates never modify Bob's profile.
    client.patch("/api/v1/profile", headers=alice_headers, json={"college": "Alice Updated"})
    bob_after = client.get("/api/v1/profile", headers=bob_headers).json()["data"]
    assert bob_after["college"] == "Bob College"
    assert bob_after["full_name"] == "Bob"
    assert len(fake_db.student_profiles.docs) == 2


def test_legacy_users_profile_routes_require_auth_and_work(client):
    assert client.get("/api/v1/users/profile").status_code == 401
    info = register_and_login(client, email="legacy@example.com", full_name="Legacy User")
    headers = bearer(info["token"])

    got = client.get("/api/v1/users/profile", headers=headers)
    assert got.status_code == 200
    assert got.json()["data"]["email"] == "legacy@example.com"

    updated = client.post(
        "/api/v1/users/profile", headers=headers, json={"college": "Legacy College"}
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["college"] == "Legacy College"

    comp = client.post("/api/v1/users/profile/completion", headers=headers)
    assert comp.status_code == 200
    assert "completion_percentage" in comp.json()["data"]

    prefs = client.post(
        "/api/v1/users/career-preferences",
        headers=headers,
        json={"preferences": ["Data Analyst"], "available_hours_per_week": 12},
    )
    assert prefs.status_code == 200
    assert prefs.json()["data"]["career_preferences"] == ["Data Analyst"]
    assert prefs.json()["data"]["available_hours_per_week"] == 12

    bad = client.post(
        "/api/v1/users/career-preferences", headers=headers, json={"unknown": 1}
    )
    assert bad.status_code == 400
