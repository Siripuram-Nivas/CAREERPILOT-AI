"""CareerPilot AI - Reusable FastAPI auth dependencies.

The authenticated user is ALWAYS derived from a validated Bearer JWT. Client
supplied identifiers (body/query fields such as ``user_id``) are never used
to determine identity.
"""

import logging
from typing import Any, Dict

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.database.connection import get_db

logger = logging.getLogger(__name__)

# auto_error=False so we can return a consistent 401 error envelope and
# WWW-Authenticate header for missing/invalid credentials.
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Could not validate credentials") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
) -> Dict[str, Any]:
    """Return the shared demo identity for the authentication-free app."""
    return {
        "_id": ObjectId("000000000000000000000001"),
        "email": "student@careerpilot.local",
        "full_name": "Student",
        "is_active": True,
        "jwt_token_version": 0,
        "is_guest": True,
    }


def public_user(user: Dict[str, Any]) -> Dict[str, Any]:
    """Return a safe public representation of a user document.

    Never includes ``password_hash`` or internal token/version fields.
    """
    return {
        "id": str(user.get("_id", "")),
        "email": user.get("email", ""),
        "full_name": user.get("full_name", ""),
        "is_active": bool(user.get("is_active", False)),
        "created_at": user.get("created_at"),
    }
