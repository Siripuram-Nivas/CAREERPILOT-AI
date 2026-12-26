"""CareerPilot AI - Learning Roadmap API Endpoints (Phase 3).

  POST  /api/v1/roadmaps/generate         - personalized roadmap for the caller
  GET   /api/v1/roadmaps/current          - caller's current roadmap (+resume)
  GET   /api/v1/roadmaps/{roadmap_id}     - one owned roadmap
  PATCH /api/v1/roadmaps/tasks/{task_id}  - update task status (+progress log)

Generation logic lives in ``app.services.roadmap_service`` (dependency-aware
topological sequencing, proficiency adaptation, parallel phases/milestones).
Ownership: ``student_id``/``created_by`` = JWT user ``_id`` on every query.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.rate_limit import enforce_rate_limit
from app.database.connection import get_db
from app.database.schemas import serialize_document
from app.services.roadmap_service import (
    build_personalized_roadmap,
    roadmap_progress_summary,
)
from app.services.scheduling_service import schedule_tasks

logger = logging.getLogger(__name__)

router = APIRouter(tags=["roadmaps"])

TaskCompletionStatus = Literal["not_started", "in_progress", "complete"]


class RoadmapGenerateRequest(BaseModel):
    """Roadmap generation payload. Identity fields from clients are ignored."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    target_career_id: str = Field(min_length=1, max_length=120)
    available_hours_per_week: Optional[int] = Field(default=None, ge=0, le=40)


class TaskStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    completion_status: TaskCompletionStatus


def _roadmap_summary(roadmap: Dict[str, Any]) -> Dict[str, Any]:
    tasks = roadmap.get("tasks", []) or []
    progress = roadmap_progress_summary(tasks)
    generated_at = roadmap.get("generated_at")
    safe = {
        "roadmap_id": roadmap.get("roadmap_id", ""),
        "roadmap_name": roadmap.get("roadmap_name", ""),
        "target_career": roadmap.get("target_career", ""),
        "career_title": roadmap.get("career_title", ""),
        "career_id": roadmap.get("career_id", roadmap.get("target_career", "")),
        "tasks": [serialize_document(task, include_id=False) for task in tasks],
        "phases": roadmap.get("phases", []) or [],
        "milestones": roadmap.get("milestones", []) or [],
        "already_mastered_tasks": roadmap.get("already_mastered_tasks", []) or [],
        "total_estimated_hours": roadmap.get("total_estimated_hours", 0),
        "available_hours_per_week": roadmap.get("available_hours_per_week", 0),
        "completion_percentage": progress["completion_percentage"],
        "weighted_completion_percentage": progress["weighted_completion_percentage"],
        "completed_tasks": progress["completed_tasks"],
        "in_progress_tasks": progress["in_progress_tasks"],
        "pending_tasks": progress["pending_tasks"],
        "total_tasks": progress["total_tasks"],
        "next_task_ids": progress["next_task_ids"],
        "resume_task_ids": progress["resume_task_ids"],
        "schedule": roadmap.get("schedule"),
        "sequence_valid": roadmap.get("sequence_valid", True),
        "warnings": roadmap.get("warnings", []) or [],
    }
    if isinstance(generated_at, datetime):
        safe["generated_at"] = generated_at.isoformat()
    elif generated_at is not None:
        safe["generated_at"] = generated_at
    return safe


def _empty_roadmap(roadmap_id: str = "") -> Dict[str, Any]:
    return {
        "roadmap_id": roadmap_id,
        "roadmap_name": "",
        "target_career": "",
        "career_title": "",
        "career_id": "",
        "tasks": [],
        "phases": [],
        "milestones": [],
        "already_mastered_tasks": [],
        "total_estimated_hours": 0,
        "available_hours_per_week": 0,
        "completion_percentage": 0,
        "weighted_completion_percentage": 0,
        "completed_tasks": 0,
        "in_progress_tasks": 0,
        "pending_tasks": 0,
        "total_tasks": 0,
        "next_task_ids": [],
        "resume_task_ids": [],
    }


