"""Marks and academic report schemas."""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class MarkCreate(BaseModel):
    """Add marks for a student."""

    student_id: int
    course_id: int
    subject_name: str = Field(..., min_length=2, max_length=120)
    exam_type: str = Field("Final", min_length=2, max_length=50)
    marks_obtained: float = Field(..., ge=0)
    max_marks: float = Field(100.0, gt=0)
    exam_date: date
    remarks: Optional[str] = Field(None, max_length=255)

    @model_validator(mode="after")
    def validate_marks_within_max(self):
        if self.marks_obtained > self.max_marks:
            raise ValueError("marks_obtained cannot exceed max_marks.")
        return self


class MarkUpdate(BaseModel):
    """Update marks entry."""

    subject_name: Optional[str] = Field(None, min_length=2, max_length=120)
    exam_type: Optional[str] = Field(None, min_length=2, max_length=50)
    marks_obtained: Optional[float] = Field(None, ge=0)
    max_marks: Optional[float] = Field(None, gt=0)
    exam_date: Optional[date] = None
    remarks: Optional[str] = Field(None, max_length=255)


class MarkOut(BaseModel):
    """Marks API response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    student_code: Optional[str] = None
    student_name: Optional[str] = None
    course_id: int
    course_code: Optional[str] = None
    course_name: Optional[str] = None
    subject_name: str
    exam_type: str
    marks_obtained: float
    max_marks: float
    percentage: float
    grade: str
    exam_date: date
    remarks: Optional[str] = None
    created_at: datetime


class StudentReportOut(BaseModel):
    """Comprehensive student academic & attendance report."""

    student_id: int
    student_code: str
    full_name: str
    email: str
    course_name: Optional[str] = None
    course_code: Optional[str] = None
    admission_date: date
    status: str
    total_classes: int
    present_classes: int
    attendance_percentage: float
    total_marks_obtained: float
    total_max_marks: float
    overall_percentage: float
    overall_grade: str
    result_status: str
    marks_breakdown: List[MarkOut]
    generated_at: datetime
