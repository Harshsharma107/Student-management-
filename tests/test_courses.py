"""Tests for Course CRUD, Teacher CRUD, and assigning students to courses."""

from fastapi.testclient import TestClient


def test_course_and_teacher_crud_and_assignment(client: TestClient, admin_headers: dict):
    """Create teacher & course, update course, assign students, and delete."""
    # Create teacher
    t_res = client.post(
        "/api/v1/teachers",
        headers=admin_headers,
        json={
            "employee_id": "FAC-888",
            "full_name": "Dr. Ada Lovelace",
            "email": "ada.lovelace@edupulse.edu",
            "phone": "+1-555-8888",
            "department": "Computer Science",
            "specialization": "Algorithms",
            "hire_date": "2024-02-01",
        },
    )
    assert t_res.status_code == 201, t_res.text
    teacher_id = t_res.json()["id"]

    # Create course
    c_res = client.post(
        "/api/v1/courses",
        headers=admin_headers,
        json={
            "code": "ALG-505",
            "name": "Algorithmic Foundations",
            "description": "Complexity and graph algorithms",
            "credits": 4,
            "department": "Computer Science",
            "teacher_id": teacher_id,
        },
    )
    assert c_res.status_code == 201, c_res.text
    course_id = c_res.json()["id"]
    assert c_res.json()["teacher_name"] == "Dr. Ada Lovelace"

    # Update course
    upd_res = client.put(
        f"/api/v1/courses/{course_id}",
        headers=admin_headers,
        json={"credits": 5},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["credits"] == 5

    # Assign an existing seeded student (id=1) to the new course
    assign_res = client.post(
        f"/api/v1/courses/{course_id}/assign-students",
        headers=admin_headers,
        json={"student_ids": [1]},
    )
    assert assign_res.status_code == 200
    assert "Assigned 1 student" in assign_res.json()["message"]

    # Delete course and teacher
    assert client.delete(f"/api/v1/courses/{course_id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/teachers/{teacher_id}", headers=admin_headers).status_code == 200
