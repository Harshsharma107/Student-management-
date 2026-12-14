"""Dashboard summary and analytics schemas."""

from datetime import date
from typing import List, Optional
from pydantic import BaseModel


class RecentRegistrationItem(BaseModel):
    """Compact student entry for dashboard recent registrations table."""

    id: int
    student_id: str
    full_name: str
    email: str
    course_name: Optional[str] = None
    admission_date: date
    status: str


class AttendanceTrendPoint(BaseModel):
    """Daily attendance counts for trend chart."""

    date: str
    present: int
    absent: int


class CourseEnrollmentItem(BaseModel):
    """Course enrollment count for distribution chart."""

    course_code: str
    course_name: str
    student_count: int


class DashboardSummaryOut(BaseModel):
    """Top-level KPIs, charts, and recent activity for the dashboard."""

    total_students: int
    active_students: int
    total_courses: int
    total_teachers: int
    total_attendance_records: int
    overall_attendance_rate: float
    average_marks_percentage: float
    recent_registrations: List[RecentRegistrationItem]
    attendance_trend: List[AttendanceTrendPoint]
    course_enrollment: List[CourseEnrollmentItem]
