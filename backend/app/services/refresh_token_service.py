"""Refresh-token storage, rotation and reuse detection (Phase 4).

Refresh tokens are opaque random strings. Only their SHA-256 hash is stored
(collection ``refresh_tokens``), so a database leak does not leak usable
tokens. Rotation: each use marks the presented token ``rotated`` and issues a
new one in the same family. Presenting an already-rotated/revoked token is
treated as reuse (possible theft) and revokes **all** of the user's tokens.
"""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4

from bson import ObjectId

from app.core.config import settings

logger = logging.getLogger(__name__)

TOKEN_BYTES = 48


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256((token or "").encode("utf-8")).hexdigest()


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _revoke_matching(db, query: Dict[str, Any]) -> int:
    count = 0
    cursor = db.refresh_tokens.find(query)
    async for doc in cursor:
        if doc.get("status") in ("active", "rotated"):
            await db.refresh_tokens.update_one(
                {"_id": doc["_id"]},
                {"$set": {"status": "revoked", "revoked_at": _now()}},
            )
            count += 1
    return count


async def revoke_all_refresh_tokens(db, user_id) -> int:
    """Revoke every usable refresh token for a user (logout / reuse)."""
    oid = user_id if isinstance(user_id, ObjectId) else ObjectId(str(user_id))
    return await _revoke_matching(db, {"user_id": oid})


async def create_refresh_token(
    db, user_id, family_id: Optional[str] = None
) -> Tuple[str, Dict[str, Any]]:
    """Create + persist a refresh token; returns (plaintext, stored doc)."""
    token = generate_refresh_token()
    now = _now()
    doc: Dict[str, Any] = {
        "token_hash": hash_refresh_token(token),
        "user_id": user_id if isinstance(user_id, ObjectId) else ObjectId(str(user_id)),
        "family_id": family_id or uuid4().hex,
        "status": "active",
        "expires_at": now + timedelta(days=max(settings.REFRESH_TOKEN_EXPIRE_DAYS, 1)),
        "rotated_to_hash": None,
        "created_at": now,
        "revoked_at": None,
    }
    await db.refresh_tokens.insert_one(doc)
    return token, doc


async def rotate_refresh_token(
    db, token: str
) -> Tuple[str, Optional[str], Optional[Any]]:
    """Rotate a presented refresh token.

    Returns (status, new_plaintext_or_None, user_id_or_None) where status is
    one of: ``ok``, ``invalid``, ``expired``, ``reuse``.
    """
    if not token or not isinstance(token, str):
        return "invalid", None, None
    token_hash = hash_refresh_token(token)
    doc = await db.refresh_tokens.find_one({"token_hash": token_hash})
    if doc is None:
        return "invalid", None, None

    user_id = doc["user_id"]
    if doc.get("status") in ("rotated", "revoked"):
        # Reuse of a spent token: treat as compromise, kill all sessions.
        logger.warning("Refresh token reuse detected user_id=%s", str(user_id))
        await revoke_all_refresh_tokens(db, user_id)
        return "reuse", None, user_id

    expires_at = doc.get("expires_at")
    # Normalize naive datetimes (older docs) to UTC-aware for comparison.
    if isinstance(expires_at, datetime) and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if isinstance(expires_at, datetime) and expires_at <= _now():
        await db.refresh_tokens.update_one(
            {"_id": doc["_id"]}, {"$set": {"status": "revoked", "revoked_at": _now()}}
        )
        return "expired", None, user_id

    new_token, new_doc = await create_refresh_token(db, user_id, family_id=doc.get("family_id"))
    await db.refresh_tokens.update_one(
        {"_id": doc["_id"]},
        {
            "$set": {
                "status": "rotated",
                "rotated_at": _now(),
                "rotated_to_hash": new_doc["token_hash"],
            }
        },
    )
    return "ok", new_token, user_id
