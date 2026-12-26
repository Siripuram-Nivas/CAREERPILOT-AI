"""CareerPilot AI - Authentication API Endpoints.

Implements:
  POST /api/v1/auth/register  - create user + 1:1 student profile
  POST /api/v1/auth/login     - verify credentials, issue signed JWT
  POST /api/v1/auth/refresh   - rotate refresh token, issue new access token
  POST /api/v1/auth/logout    - revoke all JWTs for the user (token version)
  GET  /api/v1/auth/me        - current user + profile
"""

import logging
from typing import Any, Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pymongo.errors import DuplicateKeyError

from app.core.config import settings
from app.core.dependencies import get_current_user, public_user
from app.core.security import (
    authenticate_user,
    create_access_token,
    get_password_hash,
)
from app.database.connection import get_db
from app.core.rate_limit import client_ip, enforce_rate_limit
from app.schemas.auth import (
    AuthTokenData,
    LoginRequest,
    MeData,
    RefreshRequest,
    RegisterData,
    RegisterRequest,
)
from app.services.refresh_token_service import (
    create_refresh_token,
    hash_refresh_token,
    revoke_all_refresh_tokens,
    rotate_refresh_token,
)
from app.schemas.common import ApiResponse, utcnow
from app.services.profile_service import create_profile_for_user, get_profile_document, profile_to_public

logger = logging.getLogger(__name__)

router = APIRouter(tags=["auth"])


CSRF_HEADER = "x-careerpilot-request"


def _check_cookie_request(request, *, allow_bearer: bool = False) -> None:
    """CSRF guard for cookie-authenticated endpoints (refresh/logout).

    Requires a custom header (cross-origin simple requests cannot set it
    without a CORS preflight) and, when an Origin is present, that it is in
    the configured CORS allowlist. Bearer-authenticated calls (logout) are
    exempt from the header requirement because cross-site requests cannot
    attach an Authorization header without a preflight either.
    """
    if request is None:
        return
    if allow_bearer and request.headers.get("authorization"):
        pass
    elif request.headers.get(CSRF_HEADER) != "1":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing CSRF protection header",
        )
    origin = request.headers.get("origin")
    if origin and origin not in settings.CORS_ORIGINS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin not allowed",
        )


def _set_refresh_cookie(response, refresh_token: str) -> None:
    if response is None:
        return
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max(settings.REFRESH_TOKEN_EXPIRE_DAYS, 1) * 86400,
        path=settings.REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


def _clear_refresh_cookie(response) -> None:
    if response is None:
        return
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=settings.REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


def _access_payload(user: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "access_token": create_access_token(
            subject=str(user["_id"]),
            email=user["email"],
            token_version=int(user.get("jwt_token_version", 0)),
        ),
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        "user": public_user(user),
    }


async def _issue_tokens(db, user: Dict[str, Any], response=None) -> Dict[str, Any]:
    """Issue an access JWT; the refresh token goes ONLY into the cookie."""
    refresh_token, _doc = await create_refresh_token(db, user["_id"])
    _set_refresh_cookie(response, refresh_token)
    return _access_payload(user)


