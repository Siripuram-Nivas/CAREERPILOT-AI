"""CareerPilot AI - AI Coach API Endpoints (Phase 7: RAG-grounded chat).

Preserved contracts:
  POST /analyze      - deterministic agent analysis (existing)
  POST /skill-gaps   - profile skill summary (existing)

New:
  POST /chat         - retrieval-grounded answer (optional auth; profile facts
                        come from the caller's own DB profile when a valid
                        Bearer token is present — never another student's)
  GET  /rag/status   - index/provider status (no secrets)
  POST /ingest       - admin-key-protected re-indexing
"""

import logging
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request, status

from app.ai_engine.agent import CareerCoachAgent
from app.database.connection import get_db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ai-coach"])


@router.post("/analyze", response_model=Dict[str, Any], status_code=200, tags=["ai-coach"])
async def analyze_career(
    student_profile: Dict[str, Any] = Body(...),
    target_career_id: str = Body(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Analyze student profile and provide career recommendations."""
    logger.info("Career analysis request received")
    agent = CareerCoachAgent(db=db)
    result = agent.analyze(student_profile, target_career_id)
    return result


@router.post("/skill-gaps", response_model=Dict[str, Any], status_code=200, tags=["ai-coach"])
async def analyze_skill_gaps(
    message: str = Body(...),
    profile: Dict[str, Any] = Body(...),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Analyze skill gaps for a given message and profile."""
    logger.info("Skill gap analysis request received")
    student_skills = profile.get("skill_proficiency", {}) if profile else {}
    return {
        "response": f"Your current skills: {', '.join(student_skills.keys()) if student_skills else 'none assessed yet'}. Would you like me to analyze skill gaps for a specific career path, such as Full Stack Developer, Data Analyst, or AI/ML Engineer?",
        "sources": [],
        "confidence": 0.8,
    }


async def _optional_user(request: Request, db) -> Optional[Dict[str, Any]]:
    """Resolve the caller from a Bearer token when present (never required)."""
    auth = request.headers.get("authorization") or ""
    if not auth.lower().startswith("bearer "):
        return None
    from app.core.security import decode_access_token

    payload = decode_access_token(auth[7:].strip())
    if not payload:
        return None
    from bson import ObjectId
    from bson.errors import InvalidId

    try:
        oid = ObjectId(payload.get("sub", ""))
    except (InvalidId, TypeError):
        return None
    return await db.users.find_one({"_id": oid})


async def _profile_facts(db, user, supplied_profile: Dict[str, Any]) -> list:
    """Deterministic profile facts (backend engine only — never LLM-derived)."""
    facts: list = []
    profile: Dict[str, Any] = {}
    if user is not None:
        profile = await db.student_profiles.find_one({"user_id": user["_id"]}) or {}
    if not profile and supplied_profile:
        profile = supplied_profile

    skills = profile.get("skill_proficiency", {}) or {}
    confirmed = [k for k, v in skills.items() if v in ("beginner", "intermediate", "advanced")]
    if confirmed:
        facts.append(f"Confirmed skills: {', '.join(sorted(confirmed))}")
    if profile.get("target_career"):
        facts.append(f"Stated target career: {profile['target_career']}")

    # Deterministic recommendation + gaps for the target (or best) career.
    try:
        from app.ai_engine.recommendations.scoring import (
            identify_skill_gaps,
            rank_careers,
            requirements_from_career_doc,
        )

        careers = []
        async for career in db.careers.find({"is_active": {"$ne": False}}):
            careers.append(career)
        if careers:
            ranked = rank_careers(profile, careers)
            if ranked:
                top = ranked[0]
                facts.append(
                    f"Top deterministic recommendation: {top['career_title']} "
                    f"at {top['compatibility_score']}% compatibility "
                    f"(skill readiness {top['skill_score']}%)."
                )
            target_id = profile.get("target_career")
            target_doc = next((c for c in careers if c.get("career_id") == target_id), None)
            if target_doc is not None:
                gaps = identify_skill_gaps(skills, requirements_from_career_doc(target_doc))
                if gaps["summary"]["priority_gaps"]:
                    facts.append(
                        f"Priority skill gaps for {target_doc.get('title', target_id)}: "
                        f"{', '.join(gaps['summary']['priority_gaps'][:3])}"
                    )
    except Exception as exc:  # DB unavailable in dev-offline mode: facts stay minimal
        logger.info("Profile facts unavailable category=%s", type(exc).__name__)

    # Current roadmap next steps (caller's own roadmap only).
    try:
        roadmap_id = profile.get("current_roadmap_id")
        if roadmap_id and user is not None:
            roadmap = await db.roadmaps.find_one(
                {"roadmap_id": roadmap_id, "student_id": user["_id"]}
            )
            if roadmap:
                pending = [
                    t["title"] for t in (roadmap.get("tasks") or [])
                    if t.get("completion_status") != "complete"
                ][:3]
                if pending:
                    facts.append(f"Next roadmap tasks: {', '.join(pending)}")
    except Exception:
        pass
    return facts


@router.post("/chat", response_model=Dict[str, Any], status_code=200, tags=["ai-coach"])
async def chat(
    request: Request,
    message: str = Body(...),
    profile: Dict[str, Any] = Body(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Grounded coach answer: retrieval + deterministic profile facts.

    Sources are genuine indexed documents only. When retrieval finds no
    relevant evidence the response says so (insufficient_evidence) instead
    of inventing an answer.
    """
    from app.core.config import settings
    from app.core.rate_limit import client_ip, enforce_rate_limit

    if not message or not str(message).strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="message is required")
    started = time.perf_counter()
    user = await _optional_user(request, db)
    facts = await _profile_facts(db, user, profile or {})
    enforce_rate_limit(
        f"ai:coach:{user['_id'] if user else client_ip(request)}",
        settings.RATE_LIMIT_AI_PER_MINUTE,
    )
    from app.ai_engine.rag.generation import answer_question

    result = answer_question(str(message), profile_facts=facts)
    duration_ms = round((time.perf_counter() - started) * 1000, 1)
    logger.info(
        "coach_chat request_id=%s user_id=%s retrieval=%s docs=%s provider=%s mode=%s duration_ms=%s sources=%s",
        getattr(request.state, "request_id", None),
        str(user["_id"]) if user else "anonymous",
        result["retrieval_status"],
        result["documents_retrieved"],
        result["llm_provider"],
        result["generation_mode"],
        duration_ms,
        ",".join(s["document_id"] for s in result["sources"][:5]),
    )
    return {
        "response": result["response"],
        "sources": result["sources"],
        "retrieval_status": result["retrieval_status"],
        "generation_mode": result["generation_mode"],
        "llm_provider": result["llm_provider"],
        "documents_retrieved": result["documents_retrieved"],
        "confidence": 0.8 if result["retrieval_status"] == "ok" else 0.0,
    }


@router.get("/rag/status", response_model=Dict[str, Any], status_code=200, tags=["ai-coach"])
async def rag_status() -> Dict[str, Any]:
    """Index/provider status without exposing any secret or URI."""
    from app.ai_engine.rag.ingest import index_stats
    from app.core.config import settings

    stats = index_stats()
    return {
        "indexed_chunks": stats["chunks"],
        "indexed_documents": stats["documents"],
        "collection": stats["collection"],
        "embedding_provider": "tfidf",
        "llm_provider": (settings.LLM_PROVIDER or "local").lower(),
        "llm_available": bool(settings.LLM_PROVIDER == "openai" and settings.LLM_API_KEY),
        "generation_mode": "llm" if (settings.LLM_PROVIDER == "openai" and settings.LLM_API_KEY) else "extractive",
    }


@router.post("/ingest", response_model=Dict[str, Any], status_code=200, tags=["ai-coach"])
async def ingest_documents(
    request: Request,
    x_admin_key: str = Header(default=None),
) -> Dict[str, Any]:
    """Admin-protected (re)indexing. Disabled unless ADMIN_API_KEY is set."""
    from app.ai_engine.rag.ingest import ingest_all
    from app.core.config import settings

    if not settings.ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Ingestion is disabled: ADMIN_API_KEY is not configured",
        )
    if not x_admin_key or x_admin_key != settings.ADMIN_API_KEY:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid admin key")
    started = time.perf_counter()
    stats = ingest_all()
    logger.info(
        "rag_ingest request_id=%s documents=%s chunks=%s duration_ms=%s",
        getattr(request.state, "request_id", None),
        stats.get("documents"),
        stats.get("chunks"),
        round((time.perf_counter() - started) * 1000, 1),
    )
    return {"success": True, "data": stats}
