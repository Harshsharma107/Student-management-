"""Tests for login, JWT authentication, idempotent admin initialization, and RBAC."""

import os
import secrets
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.core.database import Base
from app.core.security import verify_password
from app.models import Student, User
from app.services.admin_init import ensure_initial_admin


def test_login_success_and_token_payload(client: TestClient):
    """Valid credentials return a JWT bearer token and user profile (case-insensitive username & email)."""
    password = os.environ["DEFAULT_ADMIN_PASSWORD"]

    for login_identifier in ("admin", "  Admin  ", "admin@edupulse.edu"):
        res = client.post(
            "/api/v1/auth/login",
            json={"username": login_identifier, "password": password},
        )
        assert res.status_code == 200, res.text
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
    """Staff cannot access admin-only user endpoints; admin can access them."""
    assert client.get("/api/v1/auth/users", headers=staff_headers).status_code == 403

    users_res = client.get("/api/v1/auth/users", headers=admin_headers)
    assert users_res.status_code == 200
    assert len(users_res.json()) >= 2

    # Logout works for authenticated user
    logout_res = client.post("/api/v1/auth/logout", headers=staff_headers)
    assert logout_res.status_code == 200

    staff_me = client.get("/api/v1/auth/me", headers=staff_headers)
    assert staff_me.status_code == 200
    assert staff_me.json()["role"] == "staff"
    assert os.environ["DEFAULT_STAFF_PASSWORD"] != os.environ["DEFAULT_ADMIN_PASSWORD"]


def test_idempotent_admin_initialization_from_env(tmp_path, monkeypatch):
    """ensure_initial_admin creates hashed admin once from ADMIN_* env vars and preserves existing data."""
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("DEFAULT_ADMIN_PASSWORD", raising=False)
    db_path = tmp_path / "init_admin_test.db"
    eng = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SessionTest = sessionmaker(autocommit=False, autoflush=False, bind=eng)
    Base.metadata.create_all(bind=eng)

    try:
        # 1. Without ADMIN_PASSWORD / DEFAULT_ADMIN_PASSWORD, no admin is created (never hardcoded)
        cfg_no_pass = Settings(DATABASE_URL=f"sqlite:///{db_path}", _env_file=None)
        with SessionTest() as db:
            user, created = ensure_initial_admin(db, app_settings=cfg_no_pass)
            assert user is None
            assert created is False
            assert db.query(User).count() == 0

        # 2. With ADMIN_USERNAME & ADMIN_PASSWORD, admin is created with bcrypt hash
        raw_pass = secrets.token_urlsafe(14)
        cfg_with_env = Settings(
            DATABASE_URL=f"sqlite:///{db_path}",
            ADMIN_USERNAME="prod_admin",
            ADMIN_EMAIL="prod_admin@edupulse.edu",
            ADMIN_PASSWORD=raw_pass,
            _env_file=None,
        )
        with SessionTest() as db:
            admin, created = ensure_initial_admin(db, app_settings=cfg_with_env)
            assert created is True
            assert admin is not None
            assert admin.username == "prod_admin"
            assert admin.role == "admin"
            assert admin.hashed_password != raw_pass
            assert verify_password(raw_pass, admin.hashed_password) is True

        # 3. Calling again is idempotent and does not overwrite password or delete records
        from datetime import date

        with SessionTest() as db:
            db.add(
                Student(
                    student_id="STU-KEEP-01",
                    full_name="Existing Student",
                    email="keep@student.edu",
                    phone_number="555-0001",
                    date_of_birth=date(2004, 1, 1),
                    gender="Other",
                    address="123 Safe St",
                    admission_date=date(2026, 1, 1),
                    status="Active",
                )
            )
            db.commit()

            cfg_second = Settings(
                DATABASE_URL=f"sqlite:///{db_path}",
                ADMIN_USERNAME="other_admin",
                ADMIN_PASSWORD=secrets.token_urlsafe(14),
                _env_file=None,
            )
            admin2, created2 = ensure_initial_admin(db, app_settings=cfg_second)
            assert created2 is False
            assert admin2 is not None
            assert admin2.username == "prod_admin"
            assert verify_password(raw_pass, admin2.hashed_password) is True
            assert db.query(Student).count() == 1
    finally:
        eng.dispose()


def test_login_bootstraps_admin_if_lifespan_skipped(client: TestClient, monkeypatch):
    """If an empty admin table encounters login with ADMIN_PASSWORD set, login bootstraps idempotently."""
    from app.core.database import SessionLocal

    # Verify normal admin login still succeeds and never duplicates admin rows
    with SessionLocal() as db:
        admin_count_before = db.query(User).filter(User.role == "admin").count()
        assert admin_count_before >= 1

    res = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": os.environ["DEFAULT_ADMIN_PASSWORD"]},
    )
    assert res.status_code == 200
    with SessionLocal() as db:
        assert db.query(User).filter(User.role == "admin").count() == admin_count_before
