"""CareerPilot AI - Skill Gap Analysis API Endpoints (Phase 3).

Ownership: skills are ALWAYS loaded from the authenticated user's profile.
Gap math (weights, prerequisites, priority scores) lives in
``app.ai_engine.recommendations.scoring``; this route enriches each gap with
the career's real learning task for that skill.
"""

import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.ai_engine.recommendations.scoring import (
    identify_skill_gaps,
    requirements_from_career_doc,
)
from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.database.schemas import serialize_document

logger = logging.getLogger(__name__)

router = APIRouter(tags=["skill-gaps"])


class SkillGapRequest(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    target_career_id: str = ""


@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_skill_gaps(
    request_data: Dict[str, Any] = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Analyze skill gaps for a target career using the caller's own profile."""
    target_career_id = request_data.get("target_career_id")
    if not target_career_id or not isinstance(target_career_id, str) or not target_career_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="target_career_id is required",
        )
    career_doc = await db.careers.find_one({"career_id": target_career_id})
    if career_doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Career '{target_career_id}' not found in knowledge base",
        )

    career_requirements = requirements_from_career_doc(career_doc)
    if not career_requirements:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No skill requirements found for career '{target_career_id}'",
        )

    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]})
    student_skills = dict((profile or {}).get("skill_proficiency", {}) or {})

    gap_result = identify_skill_gaps(student_skills, career_requirements)

    task_by_skill: Dict[str, Dict[str, Any]] = {}
    for raw in career_doc.get("learning_tasks", []) or []:
        if isinstance(raw, dict) and raw.get("skill_id") and raw["skill_id"] not in task_by_skill:
            task_by_skill[raw["skill_id"]] = raw

    formatted_gaps = []
    for gap in gap_result.get("gap_analysis", []):
        task = task_by_skill.get(gap["skill_id"]) or {}
        formatted_gaps.append(
            {
                "skill_id": gap["skill_id"],
                "name": gap.get("name", gap["skill_id"]),
                "current_proficiency": gap["current_proficiency"],
                "required_proficiency": gap["required_proficiency"],
                "gap": gap["gap"],
                "gap_levels": gap["gap_levels"],
                "severity": gap["severity"],
                "priority": gap["priority"],
                "priority_score": gap["priority_score"],
                "weight": gap["weight"],
                "downstream_count": gap["downstream_count"],
                "is_met": gap["is_met"],
                "prerequisite_dependencies": gap.get("prerequisite_dependencies", []),
                "prerequisite_status": gap.get("prerequisite_status", {}),
                "learning_task_id": task.get("task_id"),
                "recommended_learning_task": task.get("title") or gap.get("recommended_learning_task") or "",
            }
        )

    summary = gap_result.get("summary", {})
    unmet = [g for g in formatted_gaps if not g["is_met"]]
    return {
        "success": True,
        "data": {
            "target_career_id": target_career_id,
            "target_career_title": career_doc.get("title", target_career_id),
            "student_skills": student_skills,
            "gaps": formatted_gaps,
            "all_gaps": formatted_gaps,
            "priority_gaps": [
                g["skill_id"]
                for g in sorted(unmet, key=lambda x: (-x["priority_score"], x["skill_id"]))
            ],
            "summary": {
                "total_skills": summary.get("total_required_skills", len(formatted_gaps)),
                "skills_with_gaps": summary.get("skills_gap", 0),
                "skills_met": summary.get("skills_met", 0),
                "skills_unknown": summary.get("skills_unknown", 0),
                "weighted_gap": summary.get("weighted_gap", 0),
                "average_gap_severity": _calculate_average_severity(formatted_gaps),
            },
        },
    }


def _calculate_average_severity(gaps: List[Dict[str, Any]]) -> str:
    """Weighted average severity label from gap levels (documented in design doc)."""
    unmet = [g for g in gaps if not g.get("is_met")]
    if not unmet:
        return "none"
    total_weight = sum(float(g.get("weight") or 0) for g in unmet)
    if not total_weight:
        return "mixed"
    avg_levels = sum(float(g.get("weight") or 0) * int(g.get("gap_levels") or 0) for g in unmet) / total_weight
    if avg_levels >= 2.5:
        return "high"
    if avg_levels >= 1.5:
        return "medium"
    if avg_levels > 0:
        return "low"
    return "none"


@router.get("/")
async def list_skills(
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get public skill definitions from the knowledge base."""
    skills: List[Dict[str, Any]] = []
    async for skill in db.skills.find({"is_active": {"$ne": False}}):
        safe = serialize_document(skill, include_id=False)
        skills.append(
            {
                "skill_id": safe.get("skill_id", ""),
                "name": safe.get("name", ""),
                "category": safe.get("category", ""),
                "description": safe.get("description", ""),
                "proficiency_levels": safe.get("proficiency_levels", {}),
                "is_demonstration_data": bool(safe.get("is_demonstration_data", False)),
            }
        )
    return {"success": True, "data": skills, "total": len(skills)}
