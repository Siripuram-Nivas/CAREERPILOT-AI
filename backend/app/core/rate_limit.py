"""In-memory fixed-window rate limiting (Phase 4).

Single-instance design for this college-scale deployment: counters live in
process memory, so limits are per-process (a multi-instance deployment would
need a shared store such as Redis — deliberately not introduced here).
Returns the consistent 429 ERR_RATE_LIMITED envelope via the global handler.
"""

import logging
import time
from typing import Dict, List

from fastapi import HTTPException, Request, status

logger = logging.getLogger(__name__)

_WINDOW_SECONDS = 60
_hits: Dict[str, List[float]] = {}


def client_ip(request: Request = None) -> str:
    if request is not None and request.client is not None:
        return request.client.host or "unknown"
    return "unknown"


def enforce_rate_limit(key: str, limit: int, window_seconds: int = _WINDOW_SECONDS) -> None:
    if limit <= 0:
        return
    now = time.monotonic()
    bucket = [t for t in _hits.get(key, []) if now - t < window_seconds]
    if len(bucket) >= limit:
        logger.info("Rate limit exceeded for key category=%s", key.split(":", 1)[0])
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again shortly.",
            headers={"Retry-After": str(window_seconds)},
        )
    bucket.append(now)
    _hits[key] = bucket


def reset_rate_limits() -> None:
    _hits.clear()
