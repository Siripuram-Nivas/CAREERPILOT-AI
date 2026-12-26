"""CareerPilot AI - Database Index Definitions and Document Helpers.

All indexes are declared once in ``INDEX_SPECS`` and applied through either
``create_indexes`` (synchronous PyMongo client, used by scripts/seed) or
``create_indexes_async`` (Motor client, used by the FastAPI lifespan).
"""

import logging
from typing import Any, Dict, Iterable, List, Tuple

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING

logger = logging.getLogger(__name__)


# (collection name, index keys, options)
IndexSpec = Tuple[str, List[Tuple[str, int]], Dict[str, Any]]

INDEX_SPECS: List[IndexSpec] = [
    # users
    ("users", [("email", ASCENDING)], {"unique": True, "name": "idx_users_email_unique"}),
    # student_profiles
    ("student_profiles", [("user_id", ASCENDING)], {"unique": True, "name": "idx_student_profiles_user_id_unique"}),
    ("student_profiles", [("technical_skills", ASCENDING)], {"name": "idx_student_profiles_skills"}),
    ("student_profiles", [("career_preferences", ASCENDING)], {"name": "idx_student_profiles_career_prefs"}),
    # refresh_tokens (Phase 4: hashed opaque tokens, rotation/reuse detection)
    ("refresh_tokens", [("token_hash", ASCENDING)], {"unique": True, "name": "idx_refresh_tokens_hash_unique"}),
    ("refresh_tokens", [("user_id", ASCENDING)], {"name": "idx_refresh_tokens_user_id"}),
    # careers
    ("careers", [("career_id", ASCENDING)], {"unique": True, "name": "idx_careers_career_id_unique"}),
    ("careers", [("is_active", ASCENDING)], {"name": "idx_careers_is_active"}),
    # skills
    ("skills", [("skill_id", ASCENDING)], {"unique": True, "name": "idx_skills_skill_id_unique"}),
    ("skills", [("category", ASCENDING)], {"name": "idx_skills_category"}),
    # assessments
    ("assessments", [("student_id", ASCENDING)], {"name": "idx_assessments_student_id"}),
    ("assessments", [("skill_id", ASCENDING)], {"name": "idx_assessments_skill_id"}),
    ("assessments", [("assessment_type", ASCENDING)], {"name": "idx_assessments_assessment_type"}),
    ("assessments", [("student_id", ASCENDING), ("taken_at", DESCENDING)], {"name": "idx_assessments_student_taken"}),
    # roadmaps
    ("roadmaps", [("student_id", ASCENDING)], {"name": "idx_roadmaps_student_id"}),
    ("roadmaps", [("career_id", ASCENDING)], {"name": "idx_roadmaps_career_id"}),
    ("roadmaps", [("is_default", ASCENDING)], {"name": "idx_roadmaps_is_default"}),
    # NOTE (Phase 4, docs/ROADMAP_DATA_MODEL.md): roadmap tasks are embedded
    # in `roadmaps` documents — the single source of task state. The former
    # `roadmap_tasks` index specs were removed so no second, conflicting
    # task store is created.
    # progress
    ("progress", [("student_id", ASCENDING)], {"name": "idx_progress_student_id"}),
    ("progress", [("roadmap_id", ASCENDING)], {"name": "idx_progress_roadmap_id"}),
    ("progress", [("task_id", ASCENDING)], {"name": "idx_progress_task_id"}),
    # recommendation_history
    ("recommendation_history", [("student_id", ASCENDING)], {"name": "idx_rec_history_student_id"}),
    ("recommendation_history", [("analysis_id", ASCENDING)], {"unique": True, "name": "idx_rec_history_analysis_id"}),
    ("recommendation_history", [("created_at", DESCENDING)], {"name": "idx_rec_history_created_at"}),
    # ai_execution_logs
    ("ai_execution_logs", [("request_id", ASCENDING)], {"unique": True, "name": "idx_ai_logs_request_id"}),
    ("ai_execution_logs", [("user_id", ASCENDING)], {"name": "idx_ai_logs_user_id"}),
    ("ai_execution_logs", [("created_at", DESCENDING)], {"name": "idx_ai_logs_created_at"}),
    ("ai_execution_logs", [("algorithm", ASCENDING)], {"name": "idx_ai_logs_algorithm"}),
]


def create_indexes(db) -> List[str]:
    """Create all indexes using a synchronous PyMongo database.

    Returns the list of index names that were ensured.
    """
    created: List[str] = []
    for collection_name, keys, options in INDEX_SPECS:
        collection = db[collection_name]
        created.append(collection.create_index(keys, **options))
    logger.info("Ensured %d database indexes", len(created))
    return created


async def create_indexes_async(db) -> List[str]:
    """Create all indexes using a Motor (async) database.

    Every ``create_index`` coroutine is awaited so indexes are actually
    created before the application starts serving requests.
    """
    created: List[str] = []
    for collection_name, keys, options in INDEX_SPECS:
        collection = db[collection_name]
        created.append(await collection.create_index(keys, **options))
    logger.info("Ensured %d database indexes", len(created))
    return created


# ---------------------------------------------------------------------------
# Document serialization helpers
# ---------------------------------------------------------------------------

# Internal fields that must never be returned to API clients.
_INTERNAL_FIELDS = {"password_hash", "jwt_token_version", "token_version", "token_hash", "rotated_to_hash"}


def _serialize_value(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, dict):
        return {
            key: _serialize_value(item)
            for key, item in value.items()
            if key not in _INTERNAL_FIELDS
        }
    if isinstance(value, (list, tuple)):
        return [_serialize_value(item) for item in value]
    return value


def serialize_document(doc: Dict[str, Any], *, include_id: bool = False) -> Dict[str, Any]:
    """Convert a MongoDB document into an API-safe JSON-compatible dict.

    - ``_id`` is converted to ``id`` only when ``include_id`` is True and the
      raw ``_id`` is never leaked under its database name.
    - Nested ``ObjectId`` values are converted to strings.
    - Sensitive/internal fields (password hashes, token versions) are removed.
    - ``datetime`` values are left as-is so Pydantic/FastAPI can serialize them
      to ISO-8601 consistently.
    """
    result: Dict[str, Any] = {}
    for key, value in doc.items():
        if key in _INTERNAL_FIELDS:
            continue
        if key == "_id":
            if include_id:
                result["id"] = str(value)
            continue
        result[key] = _serialize_value(value)
    return result
