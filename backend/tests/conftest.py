"""Shared pytest fixtures: an isolated database and a fresh HTTP client."""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

# The database URL must be configured before the application modules are imported,
# because the SQLAlchemy engine is created at import time.
_TEMP_DIRECTORY = Path(tempfile.mkdtemp(prefix="prooflab-tests-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEMP_DIRECTORY / 'test.db').as_posix()}"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Return a client whose lifespan creates the schema and the seed data."""

    with TestClient(app) as test_client:
        yield test_client


def unique_email() -> str:
    """Build an e-mail address that cannot collide with another test."""

    return f"user-{uuid4().hex[:10]}@example.com"


@pytest.fixture
def registered(client: TestClient) -> tuple[TestClient, dict[str, str]]:
    """Register a fresh user and return the client with the authenticated profile."""

    email = unique_email()
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": "Тестовый студент", "password": "prooflab123"},
    )
    assert response.status_code == 201, response.text
    return client, response.json()


@pytest.fixture
def admin_client(client: TestClient) -> TestClient:
    """Authenticate as the seeded administrator."""

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@prooflab.ru", "password": "prooflab-admin"},
    )
    assert response.status_code == 200, response.text
    return client
