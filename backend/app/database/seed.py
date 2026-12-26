"""Idempotent CareerPilot AI seed script for careers and skills.

Usage (from the backend directory):
    python -m app.database.seed

- Requires a reachable MongoDB configured through MONGODB_URI / DATABASE_NAME.
- Uses upserts on stable identifiers (``skill_id``, ``career_id``) so repeated
  runs never create duplicates.
- Never deletes or overwrites custom records; only the documented seed
  identifiers are touched.
- Seeds no student users/profiles (synthetic demo content stays separate from
  real accounts).
- Refuses to run (exit code 1) when MongoDB is not reachable.
"""

import json
import logging
import sys
from typing import Any, Dict

from pymongo import UpdateOne

from app.core.config import settings
from app.database.connection import close_mongodb_client, get_sync_db
from app.database.schemas import create_indexes
from app.database.seed_data import (
    DATA_SOURCE,
    SEED_VERSION,
    career_documents,
    skill_documents,
)
from app.schemas.common import utcnow

logger = logging.getLogger(__name__)


def _summary(result, processed: int) -> Dict[str, Any]:
    return {
        "processed": processed,
        "upserted": int(getattr(result, "upserted_count", 0)),
        "matched": int(getattr(result, "matched_count", 0)),
        "modified": int(getattr(result, "modified_count", 0)),
    }


def run_seed(db) -> Dict[str, Any]:
    """Upsert demonstration skills and careers into the given database.

    Safe to call repeatedly. Returns a statistics dictionary.
    """
    now = utcnow()
    skills = skill_documents()
    careers = career_documents()

    skill_ops = [
        UpdateOne(
            {"skill_id": doc["skill_id"]},
            {
                "$set": {**doc, "updated_at": now},
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )
        for doc in skills
    ]
    career_ops = [
        UpdateOne(
            {"career_id": doc["career_id"]},
            {
                "$set": {**doc, "updated_at": now},
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )
        for doc in careers
    ]

    skill_result = db.skills.bulk_write(skill_ops, ordered=False)
    career_result = db.careers.bulk_write(career_ops, ordered=False)

    return {
        "seed_version": SEED_VERSION,
        "data_source": DATA_SOURCE,
        "database": settings.DATABASE_NAME,
        "skills": _summary(skill_result, len(skills)),
        "careers": _summary(career_result, len(careers)),
    }


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    from app.database.connection import get_mongodb_sync_client

    client = get_mongodb_sync_client()
    try:
        client.admin.command("ping")
    except Exception as exc:
        print(
            "ERROR: Cannot seed because MongoDB is not reachable at the configured "
            f"MONGODB_URI (database '{settings.DATABASE_NAME}'). "
            f"Reason: {type(exc).__name__}. "
            "Check MONGODB_URI / DATABASE_NAME and that MongoDB (local or Atlas) is running.",
            file=sys.stderr,
        )
        close_mongodb_client()
        return 1

    try:
        database = get_sync_db()
        # Ensure unique indexes exist before upserting (email/career_id/skill_id...).
        create_indexes(database)
        stats = run_seed(database)
        print(json.dumps(stats, indent=2, default=str))
        print(
            f"Seed complete: {stats['skills']['processed']} demonstration skills and "
            f"{stats['careers']['processed']} demonstration careers are present."
        )
        return 0
    except Exception as exc:
        print(f"ERROR: Seed failed: {type(exc).__name__}", file=sys.stderr)
        logger.exception("Seed failed")
        return 1
    finally:
        close_mongodb_client()


if __name__ == "__main__":
    raise SystemExit(main())
