"""Shared pagination and response schemas."""

from typing import Generic, List, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class MessageResponse(BaseModel):
    """Standard status message response."""

    message: str


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated collection wrapper."""

    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
