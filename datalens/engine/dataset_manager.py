"""Dataset lifecycle management: load, store, delete, list CSV files from tables/ directory."""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

from datalens.config import settings

logger = logging.getLogger(__name__)

DTYPE_MAP: dict[str, str] = {
    "int64": "integer",
    "int32": "integer",
    "float64": "decimal",
    "float32": "decimal",
    "object": "text",
    "bool": "boolean",
    "datetime64[ns]": "datetime",
    "category": "category",
}


class DatasetNotFoundError(Exception):
    """Raised when a dataset ID does not exist in the registry."""


class DatasetTooLargeError(Exception):
    """Raised when a CSV exceeds the configured row limit."""


class DuplicateDatasetError(Exception):
    """Raised when a dataset with the same ID already exists."""


def _slugify(filename: str) -> str:
    """Convert a filename to a URL-safe slug ID (without extension)."""
    name = Path(filename).stem
    name = name.lower().strip()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"[\s-]+", "_", name)
    return name or "dataset"


def _map_dtype(dtype: str) -> str:
    """Map a pandas dtype string to a human-readable type name."""
    return DTYPE_MAP.get(str(dtype), "text")


def _read_csv(file_path: Path) -> pd.DataFrame:
    """Read a CSV with UTF-8 encoding, falling back to latin-1."""
    try:
        return pd.read_csv(file_path, encoding="utf-8")
    except UnicodeDecodeError:
        logger.warning("UTF-8 decode failed for %s, retrying with latin-1", file_path.name)
        return pd.read_csv(file_path, encoding="latin-1")


@dataclass
class DatasetEntry:
    """Metadata and lazy-loaded DataFrame for a single CSV dataset."""

    id: str
    filename: str
    file_path: Path
    row_count: int
    column_count: int
    columns: list[dict[str, str]]
    size_bytes: int
    created_at: str  # ISO 8601
    _df: Optional[pd.DataFrame] = field(default=None, repr=False)

    def to_metadata(self) -> dict:
        """Return a JSON-serializable metadata dict."""
        return {
            "id": self.id,
            "filename": self.filename,
            "row_count": self.row_count,
            "column_count": self.column_count,
            "columns": self.columns,
            "size_bytes": self.size_bytes,
            "created_at": self.created_at,
        }


class DatasetManager:
    """Manages the lifecycle of CSV datasets stored in the tables/ directory.

    On init, scans the tables directory and registers all existing CSV files.
    DataFrames are loaded lazily on first access.
    """

    def __init__(self, tables_dir: Path | None = None) -> None:
        self._tables_dir = tables_dir or settings.tables_dir
        self._tables_dir.mkdir(parents=True, exist_ok=True)
        self._registry: dict[str, DatasetEntry] = {}
        self.scan_tables()

    def scan_tables(self) -> None:
        """Scan the tables directory and register all CSV files."""
        self._registry.clear()
        for csv_path in sorted(self._tables_dir.glob("*.csv")):
            try:
                self._register_file(csv_path)
            except Exception:
                logger.exception("Failed to register %s, skipping", csv_path.name)

    def _register_file(self, csv_path: Path) -> DatasetEntry:
        """Register a CSV file in the registry by reading its metadata (not the full DataFrame)."""
        slug = _slugify(csv_path.name)

        # Handle duplicate slugs by appending a numeric suffix
        if slug in self._registry:
            counter = 1
            while f"{slug}_{counter}" in self._registry:
                counter += 1
            slug = f"{slug}_{counter}"

        # Read only header + row count without loading all data into memory
        df = _read_csv(csv_path)
        row_count = len(df)

        if row_count > settings.max_rows_in_memory:
            raise DatasetTooLargeError(
                f"{csv_path.name} has {row_count} rows, exceeding limit of {settings.max_rows_in_memory}"
            )

        columns = [
            {"name": col, "dtype": _map_dtype(df[col].dtype)}
            for col in df.columns
        ]

        stat = csv_path.stat()
        entry = DatasetEntry(
            id=slug,
            filename=csv_path.name,
            file_path=csv_path,
            row_count=row_count,
            column_count=len(df.columns),
            columns=columns,
            size_bytes=stat.st_size,
            created_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            _df=df,
        )
        self._registry[slug] = entry
        logger.info("Registered dataset: %s (%s, %d rows)", slug, csv_path.name, row_count)
        return entry

    def ingest(self, filename: str, content: bytes) -> DatasetEntry:
        """Save uploaded CSV content to tables/ and register it."""
        safe_name = self._safe_filename(filename)
        dest = self._tables_dir / safe_name

        dest.write_bytes(content)
        logger.info("Saved uploaded file: %s", dest)

        try:
            return self._register_file(dest)
        except Exception:
            dest.unlink(missing_ok=True)
            raise

    def _safe_filename(self, filename: str) -> str:
        """Sanitize filename and resolve collisions with numeric suffix."""
        name = re.sub(r"[^\w\s.\-]", "", filename).strip()
        if not name.lower().endswith(".csv"):
            name += ".csv"

        stem = Path(name).stem
        ext = Path(name).suffix
        candidate = name
        counter = 1

        while (self._tables_dir / candidate).exists():
            candidate = f"{stem}_{counter}{ext}"
            counter += 1

        return candidate

    def get_entry(self, dataset_id: str) -> DatasetEntry:
        """Get dataset metadata by ID."""
        if dataset_id not in self._registry:
            raise DatasetNotFoundError(f"Dataset '{dataset_id}' not found")
        return self._registry[dataset_id]

    def get_dataframe(self, dataset_id: str) -> pd.DataFrame:
        """Get the DataFrame for a dataset, loading it lazily if needed."""
        entry = self.get_entry(dataset_id)
        if entry._df is None:
            entry._df = _read_csv(entry.file_path)
        return entry._df

    def list_all(self) -> list[DatasetEntry]:
        """Return all registered datasets."""
        return list(self._registry.values())

    def delete(self, dataset_id: str) -> None:
        """Delete a dataset: remove the file and unregister it."""
        entry = self.get_entry(dataset_id)
        entry.file_path.unlink(missing_ok=True)
        del self._registry[dataset_id]
        logger.info("Deleted dataset: %s (%s)", dataset_id, entry.filename)
