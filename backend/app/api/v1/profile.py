"""CareerPilot AI - Student Profile API Endpoints (canonical).

  GET   /api/v1/profile             - authenticated student's profile
  PUT   /api/v1/profile             - update/upsert profile (supplied fields)
  PATCH /api/v1/profile             - partial profile update
  GET   /api/v1/profile/completion  - completion based on required fields

Legacy aliases remain under /api/v1/users/profile (see users.py).
"""

import logging
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.dependencies import get_current_user
from app.database.connection import get_db
from app.schemas.common import ApiResponse
from app.schemas.profile import ProfileCompletion, ProfileOut, ProfileUpdate
from app.services.profile_service import (
    apply_profile_update,
    build_new_profile_document,
    compute_profile_completion,
    get_profile_document,
    profile_to_public,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["profile"])


@router.get(
    "",
    response_model=ApiResponse[ProfileOut],
    status_code=status.HTTP_200_OK,
)
async def get_profile(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Get the authenticated student's profile (ownership enforced by JWT)."""
    profile = await get_profile_document(db, current_user)
    if profile is None:
        if current_user.get("is_guest"):
            profile = build_new_profile_document(current_user)
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Profile not found",
            )
    return {
        "success": True,
        "data": profile_to_public(profile, current_user).model_dump(),
    }


async def _handle_profile_update(
    payload: ProfileUpdate,
    current_user: Dict[str, Any],
    db,
) -> Dict[str, Any]:
    # Only fields explicitly provided and not null are applied; extra fields
    # (user_id, email, ...) are rejected by ProfileUpdate validation.
    updates = payload.model_dump(exclude_unset=True, exclude_none=True)
    profile = await apply_profile_update(db, current_user, updates)
    return {
        "success": True,
        "data": profile_to_public(profile, current_user).model_dump(),
        "message": "Profile updated successfully",
    }


@router.put(
    "",
    response_model=ApiResponse[ProfileOut],
    status_code=status.HTTP_200_OK,
)
async def update_profile_put(
    payload: ProfileUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Update the authenticated student's profile with supplied fields.

    Omitted or null fields are left untouched (safe partial semantics), so a
    PUT can never wipe unrelated profile data accidentally.
    """
    return await _handle_profile_update(payload, current_user, db)


@router.patch(
    "",
    response_model=ApiResponse[ProfileOut],
    status_code=status.HTTP_200_OK,
)
async def update_profile_patch(
    payload: ProfileUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Partially update the authenticated student's profile.

    Only the fields included in the request body are changed.
    """
    return await _handle_profile_update(payload, current_user, db)


@router.get(
    "/completion",
    response_model=ApiResponse[ProfileCompletion],
    status_code=status.HTTP_200_OK,
)
async def get_profile_completion(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Return profile completion calculated from the 12 required fields."""
    profile = await get_profile_document(db, current_user)
    completion = compute_profile_completion(profile, current_user)
    return {"success": True, "data": completion.model_dump()}
