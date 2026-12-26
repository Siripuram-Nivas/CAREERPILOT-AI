"""CareerPilot AI - Skills Knowledge Base API Endpoints.

  GET /api/v1/skills - list all active skills
"""

import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends

from app.database.connection import get_db
from app.schemas.career import SkillListResponse, SkillSummary

logger = logging.getLogger(__name__)

router = APIRouter(tags=["skills"])


@router.get("", response_model=SkillListResponse, status_code=200)
async def list_skills(
    db=Depends(get_db),
) -> Dict[str, Any]:
    """List all active skill definitions from the knowledge base."""
    skills: List[SkillSummary] = []
    cursor = db.skills.find({"is_active": {"$ne": False}})
    async for skill in cursor:
        skills.append(SkillSummary.from_document(skill))

    return {
        "success": True,
        "data": skills,
        "total": len(skills),
    }
