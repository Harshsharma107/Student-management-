"""Attendance marking, history, and percentage calculation router."""

import math
from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import case, func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.core.security import get_current_user, require_roles
from app.models import Attendance, Course, Student, User
from app.schemas.attendance import (
    AttendanceBulkRequest,
    AttendanceCreate,
    AttendanceOut,
    AttendanceSummaryOut,
)
from app.schemas.common import MessageResponse, PaginatedResponse

router = APIRouter(prefix="/attendance", tags=["Attendance"])


def _to_attendance_out(record: Attendance) -> AttendanceOut:
    return AttendanceOut(
        id=record.id,
        student_id=record.student_id,
        student_code=record.student.student_id if record.student else None,
        student_name=record.student.full_name if record.student else None,
        course_id=record.course_id,
        course_code=record.course.code if record.course else None,
        course_name=record.course.name if record.course else None,
        attendance_date=record.attendance_date,
        status=record.status,
        remarks=record.remarks,
        created_at=record.created_at,
    )


@router.get(
    "",
    response_model=PaginatedResponse[AttendanceOut],
    dependencies=[Depends(get_current_user)],
)
def list_attendance_history(
    student_id: Optional[int] = Query(None),
    course_id: Optional[int] = Query(None),
    attendance_date: Optional[date] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Fetch paginated attendance history with optional filters."""
    query = db.query(Attendance).options(
        joinedload(Attendance.student),
        joinedload(Attendance.course),
    )

    if student_id is not None:
        query = query.filter(Attendance.student_id == student_id)
    if course_id is not None:
        query = query.filter(Attendance.course_id == course_id)
    if attendance_date is not None:
        query = query.filter(Attendance.attendance_date == attendance_date)
    if status_filter:
        query = query.filter(Attendance.status == status_filter)

    total = query.count()
    records = (
        query.order_by(Attendance.attendance_date.desc(), Attendance.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedResponse(
        items=[_to_attendance_out(r) for r in records],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.post(
    "",
    response_model=AttendanceOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "staff", "teacher"))],
)
def mark_attendance(
    payload: AttendanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mark or update attendance for one student on a given date and course."""
    if db.query(Student).filter(Student.id == payload.student_id).first() is None:
        raise NotFoundException("Student", payload.student_id)
    if db.query(Course).filter(Course.id == payload.course_id).first() is None:
        raise NotFoundException("Course", payload.course_id)

    existing = (
        db.query(Attendance)
        .filter(
            Attendance.student_id == payload.student_id,
            Attendance.course_id == payload.course_id,
            Attendance.attendance_date == payload.attendance_date,
        )
        .first()
    )

    if existing:
        existing.status = payload.status
        existing.remarks = payload.remarks
        existing.recorded_by = current_user.id
        record = existing
    else:
        record = Attendance(
            student_id=payload.student_id,
            course_id=payload.course_id,
            attendance_date=payload.attendance_date,
            status=payload.status,
            remarks=payload.remarks,
            recorded_by=current_user.id,
        )
        db.add(record)

    db.commit()
    db.refresh(record)
    record = (
        db.query(Attendance)
        .options(joinedload(Attendance.student), joinedload(Attendance.course))
        .filter(Attendance.id == record.id)
        .first()
    )
    return _to_attendance_out(record)


@router.post(
    "/bulk",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "staff", "teacher"))],
)
def bulk_mark_attendance(
    payload: AttendanceBulkRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upsert attendance records for multiple students in one class session."""
    if db.query(Course).filter(Course.id == payload.course_id).first() is None:
        raise NotFoundException("Course", payload.course_id)

    processed = 0
    for item in payload.records:
        if db.query(Student).filter(Student.id == item.student_id).first() is None:
            raise NotFoundException("Student", item.student_id)

        existing = (
            db.query(Attendance)
            .filter(
                Attendance.student_id == item.student_id,
                Attendance.course_id == payload.course_id,
                Attendance.attendance_date == payload.attendance_date,
            )
            .first()
        )
        if existing:
            existing.status = item.status
            existing.remarks = item.remarks
            existing.recorded_by = current_user.id
        else:
            db.add(
                Attendance(
                    student_id=item.student_id,
                    course_id=payload.course_id,
                    attendance_date=payload.attendance_date,
                    status=item.status,
                    remarks=item.remarks,
                    recorded_by=current_user.id,
                )
            )
        processed += 1

    db.commit()
    return MessageResponse(
        message=f"Saved attendance for {processed} student(s) on {payload.attendance_date}."
    )


@router.get(
    "/summary",
    response_model=List[AttendanceSummaryOut],
    dependencies=[Depends(get_current_user)],
)
def get_attendance_summary(
    course_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
):
    """Calculate attendance percentage per student."""
    query = (
        db.query(
            Student.id.label("student_id"),
            Student.student_id.label("student_code"),
            Student.full_name.label("student_name"),
            Course.name.label("course_name"),
            func.count(Attendance.id).label("total_classes"),
            func.sum(case((Attendance.status == "Present", 1), else_=0)).label("present_count"),
            func.sum(case((Attendance.status == "Absent", 1), else_=0)).label("absent_count"),
        )
        .outerjoin(Course, Student.course_id == Course.id)
        .outerjoin(Attendance, Attendance.student_id == Student.id)
    )
    if course_id is not None:
        query = query.filter(Student.course_id == course_id)

    rows = (
        query.group_by(Student.id, Student.student_id, Student.full_name, Course.name)
        .order_by(Student.student_id.asc())
        .all()
    )

    results = []
    for row in rows:
        total = int(row.total_classes or 0)
        present = int(row.present_count or 0)
        absent = int(row.absent_count or 0)
        pct = round((present / total) * 100.0, 1) if total > 0 else 0.0
        results.append(
            AttendanceSummaryOut(
                student_id=row.student_id,
                student_code=row.student_code,
                student_name=row.student_name,
                course_name=row.course_name,
                total_classes=total,
                present_count=present,
                absent_count=absent,
                attendance_percentage=pct,
            )
        )
    return results
