"""Cleaning routes — stub for Phase 2."""

from fastapi import APIRouter

from datalens.server.models.responses import ApiResponse

router = APIRouter()


@router.post("/{dataset_id}/clean", response_model=ApiResponse, status_code=501)
async def clean_dataset(dataset_id: str):
    """Data cleaning operations (Phase 2 — not yet implemented)."""
    return ApiResponse(
        success=False,
        error="Le operazioni di cleaning saranno disponibili nella Fase 2",
    )
