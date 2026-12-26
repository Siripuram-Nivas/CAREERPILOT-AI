"""CareerPilot AI - Security primitives: password hashing and JWTs.

- Passwords are hashed with bcrypt (never stored or logged in plaintext).
- Access tokens are signed JWTs containing ``sub`` (user id), ``email``,
  ``ver`` (token version for revocation), ``iat``, ``exp``, ``jti`` and
  ``type="access"``.
- JWT_SECRET must be provided via environment. If it is not configured an
  ephemeral per-process secret is generated and a warning is logged (tokens
  then become invalid on restart).
"""

import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

import bcrypt
import jwt
from jwt import ExpiredSignatureError, InvalidTokenError

from app.core.config import settings

logger = logging.getLogger(__name__)

# Bcrypt only uses the first 72 bytes of a password. Reject longer inputs
# explicitly instead of silently truncating them.
BCRYPT_MAX_PASSWORD_BYTES = 72
BCRYPT_ROUNDS = 12

_ephemeral_jwt_secret: Optional[str] = None
_dummy_password_hash: Optional[str] = None
_warned_about_secret = False


def normalize_email(email: str) -> str:
    """Normalize an email address for storage and lookups."""
    return (email or "").strip().lower()


def get_jwt_secret() -> str:
    """Return the configured JWT secret, or an ephemeral one if unset."""
    global _ephemeral_jwt_secret, _warned_about_secret
    configured = (settings.JWT_SECRET or "").strip()
    if configured:
        return configured
    if _ephemeral_jwt_secret is None:
        _ephemeral_jwt_secret = secrets.token_urlsafe(48)
    if not _warned_about_secret:
        logger.warning(
            "JWT_SECRET is not configured; using an ephemeral secret. "
            "Set JWT_SECRET in the environment for persistent sessions."
        )
        _warned_about_secret = True
    return _ephemeral_jwt_secret


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------

def _validate_password_for_hashing(password: str) -> bytes:
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string")
    encoded = password.encode("utf-8")
    if len(encoded) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError("Password is too long")
    return encoded


def get_password_hash(password: str) -> str:
    """Hash a plaintext password with bcrypt and return the hash string."""
    encoded = _validate_password_for_hashing(password)
    return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=BCRYPT_ROUNDS)).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash.

    Returns False for malformed hashes instead of raising.
    """
    try:
        if not isinstance(plain_password, str) or not isinstance(hashed_password, str):
            return False
        encoded = plain_password.encode("utf-8")
        if len(encoded) > BCRYPT_MAX_PASSWORD_BYTES:
            return False
        return bcrypt.checkpw(encoded, hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _get_dummy_password_hash() -> str:
    """Hash used to equalize timing when an account does not exist."""
    global _dummy_password_hash
    if _dummy_password_hash is None:
        _dummy_password_hash = get_password_hash(
            secrets.token_urlsafe(16)
        )
    return _dummy_password_hash


async def authenticate_user(db, email: str, password: str) -> Optional[Dict[str, Any]]:
    """Look up a user by email and verify their password against MongoDB.

    Returns the raw user document (including ``_id`` and ``password_hash``)
    on success, or ``None`` for unknown accounts / wrong passwords. The
    caller must never return the raw document to clients.
    """
    normalized_email = normalize_email(email)
    if not normalized_email or not password:
        return None

    user = await db.users.find_one({"email": normalized_email})
    if not user:
        # Perform a bcrypt verification anyway so unknown-account responses
        # take similar time to wrong-password responses.
        verify_password(password, _get_dummy_password_hash())
        return None

    stored_hash = user.get("password_hash")
    if not stored_hash or not verify_password(password, stored_hash):
        return None
    return user


# ---------------------------------------------------------------------------
# JWT access tokens
# ---------------------------------------------------------------------------

def create_access_token(
    subject: str,
    email: str,
    token_version: int = 0,
    expires_minutes: Optional[int] = None,
) -> str:
    """Create a signed JWT access token.

    Args:
        subject: The user's string identifier (MongoDB ``_id`` hex string).
        email: User email included as a convenience claim.
        token_version: Current ``jwt_token_version`` for revocation checks.
        expires_minutes: Lifetime in minutes (defaults to settings).
    """
    now = datetime.now(timezone.utc)
    lifetime = settings.ACCESS_TOKEN_EXPIRE_MINUTES if expires_minutes is None else expires_minutes
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "email": normalize_email(email),
        "ver": int(token_version or 0),
        "type": "access",
        "jti": uuid4().hex,
        "iat": now,
        "exp": now + timedelta(minutes=int(lifetime)),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Validate and decode a JWT access token.

    Returns the payload dict if the signature and expiry are valid, otherwise
    ``None``. Revocation (token version) is checked by the current-user
    dependency against the user document.
    """
    if not token or not isinstance(token, str):
        return None
    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except ExpiredSignatureError:
        logger.info("Rejected expired access token")
        return None
    except InvalidTokenError:
        logger.info("Rejected invalid access token")
        return None
    except Exception:
        logger.warning("Unexpected error decoding access token", exc_info=True)
        return None

    if payload.get("type") != "access":
        return None
    return payload
