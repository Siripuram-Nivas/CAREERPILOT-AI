"""CareerPilot AI - Backward-compatible database accessors.

The canonical connection manager lives in ``app.database.connection``.
This module is kept so legacy imports keep working, but every helper now
delegates to the shared connection manager instead of returning ``None``.
"""

import logging

from app.database.connection import (
    get_db as _get_db,
    get_mongodb_client,
    get_mongodb_sync_client,
    get_sync_db,
)

logger = logging.getLogger(__name__)


def get_database():
    """Return the shared async database (compatibility alias)."""
    return _get_db()


__all__ = [
    "get_database",
    "get_db",
    "get_mongodb_client",
    "get_mongodb_sync_client",
    "get_sync_db",
]

get_db = _get_db
