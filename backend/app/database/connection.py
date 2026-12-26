"""CareerPilot AI - Database Connection Module.

Provides a single shared Motor (async) client for FastAPI request handling,
a PyMongo (sync) client for scripts/seed, and health/initialization helpers.
"""

import logging
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import MongoClient

from app.core.config import settings

logger = logging.getLogger(__name__)


# MongoDB async client for FastAPI endpoints
mongodb_client: Optional[AsyncIOMotorClient] = None

# MongoDB sync client for initialization/seed scripts
mongodb_sync_client: Optional[MongoClient] = None

# Cached database references (one per client kind)
db: Optional[AsyncIOMotorDatabase] = None
sync_db = None


def _client_timeout_ms() -> int:
    return max(500, int(settings.MONGODB_SERVER_SELECTION_TIMEOUT_MS))


def get_mongodb_client() -> AsyncIOMotorClient:
    """Get or create the shared async MongoDB client.

    Creating the client does not contact the server. Call
    :func:`ping_database` (or execute a command) to verify connectivity.
    """
    global mongodb_client
    if mongodb_client is None:
        timeout_ms = _client_timeout_ms()
        mongodb_client = AsyncIOMotorClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=timeout_ms,
            connectTimeoutMS=timeout_ms,
        )
        logger.info(
            "Created MongoDB async client for database '%s'",
            settings.DATABASE_NAME,
        )
    return mongodb_client


def get_mongodb_sync_client() -> MongoClient:
    """Get or create the shared sync MongoDB client (for scripts/seed)."""
    global mongodb_sync_client
    if mongodb_sync_client is None:
        timeout_ms = _client_timeout_ms()
        mongodb_sync_client = MongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=timeout_ms,
            connectTimeoutMS=timeout_ms,
        )
        logger.info("Created MongoDB sync client")
    return mongodb_sync_client


def get_db() -> AsyncIOMotorDatabase:
    """Return the shared async database used by FastAPI dependencies.

    The returned database is bound to the configured ``DATABASE_NAME`` on the
    shared Motor client. Operations are executed lazily against MongoDB.
    """
    global db
    if db is None:
        client = get_mongodb_client()
        db = client[settings.DATABASE_NAME]
        logger.info("Selected database: %s", settings.DATABASE_NAME)
    return db


def get_sync_db():
    """Return the shared sync database (for scripts/seed)."""
    global sync_db
    if sync_db is None:
        sync_db = get_mongodb_sync_client()[settings.DATABASE_NAME]
    return sync_db


async def ping_database() -> bool:
    """Actually ping MongoDB and return True only if the server answered."""
    try:
        client = get_mongodb_client()
        await client.admin.command("ping")
        return True
    except Exception as exc:  # PyMongoError, timeouts, DNS, etc.
        logger.debug("MongoDB ping failed: %s", type(exc).__name__)
        return False


def ping_database_sync() -> bool:
    """Synchronous ping used by scripts and seed commands."""
    try:
        client = get_mongodb_sync_client()
        client.admin.command("ping")
        return True
    except Exception as exc:
        logger.error("MongoDB ping failed: %s", type(exc).__name__)
        return False


async def init_db() -> bool:
    """Initialize the database for the FastAPI lifespan.

    Pings MongoDB, then ensures indexes on all collections using the async
    client. If MongoDB is unavailable the application starts in degraded mode
    (returns False) rather than crashing. Callers must not treat an
    unverified client object as a working connection.
    """
    try:
        client = get_mongodb_client()
        await client.admin.command("ping")
        from app.database.schemas import create_indexes_async

        await create_indexes_async(get_db())
        logger.info("Database initialized and indexes ensured")
        return True
    except Exception as exc:
        logger.warning(
            "MongoDB unavailable during startup (%s); running in degraded mode",
            type(exc).__name__,
        )
        return False


def init_db_sync() -> bool:
    """Synchronous database initialization (ping + index creation)."""
    try:
        db_ref = get_sync_db()
        get_mongodb_sync_client().admin.command("ping")
        from app.database.schemas import create_indexes

        create_indexes(db_ref)
        return True
    except Exception as exc:
        logger.error("Database initialization failed: %s", type(exc).__name__)
        return False


def close_mongodb_client() -> None:
    """Close both MongoDB clients and reset cached state.

    Safe to call multiple times, including when no client was created.
    """
    global mongodb_client, mongodb_sync_client, db, sync_db
    if mongodb_client is not None:
        try:
            mongodb_client.close()
        except Exception:
            logger.debug("Error while closing async MongoDB client", exc_info=True)
        mongodb_client = None
    if mongodb_sync_client is not None:
        try:
            mongodb_sync_client.close()
        except Exception:
            logger.debug("Error while closing sync MongoDB client", exc_info=True)
        mongodb_sync_client = None
    db = None
    sync_db = None
    logger.info("MongoDB clients closed")
