"""Tests for Attendance, Marks calculation, Student Reports, and Dashboard summary."""

from datetime import date
from fastapi.testclient import TestClient


def test_attendance_marking_history_and_percentage(client: TestClient, admin_headers: dict):
    """Mark single & bulk attendance and verify history and percentage summary."""
    today = date.today().isoformat()

    # Create a dedicated test student to keep calculations deterministic
    s_res = client.post(
        "/api/v1/students",
        headers=admin_headers,
        json={
            "student_id": "STU-ATT-01",
            "full_name": "Alan Turing",
            "email": "alan.turing@student.edu",
            "phone_number": "+1-555-7001",
            "date_of_birth": "2003-06-23",
            "gender": "Male",
            "address": "23 Bletchley Rd",
            "course_id": 1,
            "admission_date": today,
            "status": "Active",
        },
    )
    assert s_res.status_code == 201
    sid = s_res.json()["id"]

    # Mark single attendance (Present)
    att1 = client.post(
        "/api/v1/attendance",
        headers=admin_headers,
        json={
            "student_id": sid,
            "course_id": 1,
            "attendance_date": "2026-01-10",
            "status": "Present",
            "remarks": "On time",
        },
    )
    assert att1.status_code == 201

    # Bulk mark attendance (Absent on next day)
    bulk = client.post(
        "/api/v1/attendance/bulk",
        headers=admin_headers,
        json={
            "course_id": 1,
            "attendance_date": "2026-01-11",
            "records": [{"student_id": sid, "status": "Absent", "remarks": "Medical"}],
        },
    )
    assert bulk.status_code == 201

    # History filter
    hist = client.get(f"/api/v1/attendance?student_id={sid}", headers=admin_headers)
    assert hist.status_code == 200
    assert hist.json()["total"] == 2

    # Summary percentage (1 Present / 2 Total = 50.0%)
    summary = client.get("/api/v1/attendance/summary", headers=admin_headers)
    assert summary.status_code == 200
    match = next(row for row in summary.json() if row["student_id"] == sid)
    assert match["attendance_percentage"] == 50.0

    # Add & update marks and generate student report
    m1 = client.post(
        "/api/v1/marks",
        headers=admin_headers,
        json={
            "student_id": sid,
            "course_id": 1,
            "subject_name": "Computability",
            "exam_type": "Final",
            "marks_obtained": 80,
            "max_marks": 100,
            "exam_date": today,
        },
    )
    assert m1.status_code == 201
    mark_id = m1.json()["id"]

    m_upd = client.put(
        f"/api/v1/marks/{mark_id}",
        headers=admin_headers,
        json={"marks_obtained": 92},
    )
    assert m_upd.status_code == 200
    assert m_upd.json()["percentage"] == 92.0
    assert m_upd.json()["grade"] == "A+"

    report = client.get(f"/api/v1/marks/report/{sid}", headers=admin_headers)
    assert report.status_code == 200
    rep_body = report.json()
    assert rep_body["total_marks_obtained"] == 92.0
    assert rep_body["overall_percentage"] == 92.0
    assert rep_body["attendance_percentage"] == 50.0
    assert rep_body["result_status"] == "Pass"

    # Cleanup
    assert client.delete(f"/api/v1/marks/{mark_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/students/{sid}", headers=admin_headers).status_code == 200


def test_dashboard_summary(client: TestClient, admin_headers: dict):
    """Dashboard summary returns KPIs and chart series."""
    res = client.get("/api/v1/dashboard/summary", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["total_students"] >= 8
    assert body["total_courses"] >= 4
    assert body["total_teachers"] >= 4
