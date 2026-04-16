"""Pydantic request models for API endpoints."""

from typing import Literal

from pydantic import BaseModel, Field


class FilterCondition(BaseModel):
    """A single filter condition applied to a column."""

    column: str
    operator: Literal[
        "eq", "ne", "gt", "gte", "lt", "lte",
        "contains", "not_contains", "is_null", "not_null",
    ]
    value: str | int | float | bool | None = None


class FilterRequest(BaseModel):
    """Request body for filtering dataset rows."""

    conditions: list[FilterCondition] = Field(..., min_length=1, max_length=20)
    logic: Literal["and", "or"] = "and"
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=500)


class SortColumn(BaseModel):
    """A column to sort by with direction."""

    name: str
    ascending: bool = True


class SortRequest(BaseModel):
    """Request body for sorting dataset rows."""

    columns: list[SortColumn] = Field(..., min_length=1, max_length=10)
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=500)
