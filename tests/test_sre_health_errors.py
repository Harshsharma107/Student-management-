"""Tests for Database readiness, Health/Metrics probes, Vercel config, and API Error Handling."""

import importlib
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.database import check_database_connection, settings


def test_vercel_entrypoint_import_and_config_normalization():
    """Verify Vercel's backend.app.main:app entrypoint imports cleanly from repo root."""
    mod = importlib.import_module("backend.app.main")
    assert hasattr(mod, "app")

    # Verify PostgreSQL scheme normalization for managed providers (Neon/Supabase/Render)
    s1 = Settings(DATABASE_URL="postgres://user:pass@host:5432/db", _env_file=None)
    assert s1.DATABASE_URL == "postgresql+psycopg://user:pass@host:5432/db"

    s2 = Settings(DATABASE_URL="postgresql://user:pass@host:5432/db", _env_file=None)
    assert s2.DATABASE_URL == "postgresql+psycopg://user:pass@host:5432/db"


def test_vercel_missing_db_does_not_crash_startup(monkeypatch):
    """On Vercel without DATABASE_URL, Settings marks DB unconfigured instead of using read-only SQLite."""
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    s = Settings(_env_file=None)
    assert s.is_vercel is True
    assert s.is_database_configured is False
    assert s.DATABASE_URL is None
    assert s.secret_key_missing_in_prod is True


def test_database_connection_and_health_probes(client: TestClient):
    """Verify /health, /ready, /metrics, and DB connection helper."""
    assert check_database_connection() is True

    h = client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "healthy"
    assert "X-Request-ID" in h.headers

    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"
    assert r.json()["checks"]["database"] == "connected"

    m = client.get("/metrics")
    assert m.status_code == 200
    assert "sms_http_requests_total" in m.text
    assert "sms_database_up 1.0" in m.text


def test_simulated_database_failure_returns_503(client: TestClient, monkeypatch):
    """Readiness probe returns HTTP 503 when DB check fails."""
    monkeypatch.setattr(settings, "SIMULATE_DB_FAILURE", True)
    res = client.get("/ready")
    assert res.status_code == 503
    assert res.json()["status"] == "not_ready"
    assert res.json()["checks"]["database"] == "unreachable"


def test_api_error_handling_formats(client: TestClient, admin_headers: dict):
    """Verify centralized 404, 409, and 422 structured error responses."""
    # 404 Not Found
    not_found = client.get("/api/v1/students/999999", headers=admin_headers)
    assert not_found.status_code == 404
    assert not_found.json()["error"]["code"] == "APP_ERROR"
    assert "request_id" in not_found.json()["error"]

    # 422 Validation Error (marks > max_marks)
    val_err = client.post(
        "/api/v1/marks",
        headers=admin_headers,
        json={
            "student_id": 1,
            "course_id": 1,
            "subject_name": "Testing",
            "exam_type": "Final",
            "marks_obtained": 150,
            "max_marks": 100,
            "exam_date": "2026-01-15",
        },
    )
    assert val_err.status_code == 422
    assert val_err.json()["error"]["code"] == "VALIDATION_ERROR"

    # 409 Conflict (duplicate course code)
    dup_err = client.post(
        "/api/v1/courses",
        headers=admin_headers,
        json={
            "code": "CS-101",
            "name": "Duplicate Course",
            "credits": 3,
            "department": "Computer Science",
        },
    )
    assert dup_err.status_code == 409
    assert dup_err.json()["error"]["code"] == "APP_ERROR"
