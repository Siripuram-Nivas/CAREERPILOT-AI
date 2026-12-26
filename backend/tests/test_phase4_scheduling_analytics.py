"""Phase 4 tests: weekly scheduling, analytics endpoints, evidence aliases."""

import asyncio

import pytest
from bson import ObjectId

from app.ai_engine.recommendations.scoring import calculate_career_compatibility
from app.database.seed_data import career_documents, skill_documents
from app.services.scheduling_service import schedule_tasks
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


def _task(tid, hours, prereqs=None, pos=1, status="not_started"):
    return {
        "task_id": tid,
        "estimated_duration": hours,
        "prerequisite_task_ids": prereqs or [],
        "completion_status": status,
        "sequence_position": pos,
        "phase_number": 1,
    }


def test_weekly_allocation_respects_dependencies_and_capacity():
    tasks = [_task("a", 6, pos=1), _task("b", 10, ["a"], pos=2), _task("c", 3, pos=3)]
    result = schedule_tasks(tasks, 10)
    weeks = {tid: i + 1 for i, w in enumerate(result["weeks"]) for tid in w["task_ids"]}
    assert weeks["a"] == 1 and weeks["c"] == 1  # independent fills week 1 (9h)
    assert weeks["b"] == 2  # dependent cannot share a's week
    assert result["weeks"][0]["allocated_hours"] == 9
    assert result["total_weeks"] == 2
    assert result["is_estimate_only"] is True


def test_parallel_fill_excessive_duration_and_completed():
    tasks = [_task("x", 4, pos=1), _task("y", 4, pos=2), _task("z", 4, pos=3)]
    result = schedule_tasks(tasks, 10)
    assert result["weeks"][0]["task_ids"] == ["x", "y"]
    assert result["weeks"][1]["task_ids"] == ["z"]

    big = schedule_tasks([_task("big", 25, pos=1), _task("small", 2, pos=2)], 10)
    assert big["weeks"][0]["tasks"][0]["exceeds_weekly_capacity"] is True
    assert big["weeks"][0]["task_ids"] == ["big"]  # oversized gets its own week

    done = schedule_tasks([_task("a", 5, pos=1, status="complete"), _task("b", 5, ["a"], pos=2)], 10)
    assert [w["task_ids"] for w in done["weeks"]] == [["b"]]  # completed prereq satisfied week 1
    assert done["completed_task_ids"] == ["a"]


def test_scheduling_edge_cases():
    with pytest.raises(ValueError):
        schedule_tasks([_task("a", 1)], 0)

    cyclic = [_task("a", 1, ["b"], pos=1), _task("b", 1, ["a"], pos=2)]
    result = schedule_tasks(cyclic, 10)
    assert result["weeks"] == []
    assert {u["task_id"] for u in result["unscheduled_tasks"]} == {"a", "b"}
    assert result["remaining_workload_hours"] == 2.0


