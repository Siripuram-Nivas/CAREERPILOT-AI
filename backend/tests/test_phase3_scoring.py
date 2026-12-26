"""Phase 3 unit tests: scoring, gaps, roadmap sequencing (pure logic, no DB)."""

import pytest

from app.ai_engine.recommendations.scoring import (
    ScoringWeights,
    SkillRequirement,
    calculate_career_compatibility,
    calculate_match_score,
    identify_skill_gaps,
    rank_careers,
    requirements_from_career_doc,
)
from app.database.seed_data import career_documents, skill_documents
from app.services.roadmap_service import (
    build_personalized_roadmap,
    roadmap_progress_summary,
)

CAREERS = {c["career_id"]: c for c in career_documents()}
SKILLS = {s["skill_id"]: s for s in skill_documents()}


def test_relative_proficiency_ratio_scoring():
    reqs = [SkillRequirement("html", 10, "beginner")]
    # Beginner meets a beginner requirement fully (old code gave 50%).
    assert calculate_match_score({"html": "beginner"}, reqs)["score"] == 100.0
    # Intermediate vs advanced requirement -> 2/3 of the weight.
    result = calculate_match_score(
        {"javascript": "intermediate"}, [SkillRequirement("javascript", 9, "advanced")]
    )
    assert result["score"] == pytest.approx(66.67)
    assert result["matched_skill_ids"] == ["javascript"]
    assert result["partial_skill_ids"] == ["javascript"]
    assert result["met_skill_ids"] == []


def test_unknown_and_absent_both_unmatched_but_distinguished():
    reqs = [SkillRequirement("python", 5, "intermediate"), SkillRequirement("sql", 5, "intermediate")]
    result = calculate_match_score({"python": "unknown", "sql": "guru"}, reqs)
    assert result["score"] == 0.0
    assert set(result["missing_skill_ids"]) == {"python", "sql"}
    assert result["unknown_required_skill_ids"] == ["python", "sql"]
    assert calculate_match_score({"python": "beginner"}, reqs)["score"] == pytest.approx(25.0)


def test_empty_profile_scores_zero_and_ranking_is_deterministic():
    ranked = rank_careers({}, career_documents(), skills_by_id=SKILLS)
    assert [r["compatibility_score"] for r in ranked] == [0.0, 0.0, 0.0]
    assert [r["career_id"] for r in ranked] == sorted(r["career_id"] for r in ranked)
    assert all(r["matched_skills"] == [] for r in ranked)


def test_ranking_reflects_actual_skills():
    analyst = rank_careers(
        {"skill_proficiency": {"python": "intermediate", "sql": "intermediate", "statistics": "advanced"}},
        career_documents(), skills_by_id=SKILLS,
    )
    assert analyst[0]["career_id"] == "data-analyst"
    assert analyst[0]["skill_score"] == pytest.approx(58.7)
    assert set(analyst[0]["met_skills"]) == {"python", "sql", "statistics"}

    fullstack = rank_careers(
        {"skill_proficiency": {"html": "advanced", "css": "advanced", "javascript": "intermediate"}},
        career_documents(), skills_by_id=SKILLS,
    )
    assert fullstack[0]["career_id"] == "full-stack-developer"


def test_preference_component_and_renormalization():
    result = calculate_career_compatibility(
        {"skill_proficiency": {}, "target_career": "data-analyst"}, CAREERS["data-analyst"]
    )
    # skill 0 (w .70) + preference 100 (w .15); evidence unavailable -> /0.85
    assert result["compatibility_score"] == pytest.approx(17.65)
    assert result["score_breakdown"]["preference"]["score"] == 100.0
    assert "evidence" not in result["score_breakdown"]

    other = calculate_career_compatibility(
        {"skill_proficiency": {}, "career_preferences": ["Data Analyst"]}, CAREERS["full-stack-developer"]
    )
    assert other["score_breakdown"]["preference"]["score"] == 0.0
    assert other["compatibility_score"] == 0.0


