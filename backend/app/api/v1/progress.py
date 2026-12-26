"""CareerPilot AI - Progress Tracking API Endpoints (Phase 3).

  POST /api/v1/progress               - log progress (syncs roadmap task if any)
  GET  /api/v1/progress               - records + roadmap/resume summary
  GET  /api/v1/progress/{progress_id} - one owned record

Roadmap task updates (PATCH /roadmaps/tasks/...) also write progress records,
so this log and the roadmap stay consistent. Ownership is JWT-only.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.database.schemas import serialize_document
from app.services.roadmap_service import roadmap_progress_summary

logger = logging.getLogger(__name__)

router = APIRouter(tags=["progress"])

CompletionStatus = Literal["not_started", "in_progress", "complete"]


class ProgressCreate(BaseModel):
    """Progress payload. Identity fields from clients are ignored."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    task_id: str = Field(min_length=1, max_length=150)
    roadmap_id: Optional[str] = Field(default=None, max_length=150)
    completion_status: CompletionStatus = "in_progress"
    completion_percentage: Optional[float] = Field(default=None, ge=0, le=100)
    notes: Optional[str] = Field(default=None, max_length=2000)


def _serialize_progress(doc: Dict[str, Any]) -> Dict[str, Any]:
    safe = serialize_document(doc, include_id=True)
    safe.pop("student_id", None)
    return safe


async def _current_roadmap(db, current_user) -> Optional[Dict[str, Any]]:
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]})
    roadmap_id = (profile or {}).get("current_roadmap_id")
    if not roadmap_id:
        return None
    return await db.roadmaps.find_one(
        {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
    )


async def _sync_roadmap_task(db, current_user, task_id: str, status_value: str, roadmap_id: Optional[str]):
    """Sync a roadmap task if it (and the roadmap) belong to the caller."""
    roadmap = None
    if roadmap_id:
        roadmap = await db.roadmaps.find_one(
            {"roadmap_id": roadmap_id, "student_id": current_user["_id"]}
        )
    if roadmap is None:
        roadmap = await _current_roadmap(db, current_user)
    if roadmap is None:
        return {"updated": False, "reason": "no_owned_roadmap"}

    tasks = roadmap.get("tasks", []) or []
    index = next((i for i, t in enumerate(tasks) if t.get("task_id") == task_id), None)
    if index is None:
        return {"updated": False, "reason": "task_not_in_roadmap", "roadmap_id": roadmap.get("roadmap_id")}

    now = datetime.now(timezone.utc)
    await db.roadmaps.update_one(
        {"roadmap_id": roadmap["roadmap_id"], "student_id": current_user["_id"]},
        {"$set": {f"tasks.{index}.completion_status": status_value, "updated_at": now}},
    )
    updated = await db.roadmaps.find_one(
        {"roadmap_id": roadmap["roadmap_id"], "student_id": current_user["_id"]}
    )
    summary = roadmap_progress_summary((updated or {}).get("tasks", []) or [])
    return {
        "updated": True,
        "roadmap_id": roadmap["roadmap_id"],
        "completion_percentage": summary["completion_percentage"],
        "next_task_ids": summary["next_task_ids"],
    }


@router.post("", response_model=Dict[str, Any])
@router.post("/", response_model=Dict[str, Any], include_in_schema=False)
async def log_progress(
    payload: ProgressCreate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Log progress for the authenticated student; syncs their roadmap task."""
    now = datetime.now(timezone.utc)
    progress_id = f"progress-{uuid4().hex}"
    status_value = payload.completion_status
    percentage = payload.completion_percentage
    if percentage is None:
        percentage = 100.0 if status_value == "complete" else (50.0 if status_value == "in_progress" else 0.0)

    doc: Dict[str, Any] = {
        "progress_id": progress_id,
        "student_id": current_user["_id"],
        "task_id": payload.task_id,
        "roadmap_id": payload.roadmap_id,
        "completion_status": status_value,
        "completion_percentage": percentage,
        "status": status_value,
        "notes": payload.notes,
        "source": "progress_api",
        "recorded_at": now,
        "created_at": now,
        "updated_at": now,
    }
    await db.progress.insert_one(doc)
    sync = await _sync_roadmap_task(db, current_user, payload.task_id, status_value, payload.roadmap_id)
    if sync.get("updated") and not doc.get("roadmap_id"):
        doc["roadmap_id"] = sync.get("roadmap_id")

    logger.info(
        "Progress logged progress_id=%s task_id=%s status=%s user_id=%s synced=%s",
        progress_id,
        payload.task_id,
        status_value,
        str(current_user["_id"]),
        sync.get("updated"),
    )
    data = _serialize_progress(doc)
    data["roadmap_sync"] = sync
    return {"success": True, "data": data, "message": "Progress logged successfully"}


@router.get("", response_model=Dict[str, Any])
@router.get("/", response_model=Dict[str, Any], include_in_schema=False)
async def list_progress(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """List the caller's progress records with roadmap/resume summary."""
    records: List[Dict[str, Any]] = []
    cursor = db.progress.find({"student_id": current_user["_id"]}).sort("recorded_at", -1)
    async for doc in cursor:
        records.append(_serialize_progress(doc))

    completed = sum(1 for r in records if r.get("completion_status") == "complete")
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]}) or {}
    roadmap = await _current_roadmap(db, current_user)
    roadmap_summary = roadmap_progress_summary((roadmap or {}).get("tasks", []) or []) if roadmap else None

    summary: Dict[str, Any] = {
        "total_records": len(records),
        "completed_records": completed,
        "in_progress_records": sum(1 for r in records if r.get("completion_status") == "in_progress"),
        "skill_proficiency": dict(profile.get("skill_proficiency", {}) or {}),
    }
    if roadmap_summary:
        summary.update(
            {
                "roadmap_id": roadmap.get("roadmap_id", ""),
                "roadmap_completion_percentage": roadmap_summary["completion_percentage"],
                "roadmap_weighted_completion_percentage": roadmap_summary["weighted_completion_percentage"],
                "completed_tasks": roadmap_summary["completed_tasks"],
                "total_tasks": roadmap_summary["total_tasks"],
                "pending_tasks": roadmap_summary["pending_tasks"],
                "next_task_ids": roadmap_summary["next_task_ids"],
                "resume_task_ids": roadmap_summary["resume_task_ids"],
                "milestones": roadmap_summary["milestones"],
            }
        )

    return {
        "success": True,
        "data": records,
        "total": len(records),
        "summary": summary,
        "roadmap_progress": roadmap_summary,
    }


@router.get("/{progress_id}", response_model=Dict[str, Any])
async def get_progress(
    progress_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get one progress record owned by the authenticated student."""
    doc = await db.progress.find_one(
        {"progress_id": progress_id, "student_id": current_user["_id"]}
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Progress record not found",
        )
    return {"success": True, "data": _serialize_progress(doc)}