@router.post(
    "/register",
    response_model=ApiResponse[RegisterData],
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response = None,
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Register a new student account and create its student profile.

    - Email is validated and normalized to lowercase.
    - Duplicate emails are rejected (pre-check + unique index enforcement).
    - Passwords are hashed with bcrypt; plaintext is never stored.
    - A 1:1 `student_profiles` document is created; the user is rolled back
      if profile creation fails.
    """
    logger.info("Registration attempt")
    email = payload.email  # already normalized by RegisterRequest
    enforce_rate_limit(
        f"register:{client_ip(request)}:{email}", settings.RATE_LIMIT_AUTH_PER_MINUTE
    )

    existing = await db.users.find_one({"email": email})
    if existing is not None:
        logger.info("Registration rejected: email already registered")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    now = utcnow()
    user_oid = ObjectId()
    user_doc: Dict[str, Any] = {
        "_id": user_oid,
        "email": email,
        "full_name": payload.full_name,
        "password_hash": get_password_hash(payload.password),
        "is_active": True,
        "jwt_token_version": 0,
        "created_at": now,
        "updated_at": now,
    }

    try:
        await db.users.insert_one(user_doc)
    except DuplicateKeyError:
        # Race between the pre-check and insert; the unique email index wins.
        logger.info("Registration rejected: duplicate email on insert")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    overrides = {
        field: value
        for field in ("education_level", "college", "academic_branch")
        if (value := getattr(payload, field))
    }

    try:
        await create_profile_for_user(db, user_doc, overrides=overrides, now=now)
    except Exception:
        # Compensating rollback so a failed profile insert cannot leave an
        # account without its required profile.
        logger.exception("Profile creation failed; rolling back user")
        try:
            await db.users.delete_one({"_id": user_oid})
        except Exception:
            logger.exception("Failed to roll back user after profile failure")
        raise

    logger.info("Registration succeeded user_id=%s", str(user_oid))
    token_data = await _issue_tokens(db, user_doc, response)
    token_data["profile_created"] = True
    return {
        "success": True,
        "data": token_data,
        "message": "User registered successfully",
    }


@router.post(
    "/login",
    response_model=ApiResponse[AuthTokenData],
    status_code=status.HTTP_200_OK,
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response = None,
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Authenticate with email + password and receive a signed JWT.

    Unknown accounts, wrong passwords and inactive accounts all receive the
    same generic 401 response so account existence is not disclosed.
    """
    enforce_rate_limit(
        f"login:{client_ip(request)}:{payload.email}",
        settings.RATE_LIMIT_AUTH_PER_MINUTE,
    )
    user = await authenticate_user(db, payload.email, payload.password)
    if user is None or not bool(user.get("is_active", False)):
        logger.info("Login failed")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    logger.info("Login succeeded user_id=%s", str(user["_id"]))
    return {
        "success": True,
        "data": await _issue_tokens(db, user, response),
        "message": "Login successful",
    }


@router.post(
    "/logout",
    response_model=ApiResponse[Dict[str, Any]],
    status_code=status.HTTP_200_OK,
)
async def logout(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
    request: Request = None,
    response: Response = None,
) -> Dict[str, Any]:
    """Logout the current user by revoking all issued tokens.

    Access tokens are stateless JWTs, but every token carries a ``ver`` claim
    that is checked against ``users.jwt_token_version``. Incrementing that
    version invalidates the presented token and every other outstanding token
    for this user (i.e. logout ends all sessions for the account).
    """
    _check_cookie_request(request, allow_bearer=True)
    result = await db.users.update_one(
        {"_id": current_user["_id"]},
        {
            "$inc": {"jwt_token_version": 1},
            "$set": {"updated_at": utcnow()},
        },
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    await revoke_all_refresh_tokens(db, current_user["_id"])
    _clear_refresh_cookie(response)

    logger.info("Logout succeeded user_id=%s", str(current_user["_id"]))
    return {
        "success": True,
        "data": {
            "message": "Logged out successfully",
            "tokens_revoked": True,
        },
        "message": "Logged out successfully",
    }


@router.post(
    "/refresh",
    response_model=ApiResponse[AuthTokenData],
    status_code=status.HTTP_200_OK,
)
async def refresh(
    request: Request,
    response: Response = None,
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Exchange the HttpOnly refresh cookie for a new access token.

    The cookie is single-use: rotation marks it rotated and sets a fresh
    cookie. Reuse of a rotated/revoked token revokes all of the user's
    refresh tokens (reuse detection). The raw token never appears in JSON.
    """
    _check_cookie_request(request)
    token = request.cookies.get(settings.REFRESH_COOKIE_NAME) if request else None
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
    enforce_rate_limit(
        f"refresh:{client_ip(request)}:{hash_refresh_token(token)[:12]}",
        settings.RATE_LIMIT_REFRESH_PER_MINUTE,
    )
    status_value, new_token, user_id = await rotate_refresh_token(db, token)
    if status_value == "reuse":
        _clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected; all sessions revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if status_value == "expired":
        _clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if status_value != "ok" or new_token is None or user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await db.users.find_one({"_id": user_id})
    if user is None or not bool(user.get("is_active", False)):
        await revoke_all_refresh_tokens(db, user_id)
        _clear_refresh_cookie(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    _set_refresh_cookie(response, new_token)
    logger.info("Token refreshed user_id=%s", str(user["_id"]))
    return {
        "success": True,
        "data": _access_payload(user),
        "message": "Token refreshed successfully",
    }


@router.get(
    "/me",
    response_model=ApiResponse[MeData],
    status_code=status.HTTP_200_OK,
)
async def get_me(
    current_user: Dict[str, Any] = Depends(get_current_user),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Return the authenticated user and their student profile."""
    profile = await get_profile_document(db, current_user)
    profile_out = profile_to_public(profile, current_user)
    return {
        "success": True,
        "data": {
            "user": public_user(current_user),
            "profile": profile_out.model_dump() if profile_out else None,
        },
    }