def test_evidence_component_from_projects():
    profile = {"skill_proficiency": {}, "projects": [{"title": "Sales dashboard", "technologies": ["Python"]}]}
    result = calculate_career_compatibility(profile, CAREERS["data-analyst"], skills_by_id=SKILLS)
    assert result["score_breakdown"]["evidence"]["matched_skill_ids"] == ["python"]
    assert result["score_breakdown"]["evidence"]["score"] == pytest.approx(16.67)
    # (0.70*0 + 0.15*16.67) / 0.85
    assert result["compatibility_score"] == pytest.approx(2.94)


def test_configurable_weights_skill_only():
    weights = ScoringWeights(skill=1.0, preference=0.0, evidence=0.0)
    result = calculate_career_compatibility(
        {"skill_proficiency": {"python": "advanced"}, "target_career": "data-analyst"},
        CAREERS["data-analyst"], weights=weights,
    )
    assert result["compatibility_score"] == result["skill_score"]
    with pytest.raises(ValueError):
        ScoringWeights(skill=-1)
    with pytest.raises(ValueError):
        ScoringWeights(skill=0, preference=0, evidence=0)


def test_skill_gap_priorities_prerequisites_and_downstream():
    reqs = [
        SkillRequirement("html", 4, "advanced"),
        SkillRequirement("javascript", 9, "advanced", prerequisites=["html"], name="JavaScript"),
        SkillRequirement("react", 8, "intermediate", prerequisites=["javascript"]),
        SkillRequirement("nodejs", 8, "intermediate", prerequisites=["javascript"]),
    ]
    gaps = identify_skill_gaps({"javascript": "beginner"}, reqs)
    by_id = {g["skill_id"]: g for g in gaps["gap_analysis"]}

    js = by_id["javascript"]
    assert js["current_proficiency"] == "beginner"
    assert js["gap_levels"] == 2 and js["severity"] == "medium"
    # weight 9 * (0.25+0.75*2/3) * (1+0.10*downstream=2) = 9*0.75*1.2
    assert js["priority_score"] == pytest.approx(8.1)
    assert js["downstream_count"] == 2
    assert js["prerequisite_dependencies"] == ["html"]
    assert js["prerequisite_status"] == {"html": "not_assessed"}

    node = by_id["nodejs"]
    assert node["gap"] == "not_assessed" and node["gap_levels"] == 2
    assert node["priority_score"] == pytest.approx(8.0)  # 8*(0.25+0.75)*1.0

    met = identify_skill_gaps({"html": "advanced"}, reqs)["gap_analysis"][0]
    assert met["is_met"] is True and met["priority_score"] == 0.0 and met["severity"] == "none"

    assert gaps["summary"]["priority_gaps"][0] == "javascript"
    assert gaps["summary"]["skills_met"] == 0  # html is absent in this call


def test_roadmap_topological_phases_and_parallelism():
    built = build_personalized_roadmap(CAREERS["full-stack-developer"], {}, skills_by_id=SKILLS, available_hours_per_week=10)
    tasks = {t["task_id"]: t for t in built["tasks"]}
    assert len(tasks) == 8
    assert built["sequence_valid"] is True
    assert tasks["fs-01-html"]["phase_number"] == 1
    assert tasks["fs-06-mongodb"]["phase_number"] == 1  # independent -> parallel phase 1
    assert tasks["fs-02-css"]["phase_number"] == 2
    assert tasks["fs-04-react"]["phase_number"] == 3
    assert tasks["fs-08-capstone"]["phase_number"] == 5
    # prerequisite order respected
    pos = {t["task_id"]: i for i, t in enumerate(built["tasks"])}
    assert pos["fs-01-html"] < pos["fs-03-javascript"] < pos["fs-04-react"]
    # phases + milestones
    phase1 = next(p for p in built["phases"] if p["phase_number"] == 1)
    assert set(phase1["task_ids"]) == {"fs-01-html", "fs-06-mongodb"}
    assert phase1["can_run_in_parallel"] is True
    assert len(built["milestones"]) == 5
    assert built["milestones"][0]["criteria"]
    capstone = tasks["fs-08-capstone"]
    assert capstone["task_kind"] == "major_project"
    assert capstone["major_project"]
    assert capstone["completion_criteria"]
    assert tasks["fs-01-html"]["estimated_weeks"] == 0.8


