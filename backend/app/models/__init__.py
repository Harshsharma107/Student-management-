"""SQLAlchemy ORM model exports for Alembic autogeneration and app imports."""

from app.models.attendance import Attendance
from app.models.course import Course
from app.models.mark import Mark
from app.models.student import Student
from app.models.teacher import Teacher
from app.models.user import User

__all__ = [
    "User",
    "Teacher",
    "Course",
    "Student",
    "Attendance",
    "Mark",
]
