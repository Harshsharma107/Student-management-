"""Courses CRUD and student enrollment router."""

import math
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.exceptions import ConflictException, NotFoundException
from app.core.security import get_current_user, require_roles
from app.models import Course, Student, Teacher
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.course import (
    AssignStudentsRequest,
    CourseCreate,
    CourseOut,
    CourseUpdate,
)

router = APIRouter(prefix="/courses", tags=["Courses"])


def _to_course_out(course: Course, student_count: int) -> CourseOut:
    return CourseOut(
        id=course.id,
        code=course.code,
        name=course.name,
        description=course.description,
        credits=course.credits,
        department=course.department,
        teacher_id=course.teacher_id,
        teacher_name=course.teacher.full_name if course.teacher else None,
        student_count=student_count,
        created_at=course.created_at,
    )


@router.get(
    "",
    response_model=PaginatedResponse[CourseOut],
    dependencies=[Depends(get_current_user)],
)
def list_courses(
    search: Optional[str] = Query(None, max_length=100),
    department: Optional[str] = Query(None, max_length=80),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List courses with optional search, department filter, and pagination."""
    query = db.query(Course).options(joinedload(Course.teacher))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Course.code.ilike(term),
                Course.name.ilike(term),
                Course.department.ilike(term),
            )
        )
    if department:
        query = query.filter(Course.department == department)

    total = query.count()
    courses = (
        query.order_by(Course.code.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    counts = dict(
        db.query(Student.course_id, func.count(Student.id))
        .filter(Student.course_id.isnot(None))
        .group_by(Student.course_id)
        .all()
    )

    items = [_to_course_out(c, counts.get(c.id, 0)) for c in courses]
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.get(
    "/{course_id}",
    response_model=CourseOut,
    dependencies=[Depends(get_current_user)],
)
def get_course(course_id: int, db: Session = Depends(get_db)):
    """Fetch a single course by ID."""
    course = (
        db.query(Course)
        .options(joinedload(Course.teacher))
        .filter(Course.id == course_id)
        .first()
    )
    if course is None:
        raise NotFoundException("Course", course_id)
    count = db.query(func.count(Student.id)).filter(Student.course_id == course.id).scalar() or 0
    return _to_course_out(course, count)


@router.post(
    "",
    response_model=CourseOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("admin", "staff"))],
)
def create_course(payload: CourseCreate, db: Session = Depends(get_db)):
    """Create a new course."""
    if db.query(Course).filter(Course.code == payload.code).first():
        raise ConflictException(f"Course with code '{payload.code}' already exists.")

    if payload.teacher_id is not None:
        if db.query(Teacher).filter(Teacher.id == payload.teacher_id).first() is None:
            raise NotFoundException("Teacher", payload.teacher_id)

    course = Course(**payload.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    course = (
        db.query(Course)
        .options(joinedload(Course.teacher))
        .filter(Course.id == course.id)
        .first()
    )
    return _to_course_out(course, 0)


@router.put(
    "/{course_id}",
    response_model=CourseOut,
    dependencies=[Depends(require_roles("admin", "staff"))],
)
def update_course(
    course_id: int,
    payload: CourseUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing course."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if course is None:
        raise NotFoundException("Course", course_id)

    update_data = payload.model_dump(exclude_unset=True)
    if "teacher_id" in update_data and update_data["teacher_id"] is not None:
        if db.query(Teacher).filter(Teacher.id == update_data["teacher_id"]).first() is None:
            raise NotFoundException("Teacher", update_data["teacher_id"])

    for field, value in update_data.items():
        setattr(course, field, value)

    db.commit()
    db.refresh(course)
    course = (
        db.query(Course)
        .options(joinedload(Course.teacher))
        .filter(Course.id == course.id)
        .first()
    )
    count = db.query(func.count(Student.id)).filter(Student.course_id == course.id).scalar() or 0
    return _to_course_out(course, count)


@router.delete(
    "/{course_id}",
    response_model=MessageResponse,
    dependencies=[Depends(require_roles("admin"))],
)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    """Admin-only: delete a course."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if course is None:
        raise NotFoundException("Course", course_id)

    db.delete(course)
    db.commit()
    return MessageResponse(message=f"Course '{course.code} - {course.name}' deleted successfully.")


@router.post(
    "/{course_id}/assign-students",
    response_model=MessageResponse,
    dependencies=[Depends(require_roles("admin", "staff"))],
)
def assign_students_to_course(
    course_id: int,
    payload: AssignStudentsRequest,
    db: Session = Depends(get_db),
):
    """Assign a list of students to this course."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if course is None:
        raise NotFoundException("Course", course_id)

    students = db.query(Student).filter(Student.id.in_(payload.student_ids)).all()
    if not students:
        raise NotFoundException("Students", payload.student_ids)

    for stu in students:
        stu.course_id = course.id

    db.commit()
    return MessageResponse(
        message=f"Assigned {len(students)} student(s) to {course.code} ({course.name})."
    )