def test_roadmap_adapts_to_existing_proficiency():
    skills = {"html": "advanced", "css": "intermediate", "javascript": "advanced", "mongodb": "intermediate"}
    built = build_personalized_roadmap(CAREERS["full-stack-developer"], skills, skills_by_id=SKILLS)
    mastered_ids = {t["task_id"] for t in built["already_mastered_tasks"]}
    assert mastered_ids == {"fs-01-html", "fs-02-css", "fs-03-javascript", "fs-06-mongodb"}
    react = next(t for t in built["tasks"] if t["task_id"] == "fs-04-react")
    # satisfied prerequisites (mastered tasks) are dropped from the blocking list
    assert react["prerequisite_task_ids"] == []
    assert set(react["satisfied_prerequisite_task_ids"]) == {"fs-02-css", "fs-03-javascript"}
    assert react["can_start_immediately"] is True
    assert react["current_proficiency"] == "unknown"


def test_roadmap_cycle_detected_and_fallback_tasks():
    cyclic = {
        "career_id": "cyclic", "title": "Cyclic",
        "required_skills": [{"skill_id": "python", "name": "Python", "required_proficiency": "beginner", "weight": 2, "prerequisites": []}],
        "learning_tasks": [
            {"task_id": "a", "skill_id": "python", "title": "A", "description": "", "estimated_hours": 5, "prerequisites": ["b"], "order": 1},
            {"task_id": "b", "skill_id": "python", "title": "B", "description": "", "estimated_hours": 5, "prerequisites": ["a"], "order": 2},
        ],
        "suggested_projects": [],
    }
    built = build_personalized_roadmap(cyclic, {})
    assert built["sequence_valid"] is False
    assert built["warnings"] and len(built["tasks"]) == 2

    fallback = {
        "career_id": "custom", "title": "Custom",
        "required_skills": [
            {"skill_id": "python", "name": "Python", "required_proficiency": "beginner", "weight": 3, "prerequisites": []},
            {"skill_id": "sql", "name": "SQL", "required_proficiency": "intermediate", "weight": 4, "prerequisites": ["python"]},
        ],
        "learning_tasks": [], "suggested_projects": [],
    }
    built2 = build_personalized_roadmap(fallback, {"python": "beginner"})
    assert [t["task_id"] for t in built2["already_mastered_tasks"]] == ["task-1-python"]
    assert len(built2["tasks"]) == 1 and built2["tasks"][0]["skill_id"] == "sql"


def test_roadmap_progress_summary_resume_and_weighting():
    tasks = [
        {"task_id": "a", "completion_status": "complete", "estimated_duration": 10, "prerequisite_task_ids": [], "phase_number": 1},
        {"task_id": "b", "completion_status": "in_progress", "estimated_duration": 30, "prerequisite_task_ids": ["a"], "phase_number": 1},
        {"task_id": "c", "completion_status": "not_started", "estimated_duration": 10, "prerequisite_task_ids": ["b"], "phase_number": 2},
        {"task_id": "d", "completion_status": "not_started", "estimated_duration": 50, "prerequisite_task_ids": ["a"], "phase_number": 2},
    ]
    summary = roadmap_progress_summary(tasks)
    assert summary["completed_tasks"] == 1 and summary["total_tasks"] == 4
    assert summary["completion_percentage"] == 25.0
    assert summary["weighted_completion_percentage"] == 10.0  # 10 of 100 hours
    assert summary["next_task_ids"] == ["d"]  # c blocked by in-progress b
    assert summary["resume_task_ids"][0] == "b"
    assert summary["milestones"][0]["completed"] is False


def test_requirements_from_career_doc_preserves_prerequisites():
    reqs = {r.skill_id: r for r in requirements_from_career_doc(CAREERS["ai-ml-engineer"])}
    assert reqs["machine-learning-fundamentals"].prerequisites == ["python", "mathematics", "statistics"]
    assert reqs["machine-learning-fundamentals"].required_proficiency == "advanced"
