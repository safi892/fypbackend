"""Pytest fixtures for the code-review backend.

Problem solved: authenticated API tests need a Bearer session token. This
fixture registers a fresh user (unique email) and returns ready-to-use auth
headers.

Why a unique email each session: the SQLite DB persists between runs, so a
fixed email would collide with a previous run's registration (409).
"""

from __future__ import annotations

import os
import tempfile
import uuid
from collections.abc import Iterator

import pytest

# Point the app at a throwaway database *before* it is imported. Without this
# every test run registers its users in app.db, and the real share picker fills
# up with hundreds of "Tester" accounts that a real user then has to scroll.
_TEST_DB = os.path.join(tempfile.mkdtemp(prefix="review-tests-"), "test.db")
os.environ["DB_PATH"] = _TEST_DB

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide a FastAPI test client backed by an in-process app.

    :return: a ``TestClient`` instance for the app under test.
    """
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    """Register a fresh user and return ``Authorization`` headers for requests.

    :param client: the test client fixture.
    :return: a dict with the ``Authorization: Bearer <token>`` header.
    """
    email = f"test_{uuid.uuid4().hex[:10]}@example.com"
    password = "password123"
    response = client.post(
        "/auth/register",
        json={
            "name": "Tester",
            "email": email,
            # "phone": f"03{uuid.uuid4().hex[:10]}",
            "password": password,
            "confirm_password": password,
        },
    )
    assert response.status_code == 200, response.text
    token = response.json()["token"]
    return {"Authorization": f"Bearer {token}"}
