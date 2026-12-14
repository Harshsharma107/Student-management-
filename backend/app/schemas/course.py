"""Course schemas."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CourseBase(BaseModel):
    """Shared course fields."""

    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    credits: int = Field(4, ge=1, le=30)
    department: str = Field(..., min_length=2, max_length=80)
    teacher_id: Optional[int] = None


class CourseCreate(CourseBase):
    """Create course request."""


class CourseUpdate(BaseModel):
    """Partial update course request."""

    code: Optional[str] = Field(None, min_length=2, max_length=20)
    name: Optional[str] = Field(None, min_length=2, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    credits: Optional[int] = Field(None, ge=1, le=30)
    department: Optional[str] = Field(None, min_length=2, max_length=80)
    teacher_id: Optional[int] = None


class CourseOut(CourseBase):
    """Course API response with teacher name and enrolled count."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    teacher_name: Optional[str] = None
    student_count: int = 0
    created_at: datetime


class AssignStudentsRequest(BaseModel):
    """Assign one or more students to a course."""

    student_ids: List[int] = Field(..., min_length=1)
