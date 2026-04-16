"""Pydantic response models for API endpoints."""

from typing import Any, Optional

from pydantic import BaseModel


class ApiResponse(BaseModel):
    """Universal API response envelope."""

    success: bool
    data: Any = None
    error: Optional[str] = None


class PaginationInfo(BaseModel):
    """Pagination metadata for paginated responses."""

    page: int
    page_size: int
    total_rows: int
    total_pages: int