async def _skills_by_id(db) -> Dict[str, Dict[str, Any]]:
    skills: Dict[str, Dict[str, Any]] = {}
    async for skill in db.skills.find({}):
        if skill.get("skill_id"):
            skills[skill["skill_id"]] = skill
    return skills


@router.post("/generate", response_model=Dict[str, Any])
async def generate_roadmap(
    payload: RoadmapGenerateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Generate and persist a personalized roadmap for the caller."""
    enforce_rate_limit(f"ai:roadmaps:{current_user['_id']}", settings.RATE_LIMIT_AI_PER_MINUTE)
    target_career_id = payload.target_career_id
    career_doc = await db.careers.find_one({"career_id": target_career_id})
    if career_doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Career '{target_career_id}' not found",
        )

    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]})
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found",
        )

    available_hours = payload.available_hours_per_week
    if available_hours is None:
        available_hours = int(profile.get("available_hours_per_week") or 0)
    if available_hours <= 0:
        available_hours = 10

    built = build_personalized_roadmap(
        career_doc,
        profile.get("skill_proficiency", {}) or {},
        skills_by_id=await _skills_by_id(db),
        available_hours_per_week=available_hours,
    )
    schedule = schedule_tasks(
        built["tasks"],
        available_hours_per_week=available_hours,
        completed_task_ids={t["task_id"] for t in built["already_mastered_tasks"]},
    )

    career_title = career_doc.get("title") or career_doc.get("name") or target_career_id
    now = datetime.now(timezone.utc)
    roadmap_id = f"roadmap-{uuid4().hex}"
    roadmap_doc: Dict[str, Any] = {
        "roadmap_id": roadmap_id,
        "student_id": current_user["_id"],
        "created_by": current_user["_id"],
        "career_id": target_career_id,
        "roadmap_name": f"{career_title} Roadmap",
        "target_career": target_career_id,
        "career_title": career_title,
        "tasks": built["tasks"],
        "phases": built["phases"],
        "milestones": built["milestones"],
        "already_mastered_tasks": built["already_mastered_tasks"],
        "total_estimated_hours": built["total_estimated_hours"],
        "available_hours_per_week": available_hours,
        "schedule": schedule,
        "sequence_valid": built["sequence_valid"],
        "warnings": built["warnings"],
        "generated_at": now,
        "created_at": now,
        "updated_at": now,
    }
    await db.roadmaps.insert_one(roadmap_doc)
    await db.student_profiles.update_one(
        {"user_id": current_user["_id"]},
        {"$set": {"current_roadmap_id": roadmap_id, "updated_at": now}},
    )

    logger.info(
        "Roadmap generated roadmap_id=%s user_id=%s career=%s tasks=%s mastered=%s",
        roadmap_id,
        str(current_user["_id"]),
        target_career_id,
        len(built["tasks"]),
        len(built["already_mastered_tasks"]),
    )
    return {"success": True, "data": _roadmap_summary(roadmap_doc)}


class ScheduleRequest(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    available_hours_per_week: Optional[int] = Field(default=None, ge=0, le=40)


@router.post("/{roadmap_id}/schedule", response_model=Dict[str, Any])
async def reschedule_roadmap(
    roadmap_id: str,
    payload: ScheduleRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Recompute the weekly schedule from current tasks/status/availability.

    The underlying dependency graph (tasks + prerequisites) is unchanged;
    only the derived ``schedule`` field is rewritten.
    """
    roadmap = await db.roadmaps.find_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
    )
    if roadmap is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found"
        )
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]}) or {}
    hours = payload.available_hours_per_week
    if hours is None:
        hours = int(roadmap.get("available_hours_per_week") or profile.get("available_hours_per_week") or 0)
    if hours <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="available_hours_per_week must be greater than zero to schedule",
        )
    mastered_ids = {t.get("task_id") for t in (roadmap.get("already_mastered_tasks") or [])}
    try:
        schedule = schedule_tasks(
            roadmap.get("tasks", []) or [],
            available_hours_per_week=hours,
            completed_task_ids=mastered_ids,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        )
    now = datetime.now(timezone.utc)
    await db.roadmaps.update_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]},
        {"$set": {"schedule": schedule, "available_hours_per_week": hours, "updated_at": now}},
    )
    updated = await db.roadmaps.find_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
    )
    data = _roadmap_summary(serialize_document(updated, include_id=False))
    return {"success": True, "data": data, "message": "Roadmap rescheduled successfully"}


