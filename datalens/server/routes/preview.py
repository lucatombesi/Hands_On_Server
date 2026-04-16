"""Routes for paginated data preview."""

import math

from fastapi import APIRouter, Depends, Query

from datalens.engine.dataset_manager import DatasetManager
from datalens.server.dependencies import get_manager
from datalens.server.models.responses import ApiResponse, PaginationInfo

router = APIRouter()


def _sanitize_dataframe_rows(df) -> list[dict]:
    """Convert a DataFrame slice to a list of dicts, replacing NaN with None."""
    df = df.where(df.notna(), None)
    rows = df.to_dict(orient="records")
    # Ensure all values are JSON-serializable
    for row in rows:
        for key, value in row.items():
            if hasattr(value, "isoformat"):
                row[key] = value.isoformat()
    return rows


@router.get("/{dataset_id}/preview", response_model=ApiResponse)
async def preview_dataset(
    dataset_id: str,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=500),
    manager: DatasetManager = Depends(get_manager),
):
    """Return a paginated preview of the dataset."""
    df = manager.get_dataframe(dataset_id)
    total_rows = len(df)
    total_pages = max(1, math.ceil(total_rows / size))

    start = (page - 1) * size
    end = start + size
    page_df = df.iloc[start:end]

    return ApiResponse(
        success=True,
        data={
            "pagination": PaginationInfo(
                page=page,
                page_size=size,
                total_rows=total_rows,
                total_pages=total_pages,
            ).model_dump(),
            "columns": list(df.columns),
            "rows": _sanitize_dataframe_rows(page_df),
        },
    )
