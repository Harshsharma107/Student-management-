"""Shared Pytest fixtures for isolated local API & database integration testing."""

import os
import secrets
import pytest
from fastapi.testclient import TestClient

# Generate ephemeral test-only credentials once per test process
TEST_ADMIN_PASS = os.environ.setdefault("DEFAULT_ADMIN_PASSWORD", secrets.token_urlsafe(12))
TEST_STAFF_PASS = os.environ.setdefault("DEFAULT_STAFF_PASSWORD", secrets.token_urlsafe(12))

os.environ["DATABASE_URL"] = "sqlite:///./test_sms.db"
os.environ["SEED_DEMO_DATA"] = "true"
os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(32))
os.environ["LOG_FORMAT"] = "text"

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    """Provide a TestClient backed by a fresh SQLite test database."""
    if os.path.exists("test_sms.db"):
        os.remove("test_sms.db")
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    if os.path.exists("test_sms.db"):
        os.remove("test_sms.db")


def get_auth_headers(client: TestClient, username: str, password: str) -> dict:
    """Authenticate and return Bearer Authorization headers."""
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture(scope="module")
def admin_headers(client: TestClient) -> dict:
    """Authorization headers for the seeded admin account."""
    return get_auth_headers(client, "admin", TEST_ADMIN_PASS)


@pytest.fixture(scope="module")
def staff_headers(client: TestClient) -> dict:
    """Authorization headers for the seeded staff account."""
    return get_auth_headers(client, "registrar", TEST_STAFF_PASS)
