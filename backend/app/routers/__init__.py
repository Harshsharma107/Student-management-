"""API v1 routers package."""

from app.routers import attendance, auth, courses, dashboard, marks, students, teachers

__all__ = [
    "auth",
    "dashboard",
    "teachers",
    "courses",
    "students",
    "attendance",
    "marks",
]
