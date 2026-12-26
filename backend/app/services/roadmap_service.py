"""Personalized roadmap generation (Phase 3) — pure business logic, no DB.

Builds a dependency-aware roadmap from a career document and the student's
current proficiency:

- Tasks whose linked skill is already at/above the required level are moved
  to ``already_mastered_tasks`` (the student is not forced through them).
- Remaining tasks are sequenced with Kahn topological sort using career
  learning-task prerequisites (or required-skill prerequisites as fallback).
- Tasks sharing the same dependency depth form a *phase*; tasks in one phase
  may be done in parallel. Each phase gets a milestone with completion criteria.
- All text (objectives, assignments, criteria) is derived from the career /
  skill documents — nothing external is invented.
"""

import logging
from typing import Any, Dict, List, Optional

from app.ai_engine.recommendations.scoring import (
    is_confirmed,
    normalize_proficiency,
    proficiency_order,
    requirements_from_career_doc,
)

logger = logging.getLogger(__name__)


def _norm(value: Any) -> str:
    return "-".join(str(value or "").strip().lower().split())


def _source_tasks(career_doc: Dict[str, Any]) -> List[Dict[str, Any]]:
    learning_tasks = career_doc.get("learning_tasks") or []
    if learning_tasks:
        tasks = []
        for index, raw in enumerate(learning_tasks):
            if not isinstance(raw, dict):
                continue
            tasks.append(
                {
                    "task_id": raw.get("task_id") or f"task-{index + 1}",
                    "skill_id": _norm(raw.get("skill_id")) or None,
                    "title": raw.get("title") or raw.get("task_id") or f"Task {index + 1}",
                    "description": raw.get("description", "") or "",
                    "estimated_hours": float(raw.get("estimated_hours") or raw.get("estimated_duration") or 0),
                    "prerequisites": [_norm(p) for p in (raw.get("prerequisites") or []) if _norm(p)],
                    "order": int(raw.get("order") or index + 1),
                    "recommended_resources": list(raw.get("recommended_resources") or []),
                }
            )
        return tasks

    # Fallback for careers without learning_tasks: one task per required skill,
    # sequenced by the requirements' prerequisite skill lists (mapped to tasks).
    tasks = []
    reqs = career_doc.get("required_skills", []) or []
    task_id_by_skill = {
        _norm(r.get("skill_id")): f"task-{i + 1}-{_norm(r.get('skill_id'))}"
        for i, r in enumerate(reqs)
        if isinstance(r, dict) and _norm(r.get("skill_id"))
    }
    for i, raw in enumerate(reqs):
        if not isinstance(raw, dict) or not _norm(raw.get("skill_id")):
            continue
        skill_id = _norm(raw["skill_id"])
        name = raw.get("name") or skill_id
        prereq_tasks = [
            task_id_by_skill[p]
            for p in (_norm(x) for x in (raw.get("prerequisites") or []))
            if p in task_id_by_skill and p != skill_id
        ]
        tasks.append(
            {
                "task_id": task_id_by_skill[skill_id],
                "skill_id": skill_id,
                "title": f"Learn {name}",
                "description": f"Develop {name} to the {raw.get('required_proficiency', 'intermediate')} level.",
                "estimated_hours": 10.0 * float(raw.get("weight", 1)),
                "prerequisites": prereq_tasks,
                "order": i + 1,
                "recommended_resources": [],
            }
        )
    return tasks


def _task_kind(task: Dict[str, Any], skill_doc: Dict[str, Any]) -> str:
    title = (task.get("title") or "").lower()
    description = (task.get("description") or "").lower()
    category = (skill_doc.get("category") or "").lower()
    skill_id = task.get("skill_id") or ""
    if (
        category == "project practice"
        or "capstone" in title
        or skill_id.endswith("-projects")
        or skill_id.endswith("-project-development")
    ):
        return "major_project"
    if "project" in title or "project" in description:
        return "mini_project"
    return "learning_task"


