"""Pytest fixtures: isolated fake database and FastAPI TestClient.

The TestClient is intentionally created WITHOUT entering its context manager
so the application's MongoDB lifespan (real connection attempt) is not run.
Database access is injected via FastAPI dependency_overrides with FakeDatabase.
"""

import asyncio

import pytest
from fastapi.testclient import TestClient

from app.database.connection import get_db
from app.database.schemas import create_indexes_async
from app.main import app
from tests.fake_mongo import FakeDatabase


@pytest.fixture
def fake_db():
    db = FakeDatabase()
    # Apply the real index specs (unique constraints) to the fake collections.
    asyncio.run(create_indexes_async(db))
    return db


@pytest.fixture
def client(fake_db):
    from app.core.rate_limit import reset_rate_limits

    reset_rate_limits()
    app.dependency_overrides[get_db] = lambda: fake_db
    test_client = TestClient(app, raise_server_exceptions=False)
    try:
        yield test_client
    finally:
        test_client.close()
        app.dependency_overrides.pop(get_db, None)
