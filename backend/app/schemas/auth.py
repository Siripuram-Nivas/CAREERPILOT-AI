"""Authentication request/response schemas and validation."""

import re
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.security import BCRYPT_MAX_PASSWORD_BYTES, normalize_email

# Practical email validation without adding the optional email-validator
# dependency. Rejects obviously malformed addresses and normalizes to lowercase.
EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")


def validate_email(value: str) -> str:
    email = normalize_email(value)
    if not email:
        raise ValueError("Email is required")
    if len(email) > 254:
        raise ValueError("Email address is too long")
    if ".." in email or not EMAIL_REGEX.match(email):
        raise ValueError("Invalid email address")
    return email


def validate_password_strength(password: str) -> str:
    """Require >= 8 chars, at least one letter and one digit, <= 72 bytes."""
    if not isinstance(password, str):
        raise ValueError("Password must be a string")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    if len(password.encode("utf-8")) > BCRYPT_MAX_PASSWORD_BYTES:
        raise ValueError(
            f"Password must be at most {BCRYPT_MAX_PASSWORD_BYTES} bytes long"
        )
    if not any(ch.isalpha() for ch in password) or not any(
        ch.isdigit() for ch in password
    ):
        raise ValueError(
            "Password must contain at least one letter and at least one digit"
        )
    return password


class RegisterRequest(BaseModel):
    """POST /api/v1/auth/register payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    full_name: str = Field(min_length=1, max_length=100)
    email: str
    password: str = Field(min_length=8, max_length=BCRYPT_MAX_PASSWORD_BYTES)
    confirm_password: Optional[str] = Field(
        default=None, max_length=BCRYPT_MAX_PASSWORD_BYTES
    )

    # Optional initial profile information (from the API specification).
    education_level: Optional[str] = Field(default=None, max_length=100)
    college: Optional[str] = Field(default=None, max_length=150)
    academic_branch: Optional[str] = Field(default=None, max_length=100)

    @field_validator("full_name")
    @classmethod
    def _clean_full_name(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Full name is required")
        return cleaned

    @field_validator("email")
    @classmethod
    def _clean_email(cls, value: str) -> str:
        return validate_email(value)

    @field_validator("password")
    @classmethod
    def _strong_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("education_level", "college", "academic_branch")
    @classmethod
    def _clean_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        return cleaned or None

    @model_validator(mode="after")
    def _passwords_match(self):
        if self.confirm_password is not None and self.confirm_password != self.password:
            raise ValueError("Passwords do not match")
        return self


class LoginRequest(BaseModel):
    """POST /api/v1/auth/login payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    email: str
    password: str = Field(min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def _clean_email(cls, value: str) -> str:
        return validate_email(value)


class UserOut(BaseModel):
    """Safe public user representation (never includes password hash)."""

    id: str
    email: str
    full_name: str = ""
    is_active: bool
    created_at: Optional[datetime] = None


class RefreshRequest(BaseModel):
    """POST /api/v1/auth/refresh payload."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    refresh_token: str = Field(min_length=1, max_length=512)


class AuthTokenData(BaseModel):
    access_token: str
    token_type: str = "bearer"
    # Access-token lifetime in minutes.
    expires_in: int
    # Phase 6: the refresh token is delivered ONLY as an HttpOnly cookie
    # and is never present in JSON responses.
    user: UserOut


class RegisterData(AuthTokenData):
    profile_created: bool = True


class MeData(BaseModel):
    user: UserOut
    profile: Optional[Dict[str, Any]] = None
