"""Routes for descriptive statistics and analysis."""

from fastapi import APIRouter, Depends, Query

from datalens.engine.analyzer import (
    descriptive_stats,
    missing_values_report,
    value_counts_for_column,
)
from datalens.engine.dataset_manager import DatasetManager
from datalens.server.dependencies import get_manager
from datalens.server.models.responses import ApiResponse

router = APIRouter()


@router.get("/{dataset_id}/stats", response_model=ApiResponse)
async def get_stats(
    dataset_id: str,
    manager: DatasetManager = Depends(get_manager),
):
    """Return descriptive statistics for all columns."""
    df = manager.get_dataframe(dataset_id)
    stats = descriptive_stats(df)
    return ApiResponse(success=True, data=stats)


@router.get("/{dataset_id}/missing", response_model=ApiResponse)
async def get_missing(
    dataset_id: str,
    manager: DatasetManager = Depends(get_manager),
):
    """Return a missing values report for all columns."""
    df = manager.get_dataframe(dataset_id)
    report = missing_values_report(df)
    return ApiResponse(success=True, data=report)


@router.get("/{dataset_id}/value-counts/{column}", response_model=ApiResponse)
async def get_value_counts(
    dataset_id: str,
    column: str,
    top_n: int = Query(50, ge=1, le=1000),
    manager: DatasetManager = Depends(get_manager),
):
    """Return value counts for a specific column."""
    df = manager.get_dataframe(dataset_id)
    result = value_counts_for_column(df, column, top_n=top_n)
    return ApiResponse(success=True, data=result)
