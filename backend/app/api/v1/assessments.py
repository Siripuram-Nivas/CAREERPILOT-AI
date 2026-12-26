"""CareerPilot AI - Assessments API Endpoints (Phase 3).

  GET  /api/v1/assessments/questions?skill_id=...  - questions (NO answers)
  POST /api/v1/assessments/submit                  - server-scored attempt
  POST /api/v1/assessments                         - manual result record (legacy)
  GET  /api/v1/assessments/history                 - caller's history
  GET  /api/v1/assessments/{assessment_id}         - one owned assessment
  GET  /api/v1/assessments                         - list caller's assessments

Scoring lives in ``app.services.assessment_service`` with the server-side
bank in ``app.ai_engine.assessments.question_bank``. Correct answers are
never serialized (before or after submission). Ownership via JWT only.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.rate_limit import enforce_rate_limit
from app.database.connection import get_db
from app.database.schemas import serialize_document
from app.services import assessment_service
from app.services.profile_service import update_profile as update_profile_doc

logger = logging.getLogger(__name__)

router = APIRouter(tags=["assessments"])


class AssessmentCreate(BaseModel):
    """Manual assessment record payload (Phase 2 contract, preserved)."""

    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    assessment_type: str = Field(default="skill_assessment", min_length=1, max_length=100)
    skill_id: Optional[str] = Field(default=None, max_length=100)
    score: Optional[float] = Field(default=None, ge=0)
    max_score: Optional[float] = Field(default=None, gt=0)
    result: Optional[str] = Field(default=None, max_length=50)
    notes: Optional[str] = Field(default=None, max_length=2000)


class AnswerItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    selected_index: int


class AssessmentSubmit(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    skill_id: str = Field(min_length=1, max_length=100)
    answers: List[AnswerItem] = Field(min_length=1, max_length=20)
    update_profile: bool = False


def _strip_answers(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _strip_answers(v) for k, v in value.items() if k != "correct_index"}
    if isinstance(value, list):
        return [_strip_answers(v) for v in value]
    return value


def _serialize_assessment(doc: Dict[str, Any]) -> Dict[str, Any]:
    safe = serialize_document(doc, include_id=True)
    safe.pop("student_id", None)
    return _strip_answers(safe)


@router.get("/questions", response_model=Dict[str, Any])
async def get_questions(
    skill_id: str = Query(...),
    count: Optional[int] = Query(default=None, ge=1, le=50),
    shuffle: bool = Query(default=False),
    seed: Optional[int] = Query(default=None),
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return client-safe questions (balanced selection, optional seeded shuffle)."""
    skill = "-".join(skill_id.strip().lower().split())
    try:
        questions = assessment_service.select_questions(skill, count=count, shuffle=shuffle, seed=seed)
    except LookupError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No assessment available for skill '{skill}'",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    return {
        "success": True,
        "data": {"skill_id": skill, "questions": questions, "total": len(questions)},
    }


