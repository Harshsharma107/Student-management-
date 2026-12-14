"""Tests for Student CRUD, search, filtering, pagination, and individual profiles."""

from datetime import date
from fastapi.testclient import TestClient


def test_student_crud_search_filter_and_profile(
    client: TestClient, admin_headers: dict, staff_headers: dict
):
    """Create, read, search, filter, update, inspect profile, and delete a student."""
    # Create student
    create_res = client.post(
        "/api/v1/students",
        headers=admin_headers,
        json={
            "student_id": "STU-TEST-101",
            "full_name": "Grace Hopper",
            "email": "grace.hopper@student.edu",
            "phone_number": "+1-555-9000",
            "date_of_birth": "2003-12-09",
            "gender": "Female",
            "address": "100 Compiler Way, Arlington, VA",
            "course_id": 1,
            "admission_date": date.today().isoformat(),
            "status": "Active",
        },
    )
    assert create_res.status_code == 201, create_res.text
    student = create_res.json()
    pk = student["id"]
    assert student["student_id"] == "STU-TEST-101"

    # Search & filter
    search_res = client.get("/api/v1/students?search=Grace&gender=Female", headers=admin_headers)
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1

    # Pagination
    pag_res = client.get("/api/v1/students?page=1&page_size=2", headers=admin_headers)
    assert pag_res.status_code == 200
    assert len(pag_res.json()["items"]) == 2
    assert pag_res.json()["total_pages"] >= 4

    # View individual student profile
    profile_res = client.get(f"/api/v1/students/{pk}", headers=admin_headers)
    assert profile_res.status_code == 200
    assert profile_res.json()["email"] == "grace.hopper@student.edu"

    # Update student
    upd_res = client.put(
        f"/api/v1/students/{pk}",
        headers=staff_headers,
        json={"status": "Graduated", "phone_number": "+1-555-9111"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["status"] == "Graduated"

    # Staff cannot delete student (admin-only)
    assert client.delete(f"/api/v1/students/{pk}", headers=staff_headers).status_code == 403

    # Admin deletes student
    del_res = client.delete(f"/api/v1/students/{pk}", headers=admin_headers)
    assert del_res.status_code == 200

    # Confirm deleted returns 404
    assert client.get(f"/api/v1/students/{pk}", headers=admin_headers).status_code == 404
