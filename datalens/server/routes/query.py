"""Routes for filtering and sorting dataset rows."""

import math

import pandas as pd
from fastapi import APIRouter, Depends

from datalens.engine.dataset_manager import DatasetManager
from datalens.server.dependencies import get_manager
from datalens.server.models.requests import FilterCondition, FilterRequest, SortRequest
from datalens.server.models.responses import ApiResponse, PaginationInfo
from datalens.server.routes.preview import _sanitize_dataframe_rows

router = APIRouter()


# Operator dispatch table: each returns a boolean Series
OPERATORS: dict[str, callable] = {
    "eq": lambda s, v: s == v,
    "ne": lambda s, v: s != v,
    "gt": lambda s, v: s > v,
    "gte": lambda s, v: s >= v,
    "lt": lambda s, v: s < v,
    "lte": lambda s, v: s <= v,
    "contains": lambda s, v: s.astype(str).str.contains(str(v), case=False, na=False),
    "not_contains": lambda s, v: ~s.astype(str).str.contains(str(v), case=False, na=False),
    "is_null": lambda s, v: s.isna(),
    "not_null": lambda s, v: s.notna(),
}


def _coerce_value(series: pd.Series, value):
    """Attempt to coerce the filter value to match the column dtype."""
    if value is None:
        return value
    if pd.api.types.is_numeric_dtype(series):
        try:
            return float(value)
        except (TypeError, ValueError):
            raise ValueError(
                f"Impossibile convertire '{value}' in numero per la colonna '{series.name}'"
            )
    return value


def _apply_condition(df: pd.DataFrame, condition: FilterCondition) -> pd.Series:
    """Apply a single filter condition and return a boolean mask."""
    if condition.column not in df.columns:
        raise ValueError(f"Colonna '{condition.column}' non trovata nel dataset")

    series = df[condition.column]
    op_func = OPERATORS[condition.operator]

    if condition.operator in ("is_null", "not_null"):
        return op_func(series, None)

    coerced_value = _coerce_value(series, condition.value)
    return op_func(series, coerced_value)


def _paginate(df: pd.DataFrame, page: int, page_size: int) -> dict:
    """Paginate a DataFrame and return response data."""
    total_rows = len(df)
    total_pages = max(1, math.ceil(total_rows / page_size))

    start = (page - 1) * page_size
    end = start + page_size
    page_df = df.iloc[start:end]

    return {
        "pagination": PaginationInfo(
            page=page,
            page_size=page_size,
            total_rows=total_rows,
            total_pages=total_pages,
        ).model_dump(),
        "columns": list(df.columns),
        "rows": _sanitize_dataframe_rows(page_df),
    }


@router.post("/{dataset_id}/filter", response_model=ApiResponse)
async def filter_dataset(
    dataset_id: str,
    body: FilterRequest,
    manager: DatasetManager = Depends(get_manager),
):
    """Filter dataset rows based on conditions."""
    df = manager.get_dataframe(dataset_id)

    masks = [_apply_condition(df, cond) for cond in body.conditions]

    if body.logic == "and":
        combined = masks[0]
        for m in masks[1:]:
            combined = combined & m
    else:
        combined = masks[0]
        for m in masks[1:]:
            combined = combined | m

    filtered_df = df[combined].reset_index(drop=True)
    return ApiResponse(success=True, data=_paginate(filtered_df, body.page, body.page_size))


@router.post("/{dataset_id}/sort", response_model=ApiResponse)
async def sort_dataset(
    dataset_id: str,
    body: SortRequest,
    manager: DatasetManager = Depends(get_manager),
):
    """Sort dataset rows by specified columns."""
    df = manager.get_dataframe(dataset_id)

    for col in body.columns:
        if col.name not in df.columns:
            return ApiResponse(success=False, error=f"Colonna '{col.name}' non trovata nel dataset")

    sorted_df = df.sort_values(
        by=[c.name for c in body.columns],
        ascending=[c.ascending for c in body.columns],
    ).reset_index(drop=True)

    return ApiResponse(success=True, data=_paginate(sorted_df, body.page, body.page_size))
