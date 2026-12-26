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
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Return the active, authenticated MongoDB user document.

    Checks:
      - Bearer token is present and decodable.
      - Signature and expiry are valid (PyJWT).
      - ``sub`` is a valid ObjectId and the user exists.
      - Account is active.
      - Token version matches ``users.jwt_token_version`` (revocation).
    """
    if credentials is None or not credentials.credentials:
        raise _unauthorized("Not authenticated")
    if credentials.scheme is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Invalid authentication scheme")

    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise _unauthorized("Invalid or expired token")

    subject = payload.get("sub")
    try:
        user_object_id = ObjectId(subject)
    except (InvalidId, TypeError):
        raise _unauthorized("Invalid or expired token")

    user = await db.users.find_one({"_id": user_object_id})
    if user is None:
        raise _unauthorized("Invalid or expired token")

    if not user.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_version = payload.get("ver", 0)
    user_token_version = user.get("jwt_token_version", 0)
    if int(token_version) != int(user_token_version):
        raise _unauthorized("Token has been revoked")

    return user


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