class AdaptiveRequest(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    skill_id: str = Field(min_length=1, max_length=100)
    answers: List[AnswerItem] = Field(default_factory=list, max_length=20)
    count: int = Field(default=3, ge=1, le=50)


@router.post("/adaptive", response_model=Dict[str, Any])
async def adaptive_assessment(
    payload: AdaptiveRequest,
    current_user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    """One adaptive step (stateless): validate answers-so-far, return next question.

    Correct answers step difficulty up/same, incorrect answers step down.
    The returned estimate is provisional; final scoring/persistence happens
    via POST /assessments/submit with the collected answers.
    """
    enforce_rate_limit(f"assessment:{current_user['_id']}", settings.RATE_LIMIT_ASSESSMENT_PER_MINUTE)
    skill = "-".join(payload.skill_id.strip().lower().split())
    try:
        result = assessment_service.adaptive_next(
            skill, [a.model_dump() for a in payload.answers], count=payload.count
        )
    except LookupError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No assessment available for skill '{skill}'",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    return {"success": True, "data": {"skill_id": skill, **result}}


@router.post("/submit", response_model=Dict[str, Any], status_code=201)
async def submit_assessment(
    payload: AssessmentSubmit,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Score a submitted attempt server-side and record it for the caller."""
    enforce_rate_limit(f"assessment:{current_user['_id']}", settings.RATE_LIMIT_ASSESSMENT_PER_MINUTE)
    skill = "-".join(payload.skill_id.strip().lower().split())
    profile = await db.student_profiles.find_one({"user_id": current_user["_id"]}) or {}
    current_skills = dict(profile.get("skill_proficiency", {}) or {})

    try:
        result = assessment_service.score_submission(
            skill,
            [a.model_dump() for a in payload.answers],
            current_proficiency=current_skills.get(skill),
            update_profile=payload.update_profile,
        )
    except LookupError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No assessment available for skill '{skill}'",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    now = datetime.now(timezone.utc)
    assessment_id = f"assessment-{uuid4().hex}"
    doc: Dict[str, Any] = {
        "assessment_id": assessment_id,
        "student_id": current_user["_id"],
        "assessment_type": "skill_quiz",
        "skill_id": skill,
        "score": result["score"],
        "max_score": result["max_score"],
        "percentage": result["percentage"],
        "result": result["result"],
        "passed": result["passed"],
        "suggested_proficiency": result["suggested_proficiency"],
        "answers": result["answers"],
        "taken_at": now,
        "created_at": now,
        "updated_at": now,
    }
    await db.assessments.insert_one(doc)

    profile_updated = False
    if result["profile_update"]:
        merged = {**current_skills, **result["profile_update"]}
        updated_profile = await update_profile_doc(
            db, current_user, {"skill_proficiency": merged}
        )
        profile_updated = updated_profile is not None
        current_skills = merged

    # Data-derived next steps: careers requiring this skill + their learning task.
    recommendations: List[Dict[str, Any]] = []
    async for career in db.careers.find({"is_active": {"$ne": False}}):
        reqs = career.get("required_skills", []) or []
        match = next((r for r in reqs if isinstance(r, dict) and r.get("skill_id") == skill), None)
        if not match:
            continue
        task = next(
            (
                t
                for t in (career.get("learning_tasks") or [])
                if isinstance(t, dict) and t.get("skill_id") == skill
            ),
            None,
        )
        recommendations.append(
            {
                "career_id": career.get("career_id", ""),
                "career_title": career.get("title") or career.get("name") or career.get("career_id", ""),
                "required_proficiency": match.get("required_proficiency", "intermediate"),
                "current_proficiency": current_skills.get(skill, "unknown"),
                "suggested_learning_task": (task or {}).get("title") if task else None,
                "note": (
                    "Assessed skill requirement progressed toward this career."
                    if result["passed"]
                    else "Focus on this learning task, then retake the assessment."
                ),
            }
        )

    logger.info(
        "Assessment submitted assessment_id=%s skill=%s score=%s/%s user_id=%s",
        assessment_id,
        skill,
        result["score"],
        result["max_score"],
        str(current_user["_id"]),
    )
    return {
        "success": True,
        "data": {
            "assessment_id": assessment_id,
            "skill_id": skill,
            "score": result["score"],
            "max_score": result["max_score"],
            "percentage": result["percentage"],
            "result": result["result"],
            "passed": result["passed"],
            "suggested_proficiency": result["suggested_proficiency"],
            "observed_score": result["observed_score"],
            "estimated_mastery": result["estimated_mastery"],
            "confirmed_proficiency": result["confirmed_proficiency"],
            "current_proficiency": current_skills.get(skill, "unknown"),
            "profile_updated": profile_updated,
            "answers": _strip_answers(result["answers"]),
            "recommendation": result["recommendation"],
            "next_steps": result["next_steps"],
            "career_recommendations": recommendations,
            "recorded_at": now.isoformat(),
        },
        "message": "Assessment submitted successfully",
    }


@router.post("", response_model=Dict[str, Any], status_code=201)
@router.post("/", response_model=Dict[str, Any], status_code=201, include_in_schema=False)
async def create_assessment(
    payload: AssessmentCreate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Create a manual assessment record owned by the authenticated student."""
    if payload.max_score is not None and payload.score is not None and payload.score > payload.max_score:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="score cannot exceed max_score",
        )

    now = datetime.now(timezone.utc)
    assessment_id = f"assessment-{uuid4().hex}"
    doc: Dict[str, Any] = {
        "assessment_id": assessment_id,
        "student_id": current_user["_id"],
        "assessment_type": payload.assessment_type,
        "skill_id": "-".join((payload.skill_id or "").strip().lower().split()) or None,
        "score": payload.score,
        "max_score": payload.max_score,
        "result": payload.result,
        "notes": payload.notes,
        "taken_at": now,
        "created_at": now,
        "updated_at": now,
    }
    await db.assessments.insert_one(doc)
    logger.info(
        "Assessment created assessment_id=%s user_id=%s",
        assessment_id,
        str(current_user["_id"]),
    )
    return {
        "success": True,
        "data": {"assessment_id": assessment_id, "recorded_at": now.isoformat()},
        "message": "Assessment created successfully",
    }


@router.get("/history", response_model=Dict[str, Any])
async def get_assessment_history(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get the assessment history for the authenticated student."""
    items: List[Dict[str, Any]] = []
    cursor = db.assessments.find({"student_id": current_user["_id"]}).sort("taken_at", -1)
    async for doc in cursor:
        items.append(_serialize_assessment(doc))
    return {"success": True, "data": items, "total": len(items)}


@router.get("/{assessment_id}", response_model=Dict[str, Any])
async def get_assessment(
    assessment_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get one assessment owned by the authenticated student."""
    doc = await db.assessments.find_one(
        {"assessment_id": assessment_id, "student_id": current_user["_id"]}
    )
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assessment not found",
        )
    return {"success": True, "data": _serialize_assessment(doc)}


@router.get("", response_model=Dict[str, Any])
@router.get("/", response_model=Dict[str, Any], include_in_schema=False)
async def list_assessments(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """List the authenticated student's assessments."""
    items: List[Dict[str, Any]] = []
    cursor = db.assessments.find({"student_id": current_user["_id"]}).sort("taken_at", -1)
    async for doc in cursor:
        items.append(_serialize_assessment(doc))
    return {"success": True, "data": items, "total": len(items)}
