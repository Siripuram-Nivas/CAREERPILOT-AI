"""CareerPilot AI - Legacy User/Profile API Endpoints.

The canonical profile API lives at /api/v1/profile (profile.py). These
routes are retained under the existing /api/v1/users prefix for backward
compatibility and delegate to the same authenticated service layer.
"""

import logging
from typing import Any, Dict

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import ValidationError

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.schemas.common import ApiResponse
from app.schemas.profile import ProfileCompletion, ProfileOut, ProfileUpdate
from app.services.profile_service import (
    apply_profile_update,
    compute_profile_completion,
    get_profile_document,
    profile_to_public,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["users"])

_CAREER_PREFERENCE_FIELDS = (
    "career_preferences",
    "target_career",
    "preferred_learning_path",
    "available_hours_per_week",
    "learning_preferences",
)


@router.post(
    "/profile",
    response_model=ApiResponse[ProfileOut],
    status_code=status.HTTP_200_OK,
)
async def set_profile_legacy(
    profile_data: Dict[str, Any] = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Legacy alias for updating the authenticated user's profile."""
    try:
        payload = ProfileUpdate.model_validate(profile_data)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Validation failed: " + "; ".join(
                f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
                for err in exc.errors()
            ),
        )
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    profile = await apply_profile_update(db, current_user, updates)
    return {
        "success": True,
        "data": profile_to_public(profile, current_user).model_dump(),
        "message": "Profile updated successfully",
    }


@router.get(
    "/profile",
    response_model=ApiResponse[ProfileOut],
    status_code=status.HTTP_200_OK,
)
async def get_profile_legacy(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Legacy alias for retrieving the authenticated user's profile."""
    profile = await get_profile_document(db, current_user)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )
    return {
        "success": True,
        "data": profile_to_public(profile, current_user).model_dump(),
    }


@router.post(
    "/profile/completion",
    response_model=ApiResponse[ProfileCompletion],
    status_code=status.HTTP_200_OK,
)
async def get_profile_completion_legacy(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Legacy alias for profile completion."""
    profile = await get_profile_document(db, current_user)
    completion = compute_profile_completion(profile, current_user)
    return {"success": True, "data": completion.model_dump()}


@router.post(
    "/career-preferences",
    response_model=ApiResponse[ProfileOut],
    status_code=status.HTTP_200_OK,
)
async def set_career_preferences(
    preferences: Dict[str, Any] = Body(...),
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Update career/learning preference fields on the user's profile.

    Accepts either the documented field names or a legacy ``preferences``
    key containing the list of career preferences.
    """
    if not isinstance(preferences, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Preferences payload must be an object",
        )

    candidate: Dict[str, Any] = {}
    if "preferences" in preferences and "career_preferences" not in preferences:
        candidate["career_preferences"] = preferences["preferences"]
    for field in _CAREER_PREFERENCE_FIELDS:
        if field in preferences:
            candidate[field] = preferences[field]

    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No career preference fields provided",
        )

    try:
        payload = ProfileUpdate.model_validate(candidate)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Validation failed: " + "; ".join(
                f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
                for err in exc.errors()
            ),
        )

    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    profile = await apply_profile_update(db, current_user, updates)
    return {
        "success": True,
        "data": profile_to_public(profile, current_user).model_dump(),
        "message": "Career preferences updated successfully",
    }
