"""CareerPilot AI - Career Knowledge Base API Endpoints.

  GET /api/v1/careers              - list active careers
  GET /api/v1/careers/{career_id}  - detailed career definition
"""

import logging
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status

from app.database.connection import get_db
from app.schemas.career import (
    CareerDetail,
    CareerDetailResponse,
    CareerListResponse,
    CareerSummary,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["careers"])


@router.get("", response_model=CareerListResponse, status_code=200)
async def list_careers(
    db=Depends(get_db),
) -> Dict[str, Any]:
    """List all active careers in the knowledge base."""
    careers: List[CareerSummary] = []
    cursor = db.careers.find({"is_active": {"$ne": False}})
    async for career in cursor:
        careers.append(CareerSummary.from_document(career))

    return {
        "success": True,
        "data": careers,
        "total": len(careers),
    }


@router.get(
    "/{career_id}",
    response_model=CareerDetailResponse,
    status_code=200,
)
async def get_career(
    career_id: str,
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get a career's full definition by its stable ``career_id``."""
    career_doc = await db.careers.find_one({"career_id": career_id})
    if career_doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Career '{career_id}' not found in knowledge base",
        )

    return {
        "success": True,
        "data": CareerDetail.from_document(career_doc),
    }
