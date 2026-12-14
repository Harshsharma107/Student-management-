"""Tests for Database readiness, Health/Metrics probes, and API Error Handling."""

from fastapi.testclient import TestClient

from app.core.database import check_database_connection, settings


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
