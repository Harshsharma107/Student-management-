"""Authentication and user schemas."""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    """Credentials payload for JWT login."""

    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=4, max_length=128)


class UserOut(BaseModel):
    """Public user representation (never exposes hashed_password)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT token response with authenticated user profile."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut


class UserCreate(BaseModel):
    """Payload to create an admin/staff/teacher user account."""

    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["admin", "staff", "teacher"] = "staff"


class UserUpdate(BaseModel):
    """Payload to update user role or activation status."""

    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    role: Optional[Literal["admin", "staff", "teacher"]] = None
    is_active: Optional[bool] = None
