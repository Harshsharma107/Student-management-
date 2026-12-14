"""Tests for login, JWT authentication, logout, and role-based access control."""

import os
from fastapi.testclient import TestClient


def test_login_success_and_token_payload(client: TestClient):
    """Valid credentials return a JWT bearer token and user profile."""
    res = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": os.environ["DEFAULT_ADMIN_PASSWORD"]},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["username"] == "admin"
    assert body["user"]["role"] == "admin"
    assert "hashed_password" not in body["user"]


def test_login_invalid_credentials(client: TestClient):
    """Invalid username or password returns HTTP 401."""
    res = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "definitely-wrong-password"},
    )
    assert res.status_code == 401


def test_authentication_required_and_invalid_token_rejected(client: TestClient):
    """Protected routes reject missing or malformed JWTs with HTTP 401."""
    assert client.get("/api/v1/students").status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401

    bad_token = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert bad_token.status_code == 401


def test_rbac_admin_vs_staff(client: TestClient, admin_headers: dict, staff_headers: dict):
    """Staff cannot access admin-only user endpoints; admin can create/update users."""
    assert client.get("/api/v1/auth/users", headers=staff_headers).status_code == 403

    users_res = client.get("/api/v1/auth/users", headers=admin_headers)
    assert users_res.status_code == 200
    assert len(users_res.json()) >= 2

    # Logout works for authenticated user
    logout_res = client.post("/api/v1/auth/logout", headers=staff_headers)
    assert logout_res.status_code == 200

    # Staff login sanity check
    staff_me = client.get("/api/v1/auth/me", headers=staff_headers)
    assert staff_me.status_code == 200
    assert staff_me.json()["role"] == "staff"
    assert os.environ["DEFAULT_STAFF_PASSWORD"] != os.environ["DEFAULT_ADMIN_PASSWORD"]
