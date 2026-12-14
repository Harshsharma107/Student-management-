"""Dashboard analytics and KPI summary router."""

from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import case, func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models import Attendance, Course, Mark, Student, Teacher
from app.schemas.dashboard import (
    AttendanceTrendPoint,
    CourseEnrollmentItem,
    DashboardSummaryOut,
    RecentRegistrationItem,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "/summary",
    response_model=DashboardSummaryOut,
    dependencies=[Depends(get_current_user)],
)
def get_dashboard_summary(db: Session = Depends(get_db)):
    """Aggregate KPI cards, charts, and recent registrations for the dashboard."""
    total_students = db.query(func.count(Student.id)).scalar() or 0
    active_students = (
        db.query(func.count(Student.id)).filter(Student.status == "Active").scalar() or 0
    )
    total_courses = db.query(func.count(Course.id)).scalar() or 0
    total_teachers = db.query(func.count(Teacher.id)).scalar() or 0
    total_attendance_records = db.query(func.count(Attendance.id)).scalar() or 0

    present_count = (
        db.query(func.count(Attendance.id))
        .filter(Attendance.status == "Present")
        .scalar()
        or 0
    )
    overall_attendance_rate = (
        round((present_count / total_attendance_records) * 100.0, 1)
        if total_attendance_records > 0
        else 0.0
    )

    avg_pct = db.query(
        func.avg((Mark.marks_obtained / Mark.max_marks) * 100.0)
    ).scalar()
    average_marks_percentage = round(float(avg_pct), 1) if avg_pct is not None else 0.0

    # Recent registrations (latest 6)
    recent_students = (
        db.query(Student)
        .options(joinedload(Student.course))
        .order_by(Student.admission_date.desc(), Student.id.desc())
        .limit(6)
        .all()
    )
    recent_registrations = [
        RecentRegistrationItem(
            id=s.id,
            student_id=s.student_id,
            full_name=s.full_name,
            email=s.email,
            course_name=s.course.name if s.course else "Unassigned",
            admission_date=s.admission_date,
            status=s.status,
        )
        for s in recent_students
    ]

    # Attendance trend over the last 7 distinct dates (or last 7 days)
    trend_rows = (
        db.query(
            Attendance.attendance_date,
            func.sum(case((Attendance.status == "Present", 1), else_=0)).label("present"),
            func.sum(case((Attendance.status == "Absent", 1), else_=0)).label("absent"),
        )
        .group_by(Attendance.attendance_date)
        .order_by(Attendance.attendance_date.desc())
        .limit(7)
        .all()
    )
    trend_rows.reverse()

    if trend_rows:
        attendance_trend = [
            AttendanceTrendPoint(
                date=row.attendance_date.isoformat(),
                present=int(row.present or 0),
                absent=int(row.absent or 0),
            )
            for row in trend_rows
        ]
    else:
        today = date.today()
        attendance_trend = [
            AttendanceTrendPoint(
                date=(today - timedelta(days=i)).isoformat(),
                present=0,
                absent=0,
            )
            for i in range(4, -1, -1)
        ]

    # Course enrollment distribution
    course_rows = (
        db.query(
            Course.code,
            Course.name,
            func.count(Student.id).label("student_count"),
        )
        .outerjoin(Student, Student.course_id == Course.id)
        .group_by(Course.id, Course.code, Course.name)
        .order_by(Course.code.asc())
        .all()
    )
    course_enrollment = [
        CourseEnrollmentItem(
            course_code=r.code,
            course_name=r.name,
            student_count=int(r.student_count or 0),
        )
        for r in course_rows
    ]

    return DashboardSummaryOut(
        total_students=total_students,
        active_students=active_students,
        total_courses=total_courses,
        total_teachers=total_teachers,
        total_attendance_records=total_attendance_records,
        overall_attendance_rate=overall_attendance_rate,
        average_marks_percentage=average_marks_percentage,
        recent_registrations=recent_registrations,
        attendance_trend=attendance_trend,
        course_enrollment=course_enrollment,
    )
