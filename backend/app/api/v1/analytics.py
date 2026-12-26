"""CareerPilot AI - Progress Analytics API Endpoints (Phase 4).

  GET /api/v1/analytics/dashboard    - counts + weekly activity
  GET /api/v1/analytics/skills       - proficiency vs suggested vs required
  GET /api/v1/analytics/learning     - hours completed/remaining, actual vs planned
  GET /api/v1/analytics/assessments  - attempts, per-skill results, improvement
  GET /api/v1/analytics/roadmap      - current roadmap completion/milestones

All data comes from the authenticated student's own documents; aggregation
logic lives in ``app.services.analytics_service``. No sample values.
"""

import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.database.schemas import serialize_document
from app.services import analytics_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["analytics"])


async def _collect(db, user_id):
    progress: List[Dict[str, Any]] = []
    async for doc in db.progress.find({"student_id": user_id}).sort("recorded_at", 1):
        progress.append(serialize_document(doc, include_id=False))

    assessments: List[Dict[str, Any]] = []
    async for doc in db.assessments.find({"student_id": user_id}).sort("taken_at", 1):
        safe = serialize_document(doc, include_id=False)
        safe.pop("student_id", None)
        # Never leak stored answer keys through analytics payloads.
        if isinstance(safe.get("answers"), list):
            safe["answers"] = [
                {k: v for k, v in a.items() if k != "correct_index"} if isinstance(a, dict) else a
                for a in safe["answers"]
            ]
        assessments.append(safe)

    roadmaps: List[Dict[str, Any]] = []
    async for doc in db.roadmaps.find({"student_id": user_id}).sort("created_at", 1):
        roadmaps.append(serialize_document(doc, include_id=False))

    profile = await db.student_profiles.find_one({"user_id": user_id}) or {}
    return progress, assessments, roadmaps, profile


async def _target_career_doc(db, profile):
    career_id = profile.get("target_career")
    if not career_id:
        return None
    return await db.careers.find_one({"career_id": career_id})


@router.get("/dashboard", response_model=Dict[str, Any])
async def dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    progress, assessments, roadmaps, _profile = await _collect(db, current_user["_id"])
    data = analytics_service.dashboard_analytics(progress, assessments, roadmaps)
    return {"success": True, "data": data}


@router.get("/skills", response_model=Dict[str, Any])
async def skills(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    _progress, assessments, _roadmaps, profile = await _collect(db, current_user["_id"])
    career_doc = await _target_career_doc(db, profile)
    data = analytics_service.skill_analytics(profile, assessments, career_doc)
    return {"success": True, "data": data}


@router.get("/learning", response_model=Dict[str, Any])
async def learning(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    progress, _assessments, roadmaps, profile = await _collect(db, current_user["_id"])
    data = analytics_service.learning_analytics(progress, roadmaps, profile)
    return {"success": True, "data": data}


@router.get("/assessments", response_model=Dict[str, Any])
async def assessments_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    _progress, assessments, _roadmaps, _profile = await _collect(db, current_user["_id"])
    data = analytics_service.assessment_analytics(assessments)
    return {"success": True, "data": data}


@router.get("/roadmap", response_model=Dict[str, Any])
async def roadmap_analytics(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    _progress, _assessments, roadmaps, profile = await _collect(db, current_user["_id"])
    current_id = profile.get("current_roadmap_id")
    roadmap = next((r for r in roadmaps if r.get("roadmap_id") == current_id), None)
    if roadmap is None and roadmaps:
        roadmap = roadmaps[-1]
    data = analytics_service.roadmap_analytics(roadmap, profile)
    return {"success": True, "data": data}
