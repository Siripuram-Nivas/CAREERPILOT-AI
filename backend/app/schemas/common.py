"""Shared schema helpers: response envelope and UTC timestamp helper."""

from datetime import datetime, timezone
from typing import Generic, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


def utcnow() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


class ApiResponse(BaseModel, Generic[T]):
    """Consistent success envelope used by Phase 2 endpoints."""

    success: bool = True
    data: T
    message: Optional[str] = None