@router.get("/current", response_model=Dict[str, Any])
async def get_current_roadmap(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get the authenticated student's current roadmap (resumable)."""
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]})
    roadmap_id = (profile or {}).get("current_roadmap_id")
    if not roadmap_id:
        return {"success": True, "data": _empty_roadmap()}

    roadmap = await db.roadmaps.find_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
    )
    if roadmap is None:
        return {"success": True, "data": _empty_roadmap(roadmap_id)}
    return {"success": True, "data": _roadmap_summary(serialize_document(roadmap, include_id=False))}


@router.get("/{roadmap_id}", response_model=Dict[str, Any])
async def get_roadmap(
    roadmap_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get one roadmap owned by the authenticated student."""
    roadmap = await db.roadmaps.find_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
    )
    if roadmap is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap not found",
        )
    return {"success": True, "data": _roadmap_summary(serialize_document(roadmap, include_id=False))}


@router.patch("/tasks/{task_id}", response_model=Dict[str, Any])
async def update_task_status(
    task_id: str,
    payload: TaskStatusUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Update a task in the caller's current roadmap and log progress."""
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]})
    roadmap_id = (profile or {}).get("current_roadmap_id")
    if not roadmap_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active roadmap found",
        )

    roadmap = await db.roadmaps.find_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
    )
    if roadmap is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roadmap not found",
        )

    tasks = roadmap.get("tasks", []) or []
    task_index = next(
        (index for index, task in enumerate(tasks) if task.get("task_id") == task_id),
        None,
    )
    if task_index is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found in roadmap",
        )
    task = tasks[task_index]

    now = datetime.now(timezone.utc)
    await db.roadmaps.update_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]},
        {
            "$set": {
                f"tasks.{task_index}.completion_status": payload.completion_status,
                "updated_at": now,
            }
        },
    )

    # Sync a progress log record so /api/v1/progress reflects roadmap activity.
    progress_id = f"progress-{uuid4().hex}"
    pct = 100.0 if payload.completion_status == "complete" else (50.0 if payload.completion_status == "in_progress" else 0.0)
    await db.progress.insert_one(
        {
            "progress_id": progress_id,
            "student_id": current_user["_id"],
            "task_id": task_id,
            "roadmap_id": roadmap_id,
            "skill_id": task.get("skill_id"),
            "completion_status": payload.completion_status,
            "completion_percentage": pct,
            "status": payload.completion_status,
            "source": "roadmap_task_update",
            "recorded_at": now,
            "created_at": now,
            "updated_at": now,
        }
    )

    updated = await db.roadmaps.find_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
    )
    summary = _roadmap_summary(serialize_document(updated, include_id=False))
    logger.info(
        "Roadmap task updated roadmap_id=%s task_id=%s status=%s user_id=%s",
        roadmap_id,
        task_id,
        payload.completion_status,
        str(current_user["_id"]),
    )
    return {
        "success": True,
        "data": {
            "task_id": task_id,
            "completion_status": payload.completion_status,
            "updated_at": now.isoformat(),
            "completion_percentage": summary["completion_percentage"],
            "weighted_completion_percentage": summary["weighted_completion_percentage"],
            "completed_tasks": summary["completed_tasks"],
            "total_tasks": summary["total_tasks"],
            "next_task_ids": summary["next_task_ids"],
            "progress_id": progress_id,
        },
    }