def build_personalized_roadmap(
    career_doc: Dict[str, Any],
    student_skills: Dict[str, Any],
    skills_by_id: Optional[Dict[str, Dict[str, Any]]] = None,
    available_hours_per_week: int = 10,
) -> Dict[str, Any]:
    """Return tasks/phases/milestones adapted to the student's proficiency."""
    skills_by_id = skills_by_id or {}
    requirements = {
        req.skill_id: req for req in requirements_from_career_doc(career_doc)
    }
    hours = available_hours_per_week if available_hours_per_week and available_hours_per_week > 0 else 10

    mastered: List[Dict[str, Any]] = []
    pending: List[Dict[str, Any]] = []

    for task in _source_tasks(career_doc):
        skill_id = task["skill_id"]
        req = requirements.get(skill_id) if skill_id else None
        required_level = (
            normalize_proficiency(req.required_proficiency) if req else "intermediate"
        )
        current = normalize_proficiency((student_skills or {}).get(skill_id, "unknown"))
        if (
            skill_id
            and is_confirmed(current)
            and proficiency_order(current) >= proficiency_order(required_level)
        ):
            mastered.append(
                {
                    "task_id": task["task_id"],
                    "skill_id": skill_id,
                    "title": task["title"],
                    "current_proficiency": current,
                    "required_proficiency": required_level,
                    "reason": "Student proficiency already meets the career requirement",
                }
            )
        else:
            pending.append({**task, "required_level": required_level, "current_level": current})

    mastered_ids = {t["task_id"] for t in mastered}
    by_id = {t["task_id"]: t for t in pending}

    # Kahn topological sort, deterministic by (order, task_id).
    indegree: Dict[str, int] = {}
    dependents: Dict[str, List[str]] = {tid: [] for tid in by_id}
    effective_prereqs: Dict[str, List[str]] = {}
    satisfied_prereqs: Dict[str, List[str]] = {}
    for task in pending:
        eff, sat = [], []
        for pid in task["prerequisites"]:
            if pid in by_id:
                eff.append(pid)
                dependents[pid].append(task["task_id"])
            elif pid in mastered_ids:
                sat.append(pid)
            # Unknown prerequisite ids are ignored (cannot be sequenced on).
        effective_prereqs[task["task_id"]] = eff
        satisfied_prereqs[task["task_id"]] = sat
        indegree[task["task_id"]] = len(eff)

    level: Dict[str, int] = {}
    ordered: List[Dict[str, Any]] = []
    ready = sorted([tid for tid, d in indegree.items() if d == 0], key=lambda t: (by_id[t]["order"], t))
    warnings: List[str] = []
    while ready:
        tid = ready.pop(0)
        task = by_id[tid]
        prereq_levels = [level[p] for p in effective_prereqs[tid] if p in level]
        level[tid] = (max(prereq_levels) + 1) if prereq_levels else 1
        ordered.append(task)
        newly = []
        for dep in dependents[tid]:
            indegree[dep] -= 1
            if indegree[dep] == 0:
                newly.append(dep)
        ready.extend(newly)
        ready.sort(key=lambda t: (by_id[t]["order"], t))

    if len(ordered) < len(pending):  # prerequisite cycle: keep remainder, flag it
        placed = {t["task_id"] for t in ordered}
        leftover = sorted(
            (t for t in pending if t["task_id"] not in placed),
            key=lambda t: (t["order"], t["task_id"]),
        )
        for task in leftover:
            level[task["task_id"]] = 1 + max(
                [level[p] for p in effective_prereqs[task["task_id"]] if p in level], default=0
            )
            ordered.append(task)
        warnings.append("prerequisite_cycle_detected: cyclic tasks appended in declared order")

    suggested_projects = list(career_doc.get("suggested_projects") or [])
    tasks: List[Dict[str, Any]] = []
    for position, task in enumerate(ordered, start=1):
        skill_id = task["skill_id"]
        skill_doc = skills_by_id.get(skill_id, {}) if skill_id else {}
        skill_name = skill_doc.get("name") or (requirements[skill_id].name if skill_id in requirements else None) or (skill_id or "skill")
        kind = _task_kind(task, skill_doc)
        duration = float(task["estimated_hours"])
        required_level = task["required_level"]
        level_desc = (skill_doc.get("proficiency_levels") or {}).get(required_level, "")

        objectives = []
        if task["description"]:
            objectives.append(task["description"])
        obj = f"Reach at least {required_level} proficiency in {skill_name}."
        if level_desc:
            obj += f" ({level_desc})"
        if obj not in objectives:
            objectives.append(obj)

        if kind == "major_project" and suggested_projects:
            assignment = suggested_projects[0]
        else:
            assignment = task["description"]

        criteria = [
            f"Complete task: {task['title']}",
            f"Demonstrate {required_level} proficiency in {skill_name}",
        ]
        if kind == "major_project" and suggested_projects:
            criteria.append(f"Deliver a project artifact based on: {suggested_projects[0]}")

        tasks.append(
            {
                "task_id": task["task_id"],
                "skill_id": skill_id,
                "title": task["title"],
                "description": task["description"],
                "required_skills": [skill_id] if skill_id else [],
                "estimated_duration": duration,
                "estimated_hours": duration,
                "estimated_weeks": round(duration / hours, 1) if hours else None,
                "prerequisite_task_ids": effective_prereqs[task["task_id"]],
                "satisfied_prerequisite_task_ids": satisfied_prereqs[task["task_id"]],
                "priority": task["order"],
                "sequence_position": position,
                "phase_number": level[task["task_id"]],
                "can_start_immediately": level[task["task_id"]] == 1,
                "completion_status": "not_started",
                "task_kind": kind,
                "learning_objectives": objectives,
                "practical_assignment": assignment,
                "mini_project": assignment if kind == "mini_project" else None,
                "major_project": assignment if kind == "major_project" else None,
                "completion_criteria": criteria,
                "current_proficiency": task["current_level"],
                "required_proficiency": required_level,
                "recommended_resources": task["recommended_resources"],
            }
        )

    phases: List[Dict[str, Any]] = []
    milestones: List[Dict[str, Any]] = []
    for phase_number in sorted({t["phase_number"] for t in tasks}):
        phase_tasks = [t for t in tasks if t["phase_number"] == phase_number]
        depends_on = sorted(
            {
                next(t["phase_number"] for t in tasks if t["task_id"] == pid)
                for t in phase_tasks
                for pid in t["prerequisite_task_ids"]
            }
        )
        titles = ", ".join(t["title"] for t in phase_tasks[:3])
        if len(phase_tasks) > 3:
            titles += f", +{len(phase_tasks) - 3} more"
        phases.append(
            {
                "phase_number": phase_number,
                "title": f"Phase {phase_number}: {titles}",
                "task_ids": [t["task_id"] for t in phase_tasks],
                "skill_ids": sorted({t["skill_id"] for t in phase_tasks if t["skill_id"]}),
                "estimated_hours": round(sum(t["estimated_hours"] for t in phase_tasks), 1),
                "depends_on_phase_numbers": depends_on,
                "can_run_in_parallel": len(phase_tasks) > 1,
            }
        )
        milestones.append(
            {
                "milestone_id": f"milestone-phase-{phase_number}",
                "phase_number": phase_number,
                "title": f"Complete Phase {phase_number}",
                "task_ids": [t["task_id"] for t in phase_tasks],
                "skill_ids": sorted({t["skill_id"] for t in phase_tasks if t["skill_id"]}),
                "criteria": [
                    f"All {len(phase_tasks)} task(s) in phase {phase_number} marked complete",
                    "Required proficiency demonstrated for each skill in this phase",
                ],
            }
        )

    return {
        "tasks": tasks,
        "phases": phases,
        "milestones": milestones,
        "already_mastered_tasks": mastered,
        "total_estimated_hours": round(sum(t["estimated_hours"] for t in tasks), 1),
        "sequence_valid": not warnings,
        "warnings": warnings,
    }


