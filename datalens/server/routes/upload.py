"""Routes for uploading and managing datasets."""

import logging

from fastapi import APIRouter, Depends, UploadFile

from datalens.engine.dataset_manager import DatasetManager
from datalens.server.dependencies import get_manager
from datalens.server.models.responses import ApiResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/upload", response_model=ApiResponse)
async def upload_dataset(
    file: UploadFile,
    manager: DatasetManager = Depends(get_manager),
):
    """Upload a CSV file to the tables directory."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        return ApiResponse(success=False, error="Sono accettati solo file CSV (.csv)")

    content = await file.read()
    if not content:
        return ApiResponse(success=False, error="Il file è vuoto")

    entry = manager.ingest(file.filename, content)
    logger.info("Uploaded dataset: %s -> %s", file.filename, entry.id)
    return ApiResponse(success=True, data=entry.to_metadata())


@router.get("", response_model=ApiResponse)
async def list_datasets(manager: DatasetManager = Depends(get_manager)):
    """List all available datasets."""
    entries = manager.list_all()
    return ApiResponse(success=True, data=[e.to_metadata() for e in entries])


@router.get("/{dataset_id}", response_model=ApiResponse)
async def get_dataset(dataset_id: str, manager: DatasetManager = Depends(get_manager)):
    """Get metadata for a specific dataset."""
    entry = manager.get_entry(dataset_id)
    return ApiResponse(success=True, data=entry.to_metadata())


@router.delete("/{dataset_id}", response_model=ApiResponse)
async def delete_dataset(dataset_id: str, manager: DatasetManager = Depends(get_manager)):
    """Delete a dataset from the tables directory."""
    manager.delete(dataset_id)
    return ApiResponse(success=True, data={"message": f"Dataset '{dataset_id}' eliminato"})
