"""Attendance schemas."""

from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class AttendanceCreate(BaseModel):
    """Mark attendance for a single student."""

    student_id: int
    course_id: int
    attendance_date: date
    status: Literal["Present", "Absent"]
    remarks: Optional[str] = Field(None, max_length=255)


class AttendanceBulkItem(BaseModel):
    """Single item in a bulk attendance submission."""

    student_id: int
    status: Literal["Present", "Absent"]
    remarks: Optional[str] = Field(None, max_length=255)


class AttendanceBulkRequest(BaseModel):
    """Bulk attendance marking for a course on a specific date."""

    course_id: int
    attendance_date: date
    records: List[AttendanceBulkItem] = Field(..., min_length=1)


class AttendanceOut(BaseModel):
    """Attendance record response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    student_code: Optional[str] = None
    student_name: Optional[str] = None
    course_id: int
    course_code: Optional[str] = None
    course_name: Optional[str] = None
    attendance_date: date
    status: str
    remarks: Optional[str] = None
    created_at: datetime


class AttendanceSummaryOut(BaseModel):
    """Attendance percentage summary for a student or overall."""

    student_id: int
    student_code: str
    student_name: str
    course_name: Optional[str] = None
    total_classes: int
    present_count: int
    absent_count: int
    attendance_percentage: float
