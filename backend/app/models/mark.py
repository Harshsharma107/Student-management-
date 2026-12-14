"""Marks / academic assessment ORM model."""

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from app.models.course import Course
    from app.models.student import Student
from sqlalchemy import CheckConstraint, Date, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Mark(Base):
    """Student exam/assessment marks within a course."""

    __tablename__ = "marks"
    __table_args__ = (
        CheckConstraint("marks_obtained >= 0", name="ck_marks_non_negative"),
        CheckConstraint("max_marks > 0", name="ck_marks_max_positive"),
        CheckConstraint("marks_obtained <= max_marks", name="ck_marks_within_max"),
        Index("ix_marks_student_course", "student_id", "course_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    student_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_name: Mapped[str] = mapped_column(String(120), nullable=False)
    exam_type: Mapped[str] = mapped_column(String(50), nullable=False, default="Final")
    marks_obtained: Mapped[float] = mapped_column(Float, nullable=False)
    max_marks: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    exam_date: Mapped[date] = mapped_column(Date, nullable=False)
    remarks: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    recorded_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    student: Mapped["Student"] = relationship("Student", back_populates="marks")
    course: Mapped["Course"] = relationship("Course", back_populates="marks")
