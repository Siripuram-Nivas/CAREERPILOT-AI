"""CareerPilot AI - Recommendations API Endpoints (Phase 3).

  POST /api/v1/recommendations                        - generate (alias)
  POST /api/v1/recommendations/generate               - ranked compatibility
  GET  /api/v1/recommendations/history                - caller's own history
  GET  /api/v1/recommendations/{career_id}/compatibility - one career analysis

Ownership: profile resolved from JWT subject only; client identity ignored.
Scoring lives in ``app.ai_engine.recommendations.scoring`` (transparent,
configurable weights — see docs/CAREER_RECOMMENDATION_DESIGN.md).
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.ai_engine.recommendations.scoring import (
    ALGORITHM_VERSION,
    ScoringWeights,
    calculate_career_compatibility,
    rank_careers,
)
from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.rate_limit import enforce_rate_limit
from app.database.connection import get_db
from app.database.schemas import serialize_document

logger = logging.getLogger(__name__)

router = APIRouter(tags=["recommendations"])


class RecommendationRequest(BaseModel):
    """Optional recommendation filters. Identity fields are ignored."""

    model_config = ConfigDict(extra="ignore")

    target_careers: Optional[List[str]] = None
    target_preferences: Optional[List[str]] = None
    available_hours_per_week: Optional[int] = Field(default=None, ge=0, le=40)
    weights: Optional[Dict[str, float]] = None


def _build_weights(raw: Optional[Dict[str, float]]) -> ScoringWeights:
    if not raw:
        return ScoringWeights()
    try:
        return ScoringWeights(
            skill=float(raw.get("skill", 0.70)),
            preference=float(raw.get("preference", 0.15)),
            evidence=float(raw.get("evidence", 0.15)),
        )
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid scoring weights: {exc}",
        )


def _select_careers(careers, request):
    if request.target_careers:
        wanted = {c.strip().lower() for c in request.target_careers if c and c.strip()}
        selected = [c for c in careers if c.get("career_id", "").lower() in wanted]
        unknown = wanted - {c.get("career_id", "").lower() for c in selected}
        if unknown:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown target career(s): {', '.join(sorted(unknown))}",
            )
        if not selected:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No valid target careers provided")
        return selected
    if request.target_preferences:
        selected, unknown = [], []
        for raw in request.target_preferences:
            if not isinstance(raw, str) or not raw.strip():
                continue
            key = raw.strip().lower()
            slug = "-".join(key.split())
            match = next(
                (c for c in careers
                 if key in {c.get("career_id", "").lower(), (c.get("title") or "").lower()}
                 or slug == c.get("career_id", "").lower()),
                None,
            )
            if match is None:
                unknown.append(raw.strip())
            elif match not in selected:
                selected.append(match)
        if unknown:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid target preferences: {', '.join(unknown)}",
            )
        return selected
    return careers


async def _load_careers(db) -> List[Dict[str, Any]]:
    careers = []
    async for career in db.careers.find({"is_active": {"$ne": False}}):
        careers.append(career)
    return careers


async def _load_skills_by_id(db) -> Dict[str, Dict[str, Any]]:
    skills: Dict[str, Dict[str, Any]] = {}
    async for skill in db.skills.find({}):
        if skill.get("skill_id"):
            skills[skill["skill_id"]] = skill
    return skills


def _public_rec(result: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "career_id": result["career_id"],
        "career_title": result["career_title"],
        "compatibility_score": result["compatibility_score"],
        "match_score": result["match_score"],
        "skill_score": result["skill_score"],
        "score_breakdown": result["score_breakdown"],
        "weights": result["weights"],
        "matched_skills": result["matched_skills"],
        "met_skills": result["met_skills"],
        "partial_skills": result["partial_skills"],
        "missing_skills": result["missing_skills"],
        "top_priority_gaps": result["top_priority_gaps"],
        "explanation": result["explanation"],
        "explanation_factors": result["explanation_factors"],
        "supporting_sources": [],
        "is_demonstration_data": result["is_demonstration_data"],
    }


@router.post("", response_model=Dict[str, Any], status_code=200)
@router.post("/generate", response_model=Dict[str, Any], status_code=200)
@router.post("/", response_model=Dict[str, Any], status_code=200, include_in_schema=False)
async def generate_recommendations(
    request: RecommendationRequest = Body(default_factory=RecommendationRequest),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Generate ranked career compatibility scores for the authenticated student."""
    enforce_rate_limit(f"ai:recommendations:{current_user['_id']}", settings.RATE_LIMIT_AI_PER_MINUTE)
    weights = _build_weights(request.weights)
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]}) or {}
    careers = await _load_careers(db)
    if not careers:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Career knowledge base is empty. Run the seed script to load careers.",
        )
    selected = _select_careers(careers, request)
    skills_by_id = await _load_skills_by_id(db)
    ranked = rank_careers(profile, selected, skills_by_id=skills_by_id, weights=weights)
    recommendations = [_public_rec(r) for r in ranked]

    matched_map = {r["career_id"]: r["matched_skills"] for r in ranked}
    missing_map = {r["career_id"]: r["missing_skills"] for r in ranked}
    analysis_id = f"analysis-{uuid4().hex}"
    now = datetime.now(timezone.utc)
    available_hours = request.available_hours_per_week
    if available_hours is None:
        available_hours = int(profile.get("available_hours_per_week") or 0)

    if recommendations:
        await db.recommendation_history.insert_one(
            {
                "analysis_id": analysis_id,
                "student_id": current_user["_id"],
                "algorithm_version": ALGORITHM_VERSION,
                "weights": weights.__dict__,
                "available_hours_per_week": available_hours,
                "recommendations": [
                    {
                        "career_id": rec["career_id"],
                        "career_title": rec["career_title"],
                        "match_score": rec["match_score"],
                        "compatibility_score": rec["compatibility_score"],
                        "skill_score": rec["skill_score"],
                        "score_breakdown": rec["score_breakdown"],
                        "top_priority_gaps": rec["top_priority_gaps"],
                        "matched_skills": rec["matched_skills"],
                        "missing_skills": rec["missing_skills"],
                    }
                    for rec in recommendations
                ],
                "created_at": now,
            }
        )

    explanation = (
        f"Best current match: {recommendations[0]['career_title']} with "
        f"{recommendations[0]['compatibility_score']}% compatibility "
        f"(skill readiness {recommendations[0]['skill_score']}%)."
        if recommendations
        else "No career recommendations could be computed from the available knowledge base."
    )
    return {
        "success": True,
        "data": {
            "analysis_id": analysis_id,
            "recommendations": recommendations,
            "matched_skills": matched_map,
            "missing_skills": missing_map,
            "explanation": explanation,
            "algorithm_version": ALGORITHM_VERSION,
            "generated_at": now.isoformat(),
        },
    }


