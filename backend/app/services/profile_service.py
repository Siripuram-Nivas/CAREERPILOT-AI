"""Student profile persistence and completion logic.

Ownership rule: every database query filters by the authenticated user's
``_id`` (stored as ``student_profiles.user_id``). Callers pass the MongoDB
user document obtained from the validated JWT dependency; client-supplied
identifiers are never accepted.
"""

import logging
from typing import Any, Dict, List, Optional

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.schemas.common import utcnow
from app.schemas.profile import (
    REQUIRED_PROFILE_FIELDS,
    ProfileCompletion,
    ProfileOut,
    _POSITIVE_NUMERIC_FIELDS,
)

logger = logging.getLogger(__name__)

# Default values used when a profile document is created.
PROFILE_DEFAULTS: Dict[str, Any] = {
    "college": "",
    "academic_branch": "",
    "current_year": None,
    "education_level": "",
    "programming_languages": [],
    "technical_skills": [],
    "skill_proficiency": {},
    "tools_and_frameworks": [],
    "projects": [],
    "certifications": [],
    "interests": [],
    "target_career": None,
    "preferred_learning_path": None,
    "career_preferences": [],
    "available_hours_per_week": 0,
    "learning_preferences": None,
    "completed_courses": [],
    "assessment_ids": [],
    "learning_goals": [],
}


def build_new_profile_document(
    user: Dict[str, Any],
    overrides: Optional[Dict[str, Any]] = None,
    now=None,
) -> Dict[str, Any]:
    """Build a complete new profile document bound to the user's ObjectId."""
    now = now or utcnow()
    doc: Dict[str, Any] = {
        **PROFILE_DEFAULTS,
        "user_id": user["_id"],
        "full_name": user.get("full_name", ""),
        "email": user.get("email", ""),
        "created_at": now,
        "updated_at": now,
    }
    if overrides:
        for key, value in overrides.items():
            if value is not None and key not in {"_id", "user_id", "created_at", "updated_at"}:
                doc[key] = value
    return doc


async def create_profile_for_user(
    db,
    user: Dict[str, Any],
    overrides: Optional[Dict[str, Any]] = None,
    now=None,
) -> Dict[str, Any]:
    """Insert the 1:1 profile for a user. Returns the stored document."""
    doc = build_new_profile_document(user, overrides=overrides, now=now)
    await db.student_profiles.insert_one(doc)
    logger.info("Profile created for user_id=%s", str(user["_id"]))
    return doc


async def get_profile_document(db, user: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Fetch the authenticated user's profile only (ownership enforced)."""
    return await db.student_profiles.find_one({"user_id": user["_id"]})


async def update_profile(
    db,
    user: Dict[str, Any],
    updates: Dict[str, Any],
) -> Dict[str, Any]:
    """Apply a safe partial update to the authenticated user's profile.

    - Only non-null fields supplied by the caller are written.
    - Unrelated fields are never overwritten with null/empty defaults.
    - Creates the profile if it does not exist (registered before profile
      creation completed), enforcing uniqueness through ``user_id``.
    - Keeps ``users.full_name`` in sync when the profile's full name changes.
    """
    now = utcnow()
    safe_updates = {
        key: value
        for key, value in updates.items()
        if value is not None
        and key not in {"_id", "user_id", "email", "created_at", "updated_at"}
    }
    safe_updates["updated_at"] = now

    existing = await db.student_profiles.find_one({"user_id": user["_id"]})

    if existing is None:
        doc = build_new_profile_document(user, overrides=safe_updates, now=now)
        try:
            await db.student_profiles.insert_one(doc)
            logger.info("Profile created during update for user_id=%s", str(user["_id"]))
        except DuplicateKeyError:
            # Another request created it concurrently; fall through to update.
            await db.student_profiles.update_one(
                {"user_id": user["_id"]},
                {"$set": safe_updates},
            )
        return await db.student_profiles.find_one({"user_id": user["_id"]})

    await db.student_profiles.update_one(
        {"user_id": user["_id"]},
        {"$set": safe_updates},
    )

    if "full_name" in safe_updates:
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"full_name": safe_updates["full_name"], "updated_at": now}},
        )

    logger.info("Profile updated for user_id=%s", str(user["_id"]))
    return await db.student_profiles.find_one({"user_id": user["_id"]})


async def apply_profile_update(
    db,
    user: Dict[str, Any],
    updates: Dict[str, Any],
) -> Dict[str, Any]:
    """Update only supplied fields; create the profile when absent.

    An empty update still ensures the profile exists without touching
    timestamps of an existing profile.
    """
    if not updates:
        existing = await db.student_profiles.find_one({"user_id": user["_id"]})
        if existing is not None:
            return existing
        return await create_profile_for_user(db, user)
    return await update_profile(db, user, updates)


def _is_field_filled(field_name: str, value: Any) -> bool:
    if field_name in _POSITIVE_NUMERIC_FIELDS:
        return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) > 0
    return True


def compute_profile_completion(
    profile: Optional[Dict[str, Any]],
    user: Optional[Dict[str, Any]] = None,
) -> ProfileCompletion:
    """Compute completion percentage from the 12 required profile fields."""
    profile = profile or {}
    completed: List[str] = []
    missing: List[str] = []

    for field_name in REQUIRED_PROFILE_FIELDS:
        value = profile.get(field_name)
        if field_name == "email" and not value and user:
            value = user.get("email")
        if field_name == "full_name" and not value and user:
            value = user.get("full_name")
        if _is_field_filled(field_name, value):
            completed.append(field_name)
        else:
            missing.append(field_name)

    total = len(REQUIRED_PROFILE_FIELDS)
    percentage = int(round(len(completed) / total * 100)) if total else 0
    return ProfileCompletion(
        completion_percentage=percentage,
        completed_fields=completed,
        missing_fields=missing,
        total_fields=total,
        is_complete=len(missing) == 0,
    )


def profile_to_public(
    profile: Optional[Dict[str, Any]],
    user: Optional[Dict[str, Any]] = None,
) -> Optional[ProfileOut]:
    if profile is None:
        return None
    return ProfileOut.from_document(profile, user=user)
