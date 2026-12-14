"""Teacher schemas."""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TeacherBase(BaseModel):
    """Shared teacher fields."""

    employee_id: str = Field(..., min_length=2, max_length=30)
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(..., min_length=5, max_length=30)
    department: str = Field(..., min_length=2, max_length=80)
    specialization: Optional[str] = Field(None, max_length=120)
    hire_date: date
    is_active: bool = True


class TeacherCreate(TeacherBase):
    """Create teacher request."""


class TeacherUpdate(BaseModel):
    """Partial update teacher request."""

    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, min_length=5, max_length=30)
    department: Optional[str] = Field(None, min_length=2, max_length=80)
    specialization: Optional[str] = Field(None, max_length=120)
    hire_date: Optional[date] = None
    is_active: Optional[bool] = None


class TeacherOut(TeacherBase):
    """Teacher API response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    course_count: int = 0