def roadmap_progress_summary(tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Count- and hours-weighted completion plus resume information."""
    total = len(tasks)
    completed = [t for t in tasks if t.get("completion_status") == "complete"]
    in_progress = [t for t in tasks if t.get("completion_status") == "in_progress"]
    pending = [t for t in tasks if t.get("completion_status") not in ("complete", "in_progress")]
    status_by_id = {t.get("task_id"): t.get("completion_status") for t in tasks}

    def is_available(task: Dict[str, Any]) -> bool:
        return all(
            status_by_id.get(pid) == "complete"
            for pid in (task.get("prerequisite_task_ids") or [])
        )

    next_tasks = [t["task_id"] for t in pending if is_available(t)]
    in_progress_ids = [t["task_id"] for t in in_progress]
    total_hours = sum(float(t.get("estimated_duration") or t.get("estimated_hours") or 0) for t in tasks)
    done_hours = sum(float(t.get("estimated_duration") or t.get("estimated_hours") or 0) for t in completed)

    phase_status = {}
    for task in tasks:
        phase = task.get("phase_number", 1)
        bucket = phase_status.setdefault(phase, {"total": 0, "completed": 0})
        bucket["total"] += 1
        if task.get("completion_status") == "complete":
            bucket["completed"] += 1
    milestones = [
        {
            "phase_number": phase,
            "completed": bucket["completed"] == bucket["total"] and bucket["total"] > 0,
            "completed_tasks": bucket["completed"],
            "total_tasks": bucket["total"],
        }
        for phase, bucket in sorted(phase_status.items())
    ]

    return {
        "completed_tasks": len(completed),
        "in_progress_tasks": len(in_progress),
        "pending_tasks": len(pending),
        "total_tasks": total,
        "completion_percentage": round(len(completed) / total * 100, 2) if total else 0.0,
        "weighted_completion_percentage": round(done_hours / total_hours * 100, 2) if total_hours else 0.0,
        "next_task_ids": next_tasks,
        "in_progress_task_ids": in_progress_ids,
        "resume_task_ids": in_progress_ids + [t for t in next_tasks if t not in in_progress_ids],
        "milestones": milestones,
        "completed_task_ids": [t["task_id"] for t in completed],
        "pending_task_ids": [t["task_id"] for t in pending],
    }