@router.get("/history", response_model=Dict[str, Any])
async def get_recommendation_history(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Return the authenticated student's own recommendation history."""
    history: List[Dict[str, Any]] = []
    cursor = db.recommendation_history.find({"student_id": current_user["_id"]}).sort("created_at", -1)
    async for doc in cursor:
        safe = serialize_document(doc, include_id=True)
        created_at = safe.get("created_at")
        for rec in safe.get("recommendations", []) or []:
            history.append(
                {
                    "analysis_id": safe.get("analysis_id", ""),
                    "career_id": rec.get("career_id", ""),
                    "career_title": rec.get("career_title", ""),
                    "match_score": rec.get("match_score", 0),
                    "compatibility_score": rec.get("compatibility_score", rec.get("match_score", 0)),
                    "skill_score": rec.get("skill_score"),
                    "score_breakdown": rec.get("score_breakdown"),
                    "top_priority_gaps": rec.get("top_priority_gaps", []),
                    "matched_skills": rec.get("matched_skills", []),
                    "missing_skills": rec.get("missing_skills", []),
                    "algorithm_version": safe.get("algorithm_version", ""),
                    "created_at": created_at,
                }
            )
    return {"success": True, "data": history, "total": len(history)}


@router.get("/{career_id}/compatibility", response_model=Dict[str, Any])
async def get_career_compatibility(
    career_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Compatibility analysis of the caller against one career."""
    career_doc = await db.careers.find_one({"career_id": career_id})
    if career_doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Career '{career_id}' not found in knowledge base",
        )
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]}) or {}
    skills_by_id = await _load_skills_by_id(db)
    result = calculate_career_compatibility(profile, career_doc, skills_by_id=skills_by_id)
    data = _public_rec(result)
    data["algorithm_version"] = ALGORITHM_VERSION
    data["analyzed_at"] = datetime.now(timezone.utc).isoformat()
    return {"success": True, "data": data}
