"""Shared FastAPI dependencies."""

from datalens.engine.dataset_manager import DatasetManager

# Sentinel dependency — replaced at app startup via dependency_overrides
def get_manager() -> DatasetManager:
    """Return the DatasetManager singleton. Overridden in create_app()."""
    raise RuntimeError("DatasetManager dependency not configured")
