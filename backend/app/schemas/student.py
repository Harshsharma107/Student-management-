"""Student schemas."""

from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class StudentBase(BaseModel):
    """Shared student fields matching required specification."""

    student_id: str = Field(..., min_length=2, max_length=30)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone_number: str = Field(..., min_length=5, max_length=30)
    date_of_birth: date
    gender: Literal["Male", "Female", "Other"]
    address: str = Field(..., min_length=3, max_length=500)
    course_id: Optional[int] = None
    admission_date: date
    status: Literal["Active", "Inactive", "Graduated"] = "Active"


class StudentCreate(StudentBase):
    """Create student request."""


class StudentUpdate(BaseModel):
    """Partial update student request."""

    student_id: Optional[str] = Field(None, min_length=2, max_length=30)
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = Field(None, min_length=5, max_length=30)
    date_of_birth: Optional[date] = None
    gender: Optional[Literal["Male", "Female", "Other"]] = None
    address: Optional[str] = Field(None, min_length=3, max_length=500)
    course_id: Optional[int] = None
    admission_date: Optional[date] = None
    status: Optional[Literal["Active", "Inactive", "Graduated"]] = None


class StudentOut(StudentBase):
    """Student API response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    course_name: Optional[str] = None
    course_code: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class StudentProfileOut(StudentOut):
    """Detailed student profile including attendance & marks summary."""

    attendance_total: int = 0
    attendance_present: int = 0
    attendance_percentage: float = 0.0
    marks_obtained_total: float = 0.0
    marks_max_total: float = 0.0
    marks_percentage: float = 0.0
    grade: str = "N/A"
