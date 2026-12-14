"""Marks management, percentage calculation, and student report generation router."""

import math
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.core.security import get_current_user, require_roles
from app.models import Attendance, Course, Mark, Student, User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.mark import MarkCreate, MarkOut, MarkUpdate, StudentReportOut
from app.services.seed import calculate_grade

router = APIRouter(prefix="/marks", tags=["Marks"])


def _to_mark_out(mark: Mark) -> MarkOut:
    pct = round((mark.marks_obtained / mark.max_marks) * 100.0, 1) if mark.max_marks > 0 else 0.0
    return MarkOut(
        id=mark.id,
        student_id=mark.student_id,
        student_code=mark.student.student_id if mark.student else None,
        student_name=mark.student.full_name if mark.student else None,
        course_id=mark.course_id,
        course_code=mark.course.code if mark.course else None,
        course_name=mark.course.name if mark.course else None,
        subject_name=mark.subject_name,
        exam_type=mark.exam_type,
        marks_obtained=mark.marks_obtained,
        max_marks=mark.max_marks,
        percentage=pct,
        grade=calculate_grade(pct),
        exam_date=mark.exam_date,
        remarks=mark.remarks,
        created_at=mark.created_at,
    )


@router.get(
    "",
    response_model=PaginatedResponse[MarkOut],
    dependencies=[Depends(get_current_user)],
)
def list_marks(
    student_id: Optional[int] = Query(None),
    course_id: Optional[int] = Query(None),
    exam_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List marks and calculated percentages with pagination and filtering."""
    query = db.query(Mark).options(joinedload(Mark.student), joinedload(Mark.course))
    if student_id is not None:
        query = query.filter(Mark.student_id == student_id)
    if course_id is not None:
        query = query.filter(Mark.course_id == course_id)
    if exam_type:
        query = query.filter(Mark.exam_type == exam_type)

    total = query.count()
    records = (
        query.order_by(Mark.exam_date.desc(), Mark.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return PaginatedResponse(
        items=[_to_mark_out(m) for m in records],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.post(
    "",
    response_model=MarkOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "staff", "teacher"))],
)
def create_mark(
    payload: MarkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Record marks for a student."""
    if db.query(Student).filter(Student.id == payload.student_id).first() is None:
        raise NotFoundException("Student", payload.student_id)
    if db.query(Course).filter(Course.id == payload.course_id).first() is None:
        raise NotFoundException("Course", payload.course_id)

    mark = Mark(
        **payload.model_dump(),
        recorded_by=current_user.id,
    )
    db.add(mark)
    db.commit()
    db.refresh(mark)
    mark = (
        db.query(Mark)
        .options(joinedload(Mark.student), joinedload(Mark.course))
        .filter(Mark.id == mark.id)
        .first()
    )
    return _to_mark_out(mark)


@router.put(
    "/{mark_id}",
    response_model=MarkOut,
    dependencies=[Depends(require_roles("admin", "staff", "teacher"))],
)
def update_mark(
    mark_id: int,
    payload: MarkUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing marks entry."""
    mark = db.query(Mark).filter(Mark.id == mark_id).first()
    if mark is None:
        raise NotFoundException("Mark", mark_id)

    update_data = payload.model_dump(exclude_unset=True)
    new_obtained = update_data.get("marks_obtained", mark.marks_obtained)
    new_max = update_data.get("max_marks", mark.max_marks)
    if new_obtained > new_max:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="marks_obtained cannot exceed max_marks.",
        )

    for field, value in update_data.items():
        setattr(mark, field, value)

    db.commit()
    db.refresh(mark)
    mark = (
        db.query(Mark)
        .options(joinedload(Mark.student), joinedload(Mark.course))
        .filter(Mark.id == mark.id)
        .first()
    )
    return _to_mark_out(mark)


@router.delete(
    "/{mark_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_roles("admin"))],
)
def delete_mark(mark_id: int, db: Session = Depends(get_db)):
    """Admin-only: delete a marks entry."""
    mark = db.query(Mark).filter(Mark.id == mark_id).first()
    if mark is None:
        raise NotFoundException("Mark", mark_id)

    db.delete(mark)
    db.commit()
    return MessageResponse(message="Marks entry deleted successfully.")


@router.get(
    "/report/{student_pk}",
    response_model=StudentReportOut,
    dependencies=[Depends(get_current_user)],
)
def generate_student_report(student_pk: int, db: Session = Depends(get_db)):
    """Generate a complete student academic & attendance report card."""
    student = (
        db.query(Student)
        .options(joinedload(Student.course))
        .filter(Student.id == student_pk)
        .first()
    )
    if student is None:
        raise NotFoundException("Student", student_pk)

    marks = (
        db.query(Mark)
        .options(joinedload(Mark.student), joinedload(Mark.course))
        .filter(Mark.student_id == student.id)
        .order_by(Mark.exam_date.desc(), Mark.id.desc())
        .all()
    )
    marks_breakdown = [_to_mark_out(m) for m in marks]

    total_obtained = round(sum(m.marks_obtained for m in marks), 2)
    total_max = round(sum(m.max_marks for m in marks), 2)
    overall_pct = round((total_obtained / total_max) * 100.0, 1) if total_max > 0 else 0.0
    overall_grade = calculate_grade(overall_pct) if total_max > 0 else "N/A"
    result_status = "Pending" if total_max == 0 else ("Pass" if overall_pct >= 50.0 else "Needs Improvement")

    total_classes = (
        db.query(func.count(Attendance.id))
        .filter(Attendance.student_id == student.id)
        .scalar()
        or 0
    )
    present_classes = (
        db.query(func.count(Attendance.id))
        .filter(Attendance.student_id == student.id, Attendance.status == "Present")
        .scalar()
        or 0
    )
    att_pct = round((present_classes / total_classes) * 100.0, 1) if total_classes > 0 else 0.0

    return StudentReportOut(
        student_id=student.id,
        student_code=student.student_id,
        full_name=student.full_name,
        email=student.email,
        course_name=student.course.name if student.course else None,
        course_code=student.course.code if student.course else None,
        admission_date=student.admission_date,
        status=student.status,
        total_classes=total_classes,
        present_classes=present_classes,
        attendance_percentage=att_pct,
        total_marks_obtained=total_obtained,
        total_max_marks=total_max,
        overall_percentage=overall_pct,
        overall_grade=overall_grade,
        result_status=result_status,
        marks_breakdown=marks_breakdown,
        generated_at=datetime.now(timezone.utc),
    )
