"""Students CRUD, search/filter, pagination, and detailed profile router."""

import math
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.core.security import get_current_user, require_roles
from app.models import Attendance, Course, Mark, Student
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.student import (
    StudentCreate,
    StudentOut,
    StudentProfileOut,
    StudentUpdate,
)
from app.services.seed import calculate_grade

router = APIRouter(prefix="/students", tags=["Students"])


def _to_student_out(student: Student) -> StudentOut:
    return StudentOut(
        id=student.id,
        student_id=student.student_id,
        full_name=student.full_name,
        email=student.email,
        phone_number=student.phone_number,
        date_of_birth=student.date_of_birth,
        gender=student.gender,
        address=student.address,
        course_id=student.course_id,
        course_name=student.course.name if student.course else None,
        course_code=student.course.code if student.course else None,
        admission_date=student.admission_date,
        status=student.status,
        created_at=student.created_at,
        updated_at=student.updated_at,
    )


@router.get(
    "",
    response_model=PaginatedResponse[StudentOut],
    dependencies=[Depends(get_current_user)],
)
def list_students(
    search: Optional[str] = Query(None, max_length=120),
    course_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    gender: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List students with search, multi-attribute filtering, and pagination."""
    query = db.query(Student).options(joinedload(Student.course))

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Student.student_id.ilike(term),
                Student.full_name.ilike(term),
                Student.email.ilike(term),
                Student.phone_number.ilike(term),
            )
        )
    if course_id is not None:
        query = query.filter(Student.course_id == course_id)
    if status_filter:
        query = query.filter(Student.status == status_filter)
    if gender:
        query = query.filter(Student.gender == gender)

    total = query.count()
    students = (
        query.order_by(Student.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedResponse(
        items=[_to_student_out(s) for s in students],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.get(
    "/{student_pk}",
    response_model=StudentProfileOut,
    dependencies=[Depends(get_current_user)],
)
def get_student_profile(student_pk: int, db: Session = Depends(get_db)):
    """Get individual student profile with attendance and academic summary."""
    student = (
        db.query(Student)
        .options(joinedload(Student.course))
        .filter(Student.id == student_pk)
        .first()
    )
    if student is None:
        raise NotFoundException("Student", student_pk)

    att_total = (
        db.query(func.count(Attendance.id))
        .filter(Attendance.student_id == student.id)
        .scalar()
        or 0
    )
    att_present = (
        db.query(func.count(Attendance.id))
        .filter(Attendance.student_id == student.id, Attendance.status == "Present")
        .scalar()
        or 0
    )
    att_pct = round((att_present / att_total) * 100.0, 1) if att_total > 0 else 0.0

    marks_agg = (
        db.query(
            func.coalesce(func.sum(Mark.marks_obtained), 0.0),
            func.coalesce(func.sum(Mark.max_marks), 0.0),
        )
        .filter(Mark.student_id == student.id)
        .first()
    )
    obtained_total = float(marks_agg[0] or 0.0)
    max_total = float(marks_agg[1] or 0.0)
    marks_pct = round((obtained_total / max_total) * 100.0, 1) if max_total > 0 else 0.0
    grade = calculate_grade(marks_pct) if max_total > 0 else "N/A"

    base = _to_student_out(student).model_dump()
    return StudentProfileOut(
        **base,
        attendance_total=att_total,
        attendance_present=att_present,
        attendance_percentage=att_pct,
        marks_obtained_total=round(obtained_total, 2),
        marks_max_total=round(max_total, 2),
        marks_percentage=marks_pct,
        grade=grade,
    )


@router.post(
    "",
    response_model=StudentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "staff"))],
)
def create_student(payload: StudentCreate, db: Session = Depends(get_db)):
    """Register a new student."""
    exists = (
        db.query(Student)
        .filter(
            (Student.student_id == payload.student_id)
            | (Student.email == payload.email)
        )
        .first()
    )
    if exists:
        raise ConflictException("Student with this Student ID or email already exists.")

    if payload.course_id is not None:
        if db.query(Course).filter(Course.id == payload.course_id).first() is None:
            raise NotFoundException("Course", payload.course_id)

    student = Student(**payload.model_dump())
    db.add(student)
    db.commit()
    db.refresh(student)
    student = (
        db.query(Student)
        .options(joinedload(Student.course))
        .filter(Student.id == student.id)
        .first()
    )
    return _to_student_out(student)


@router.put(
    "/{student_pk}",
    response_model=StudentOut,
    dependencies=[Depends(require_roles("admin", "staff"))],
)
def update_student(
    student_pk: int,
    payload: StudentUpdate,
    db: Session = Depends(get_db),
):
    """Update student information."""
    student = db.query(Student).filter(Student.id == student_pk).first()
    if student is None:
        raise NotFoundException("Student", student_pk)

    update_data = payload.model_dump(exclude_unset=True)
    if "course_id" in update_data and update_data["course_id"] is not None:
        if db.query(Course).filter(Course.id == update_data["course_id"]).first() is None:
            raise NotFoundException("Course", update_data["course_id"])

    for field, value in update_data.items():
        setattr(student, field, value)

    db.commit()
    db.refresh(student)
    student = (
        db.query(Student)
        .options(joinedload(Student.course))
        .filter(Student.id == student.id)
        .first()
    )
    return _to_student_out(student)


@router.delete(
    "/{student_pk}",
    response_model=MessageResponse,
    dependencies=[Depends(require_roles("admin"))],
)
def delete_student(student_pk: int, db: Session = Depends(get_db)):
    """Admin-only: delete a student record."""
    student = db.query(Student).filter(Student.id == student_pk).first()
    if student is None:
        raise NotFoundException("Student", student_pk)

    db.delete(student)
    db.commit()
    return MessageResponse(
        message=f"Student '{student.full_name}' ({student.student_id}) deleted successfully."
    )
