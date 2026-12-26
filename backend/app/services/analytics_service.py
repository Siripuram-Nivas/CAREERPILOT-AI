"""Progress analytics (Phase 4) — pure aggregations over caller records.

Every value is computed from the authenticated student's own progress,
assessment, roadmap and profile documents. Trends are only reported when at
least two comparable data points exist; otherwise ``insufficient_data`` is
returned instead of an invented trend.
"""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.ai_engine.recommendations.scoring import (
    CONFIRMED_LEVELS,
    normalize_proficiency,
    proficiency_order,
    requirements_from_career_doc,
)
from app.services.roadmap_service import roadmap_progress_summary


def _as_utc(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return None


def _latest_per_task(records: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    latest: Dict[str, Dict[str, Any]] = {}
    for record in sorted(records, key=lambda r: _as_utc(r.get("recorded_at")) or datetime.min.replace(tzinfo=timezone.utc)):
        task_id = record.get("task_id")
        if task_id:
            latest[task_id] = record
    return latest


def dashboard_analytics(
    progress_records: List[Dict[str, Any]],
    assessments: List[Dict[str, Any]],
    roadmaps: List[Dict[str, Any]],
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    latest = _latest_per_task(progress_records)
    completed = sum(1 for r in latest.values() if r.get("completion_status") == "complete")
    in_progress = sum(1 for r in latest.values() if r.get("completion_status") == "in_progress")
    pending = sum(1 for r in latest.values() if r.get("completion_status") == "not_started")

    weekly: Dict[str, Dict[str, int]] = {}
    for record in progress_records:
        when = _as_utc(record.get("recorded_at"))
        if when is None:
            continue
        week_start = (when - timedelta(days=when.weekday())).date().isoformat()
        bucket = weekly.setdefault(week_start, {"events": 0, "completed": 0})
        bucket["events"] += 1
        if record.get("completion_status") == "complete":
            bucket["completed"] += 1
    weekly_activity = [
        {"week_start": day, **counts} for day, counts in sorted(weekly.items())[-8:]
    ]

    return {
        "completed_tasks": completed,
        "in_progress_tasks": in_progress,
        "pending_tasks": pending,
        "tracked_tasks": len(latest),
        "active_roadmaps": len(roadmaps),
        "assessment_attempts": len(assessments),
        "learning_progress_percentage": round(completed / len(latest) * 100, 2) if latest else 0.0,
        "weekly_learning_activity": weekly_activity,
        "insufficient_data": not progress_records and not assessments and not roadmaps,
    }


def skill_analytics(
    profile: Dict[str, Any],
    assessments: List[Dict[str, Any]],
    target_career_doc: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    proficiency = dict((profile or {}).get("skill_proficiency", {}) or {})
    required = {}
    if target_career_doc:
        required = {
            req.skill_id: req.required_proficiency
            for req in requirements_from_career_doc(target_career_doc)
        }

    suggested: Dict[str, Any] = {}
    attempts: Dict[str, int] = Counter()
    for item in sorted(assessments, key=lambda a: _as_utc(a.get("taken_at")) or datetime.min.replace(tzinfo=timezone.utc)):
        skill = item.get("skill_id")
        if skill:
            attempts[skill] += 1
            if item.get("suggested_proficiency"):
                suggested[skill] = item["suggested_proficiency"]

    skills: List[Dict[str, Any]] = []
    mastered: List[str] = []
    for skill_id in sorted(set(proficiency) | set(required) | set(suggested)):
        recorded = normalize_proficiency(proficiency.get(skill_id, "unknown"))
        required_level = required.get(skill_id)
        is_mastered = bool(
            required_level
            and recorded in CONFIRMED_LEVELS
            and proficiency_order(recorded) >= proficiency_order(required_level)
        )
        if is_mastered:
            mastered.append(skill_id)
        skills.append(
            {
                "skill_id": skill_id,
                "recorded_proficiency": recorded,
                "suggested_proficiency": suggested.get(skill_id),
                "required_proficiency": required_level,
                "gap_levels": (
                    max(proficiency_order(required_level) - (proficiency_order(recorded) if recorded in CONFIRMED_LEVELS else 0), 0)
                    if required_level else None
                ),
                "assessment_attempts": attempts.get(skill_id, 0),
                "is_mastered": is_mastered,
            }
        )

    return {
        "skills": skills,
        "mastered_competencies": mastered,
        "target_career_id": (target_career_doc or {}).get("career_id"),
        "skill_gap_changes": [],
        "insufficient_data": {"skill_gap_changes": len(assessments) < 2},
        "note": (
            "Skill-gap change over time needs at least two assessments; "
            "current gaps are reported per skill instead of a fabricated trend."
        ) if len(assessments) < 2 else None,
    }


def _task_durations(roadmaps: List[Dict[str, Any]]) -> Dict[str, float]:
    durations: Dict[str, float] = {}
    for roadmap in roadmaps:
        for task in roadmap.get("tasks", []) or []:
            try:
                durations[task.get("task_id")] = float(task.get("estimated_duration") or task.get("estimated_hours") or 0)
            except (TypeError, ValueError):
                pass
    return durations


def learning_analytics(
    progress_records: List[Dict[str, Any]],
    roadmaps: List[Dict[str, Any]],
    profile: Dict[str, Any],
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    durations = _task_durations(roadmaps)
    latest = _latest_per_task(progress_records)

    completed_hours = sum(durations.get(tid, 0.0) for tid, r in latest.items() if r.get("completion_status") == "complete")
    current = roadmaps[-1] if roadmaps else None
    summary = roadmap_progress_summary((current or {}).get("tasks", []) or []) if current else None
    remaining_hours = 0.0
    if current:
        remaining_hours = sum(
            durations.get(tid, 0.0) for tid in summary["pending_task_ids"] + summary["in_progress_task_ids"]
        )

    week_ago = now - timedelta(days=7)
    recent_completed_hours = sum(
        durations.get(tid, 0.0)
        for tid, r in latest.items()
        if r.get("completion_status") == "complete" and (_as_utc(r.get("recorded_at")) or now) >= week_ago
    )
    planned = float((profile or {}).get("available_hours_per_week") or 0)

    return {
        "completed_learning_hours": round(completed_hours, 2),
        "estimated_remaining_workload_hours": round(remaining_hours, 2),
        "weekly_planned_hours": planned,
        "completed_hours_last_7_days": round(recent_completed_hours, 2),
        "actual_vs_planned_last_7_days": {
            "planned_hours": planned,
            "actual_est_hours": round(recent_completed_hours, 2),
            "difference_hours": round(recent_completed_hours - planned, 2),
        },
        "insufficient_data": not progress_records and not roadmaps,
    }


def assessment_analytics(assessments: List[Dict[str, Any]]) -> Dict[str, Any]:
    ordered = sorted(
        assessments,
        key=lambda a: _as_utc(a.get("taken_at")) or datetime.min.replace(tzinfo=timezone.utc),
    )
    by_skill: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for item in ordered:
        if item.get("skill_id"):
            by_skill[item["skill_id"]].append(item)

    per_skill: List[Dict[str, Any]] = []
    for skill_id, items in sorted(by_skill.items()):
        percentages = [float(i["percentage"]) for i in items if isinstance(i.get("percentage"), (int, float))]
        improvement = None
        if len(percentages) >= 2:
            improvement = round(percentages[-1] - percentages[0], 2)
        per_skill.append(
            {
                "skill_id": skill_id,
                "attempts": len(items),
                "latest_percentage": percentages[-1] if percentages else None,
                "average_percentage": round(sum(percentages) / len(percentages), 2) if percentages else None,
                "improvement_percentage_points": improvement,
                "insufficient_data_for_trend": len(percentages) < 2,
            }
        )

    return {
        "total_attempts": len(ordered),
        "results_by_skill": per_skill,
        "history": [
            {
                "assessment_id": a.get("assessment_id", ""),
                "skill_id": a.get("skill_id"),
                "score": a.get("score"),
                "max_score": a.get("max_score"),
                "percentage": a.get("percentage"),
                "result": a.get("result"),
                "taken_at": a.get("taken_at"),
            }
            for a in ordered
        ],
        "insufficient_data": not ordered,
    }


def roadmap_analytics(
    roadmap: Optional[Dict[str, Any]],
    profile: Dict[str, Any],
) -> Dict[str, Any]:
    if not roadmap:
        return {
            "roadmap_id": "",
            "completion_percentage": 0.0,
            "weighted_completion_percentage": 0.0,
            "completed_milestones": 0,
            "total_milestones": 0,
            "remaining_tasks": 0,
            "blocked_tasks": [],
            "estimated_remaining_hours": 0.0,
            "estimated_remaining_weeks": None,
            "insufficient_data": True,
        }

    tasks = roadmap.get("tasks", []) or []
    summary = roadmap_progress_summary(tasks)
    status_by_id = {t.get("task_id"): t.get("completion_status") for t in tasks}
    blocked = [
        t.get("task_id")
        for t in tasks
        if t.get("completion_status") != "complete"
        and any(status_by_id.get(p) != "complete" for p in (t.get("prerequisite_task_ids") or []))
    ]
    remaining_hours = sum(
        float(t.get("estimated_duration") or t.get("estimated_hours") or 0)
        for t in tasks
        if t.get("completion_status") != "complete"
    )
    hours = float((profile or {}).get("available_hours_per_week") or roadmap.get("available_hours_per_week") or 0)
    milestones = summary["milestones"]

    return {
        "roadmap_id": roadmap.get("roadmap_id", ""),
        "career_id": roadmap.get("career_id", ""),
        "completion_percentage": summary["completion_percentage"],
        "weighted_completion_percentage": summary["weighted_completion_percentage"],
        "completed_milestones": sum(1 for m in milestones if m["completed"]),
        "total_milestones": len(milestones),
        "milestones": milestones,
        "remaining_tasks": summary["pending_tasks"] + summary["in_progress_tasks"],
        "blocked_tasks": blocked,
        "estimated_remaining_hours": round(remaining_hours, 2),
        "estimated_remaining_weeks": round(remaining_hours / hours, 1) if hours > 0 else None,
        "insufficient_data": False,
    }