def test_roadmap_schedule_api_and_rescheduling(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p4.sched@example.com")
    h = bearer(user["token"])
    gen = client.post(
        "/api/v1/roadmaps/generate", headers=h,
        json={"target_career_id": "full-stack-developer", "available_hours_per_week": 20},
    )
    assert gen.status_code == 200, gen.text
    data = gen.json()["data"]
    schedule = data["schedule"]
    assert schedule["weeks"] and schedule["total_weeks"] >= 2
    week_of = {tid: w["week_number"] for w in schedule["weeks"] for tid in w["task_ids"]}
    assert set(week_of) == {t["task_id"] for t in data["tasks"]}  # every task scheduled once
    for task in data["tasks"]:
        for prereq in task["prerequisite_task_ids"]:
            assert week_of[prereq] < week_of[task["task_id"]]

    roadmap_id = data["roadmap_id"]
    resched = client.post(
        f"/api/v1/roadmaps/{roadmap_id}/schedule", headers=h,
        json={"available_hours_per_week": 5},
    )
    assert resched.status_code == 200, resched.text
    rdata = resched.json()["data"]
    assert rdata["schedule"]["total_weeks"] > schedule["total_weeks"]
    assert rdata["schedule"]["available_hours_per_week"] == 5
    # Dependency graph unchanged by rescheduling.
    assert [t["task_id"] for t in rdata["tasks"]] == [t["task_id"] for t in data["tasks"]]

    zero = client.post(
        f"/api/v1/roadmaps/{roadmap_id}/schedule", headers=h,
        json={"available_hours_per_week": 0},
    )
    assert zero.status_code == 422
    other = register_and_login(client, email="p4.sched.other@example.com")
    assert client.post(
        f"/api/v1/roadmaps/{roadmap_id}/schedule",
        headers=bearer(other["token"]), json={"available_hours_per_week": 10},
    ).status_code == 404


def test_evidence_aliases_traceable_and_no_fuzzy_matches():
    careers = {c["career_id"]: c for c in career_documents()}
    fs = careers["full-stack-developer"]

    aliased = calculate_career_compatibility(
        {"programming_languages": ["JS", "ReactJS", "Mongo"], "projects": [{"title": "API", "technologies": ["Node"]}]},
        fs,
    )
    details = {d["normalized_skill"]: d for d in aliased["score_breakdown"]["evidence"]["matched_details"]}
    assert set(details) == {"javascript", "react", "mongodb", "nodejs"}
    assert details["javascript"]["evidence_entry"] == "JS"
    assert details["javascript"]["matching_rule"] == "alias:js->javascript"
    assert details["javascript"]["exactness"] == "alias"
    assert details["mongodb"]["matching_rule"] == "alias:mongo->mongodb"

    # Case-insensitive exact name still works.
    exact = calculate_career_compatibility(
        {"programming_languages": ["PYTHON"]}, careers["data-analyst"]
    )
    assert exact["score_breakdown"]["evidence"]["matched_skill_ids"] == ["python"]
    assert exact["score_breakdown"]["evidence"]["matched_details"][0]["exactness"] == "exact"

    # No uncontrolled fuzzy matching: "Java" is not JavaScript, unknown techs miss.
    java = calculate_career_compatibility(
        {"programming_languages": ["Java", "Golang"]}, fs
    )
    assert java["score_breakdown"]["evidence"]["matched_skill_ids"] == []


def test_analytics_empty_and_populated(client, fake_db):
    load_seed(fake_db)
    user = register_and_login(client, email="p4.analytics@example.com")
    h = bearer(user["token"])

    dash = client.get("/api/v1/analytics/dashboard", headers=h).json()["data"]
    assert dash["completed_tasks"] == 0 and dash["active_roadmaps"] == 0
    assert dash["insufficient_data"] is True
    assert dash["weekly_learning_activity"] == []
    road = client.get("/api/v1/analytics/roadmap", headers=h).json()["data"]
    assert road["insufficient_data"] is True and road["total_milestones"] == 0
    assert client.get("/api/v1/analytics/dashboard").status_code == 401

    client.patch(
        "/api/v1/profile", headers=h,
        json={
            "skill_proficiency": {"html": "advanced", "javascript": "beginner"},
            "target_career": "full-stack-developer",
            "available_hours_per_week": 10,
        },
    )
    client.post("/api/v1/roadmaps/generate", headers=h, json={"target_career_id": "full-stack-developer"})
    client.patch("/api/v1/roadmaps/tasks/fs-03-javascript", headers=h, json={"completion_status": "complete"})

    from app.ai_engine.assessments.question_bank import questions_for_skill
    answers = [{"question_id": q["question_id"], "selected_index": q["correct_index"]} for q in questions_for_skill("python")]
    client.post("/api/v1/assessments/submit", headers=h, json={"skill_id": "python", "answers": answers})

    dash = client.get("/api/v1/analytics/dashboard", headers=h).json()["data"]
    assert dash["completed_tasks"] == 1 and dash["active_roadmaps"] == 1 and dash["assessment_attempts"] == 1
    assert dash["weekly_learning_activity"] and dash["insufficient_data"] is False

    skills = client.get("/api/v1/analytics/skills", headers=h).json()["data"]
    by_id = {s["skill_id"]: s for s in skills["skills"]}
    assert by_id["html"]["recorded_proficiency"] == "advanced"
    assert by_id["html"]["required_proficiency"] == "beginner"
    assert by_id["html"]["is_mastered"] is True
    assert by_id["javascript"]["gap_levels"] == 1
    assert by_id["python"]["suggested_proficiency"] == "intermediate"
    assert skills["insufficient_data"]["skill_gap_changes"] is True

    learning = client.get("/api/v1/analytics/learning", headers=h).json()["data"]
    assert learning["completed_learning_hours"] == 24  # fs-03-javascript task
    assert learning["estimated_remaining_workload_hours"] > 0
    assert learning["weekly_planned_hours"] == 10

    assess = client.get("/api/v1/analytics/assessments", headers=h).json()["data"]
    assert assess["total_attempts"] == 1
    assert assess["results_by_skill"][0]["latest_percentage"] == 100.0
    assert assess["results_by_skill"][0]["insufficient_data_for_trend"] is True
    assert "correct_index" not in client.get("/api/v1/analytics/assessments", headers=h).text

    # Second (failing) attempt enables a real trend calculation.
    wrong = [{"question_id": q["question_id"], "selected_index": (q["correct_index"] + 1) % len(q["options"])} for q in questions_for_skill("python")]
    client.post("/api/v1/assessments/submit", headers=h, json={"skill_id": "python", "answers": wrong})
    assess2 = client.get("/api/v1/analytics/assessments", headers=h).json()["data"]
    assert assess2["results_by_skill"][0]["attempts"] == 2
    assert assess2["results_by_skill"][0]["improvement_percentage_points"] == -100.0

    road = client.get("/api/v1/analytics/roadmap", headers=h).json()["data"]
    assert road["completion_percentage"] > 0
    assert road["total_milestones"] >= 1
    assert road["estimated_remaining_hours"] > 0

    # Ownership: a different user sees only empty analytics.
    other = register_and_login(client, email="p4.analytics.other@example.com")
    odash = client.get("/api/v1/analytics/dashboard", headers=bearer(other["token"])).json()["data"]
    assert odash["insufficient_data"] is True and odash["assessment_attempts"] == 0
