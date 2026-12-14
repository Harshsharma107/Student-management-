"""Course ORM model."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from app.models.attendance import Attendance
    from app.models.mark import Mark
    from app.models.student import Student
    from app.models.teacher import Teacher
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Course(Base):
    """Academic course / program that students enroll in."""

    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("credits > 0 AND credits <= 30", name="ck_courses_credits_range"),
        Index("ix_courses_department", "department"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    credits: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    department: Mapped[str] = mapped_column(String(80), nullable=False)
    teacher_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("teachers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    teacher: Mapped[Optional["Teacher"]] = relationship("Teacher", back_populates="courses")
    students: Mapped[List["Student"]] = relationship(
        "Student",
        back_populates="course",
        passive_deletes=True,
    )
    attendance_records: Mapped[List["Attendance"]] = relationship(
        "Attendance",
        back_populates="course",
        cascade="all, delete-orphan",
    )
    marks: Mapped[List["Mark"]] = relationship(
        "Mark",
        back_populates="course",
        cascade="all, delete-orphan",
    )
