"""Teachers CRUD API router."""

import math
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.core.security import get_current_user, require_roles
from app.models import Course, Teacher
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.teacher import TeacherCreate, TeacherOut, TeacherUpdate

router = APIRouter(prefix="/teachers", tags=["Teachers"])


def _to_teacher_out(teacher: Teacher, course_count: int) -> TeacherOut:
    return TeacherOut(
        id=teacher.id,
        employee_id=teacher.employee_id,
        full_name=teacher.full_name,
        email=teacher.email,
        phone=teacher.phone,
        department=teacher.department,
        specialization=teacher.specialization,
        hire_date=teacher.hire_date,
        is_active=teacher.is_active,
        created_at=teacher.created_at,
        course_count=course_count,
    )


@router.get(
    "",
    response_model=PaginatedResponse[TeacherOut],
    dependencies=[Depends(get_current_user)],
)
def list_teachers(
    search: Optional[str] = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List teachers with search and pagination."""
    query = db.query(Teacher)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Teacher.employee_id.ilike(term),
                Teacher.full_name.ilike(term),
                Teacher.email.ilike(term),
                Teacher.department.ilike(term),
            )
        )

    total = query.count()
    teachers = (
        query.order_by(Teacher.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    counts = dict(
        db.query(Course.teacher_id, func.count(Course.id))
        .filter(Course.teacher_id.isnot(None))
        .group_by(Course.teacher_id)
        .all()
    )

    items = [_to_teacher_out(t, counts.get(t.id, 0)) for t in teachers]
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.post(
    "",
    response_model=TeacherOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "staff"))],
)
def create_teacher(payload: TeacherCreate, db: Session = Depends(get_db)):
    """Create a new teacher record."""
    exists = (
        db.query(Teacher)
        .filter(
            (Teacher.employee_id == payload.employee_id)
            | (Teacher.email == payload.email)
        )
        .first()
    )
    if exists:
        raise ConflictException("Teacher with this Employee ID or email already exists.")

    teacher = Teacher(**payload.model_dump())
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return _to_teacher_out(teacher, 0)


@router.put(
    "/{teacher_id}",
    response_model=TeacherOut,
    dependencies=[Depends(require_roles("admin", "staff"))],
)
def update_teacher(
    teacher_id: int,
    payload: TeacherUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing teacher."""
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if teacher is None:
        raise NotFoundException("Teacher", teacher_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(teacher, field, value)

    db.commit()
    db.refresh(teacher)
    course_count = db.query(func.count(Course.id)).filter(Course.teacher_id == teacher.id).scalar() or 0
    return _to_teacher_out(teacher, course_count)


@router.delete(
    "/{teacher_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_roles("admin"))],
)
def delete_teacher(teacher_id: int, db: Session = Depends(get_db)):
    """Admin-only: delete a teacher."""
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if teacher is None:
        raise NotFoundException("Teacher", teacher_id)

    db.delete(teacher)
    db.commit()
    return MessageResponse(message=f"Teacher '{teacher.full_name}' deleted successfully.")
