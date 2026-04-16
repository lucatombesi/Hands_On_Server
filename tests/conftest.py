"""Shared test fixtures for DataLens."""

import shutil
import tempfile
from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from datalens.server.app import create_app


@pytest.fixture()
def tables_dir(tmp_path):
    """Create a temporary tables directory with a sample CSV."""
    tables = tmp_path / "tables"
    tables.mkdir()

    # Create a small sample CSV
    df = pd.DataFrame({
        "name": ["Alice", "Bob", "Charlie", None, "Eve"],
        "age": [30, 25, 40, 35, None],
        "score": [88.5, None, 95.0, 72.3, 60.1],
        "city": ["Roma", "Milano", "Roma", "Napoli", "Milano"],
    })
    df.to_csv(tables / "test_data.csv", index=False)
    return tables


@pytest.fixture()
def app(tables_dir):
    """Create a FastAPI test app with a temporary tables directory."""
    return create_app(tables_dir=tables_dir)


@pytest.fixture()
def client(app):
    """Create a test client."""
    return TestClient(app)


@pytest.fixture()
def sample_csv_bytes() -> bytes:
    """Generate sample CSV content as bytes."""
    df = pd.DataFrame({
        "name": ["Alice", "Bob", "Charlie"],
        "age": [30, 25, 40],
        "score": [88.5, 92.0, 95.0],
    })
    buf = BytesIO()
    df.to_csv(buf, index=False)
    return buf.getvalue()


@pytest.fixture()
def uploaded_dataset_id(client) -> str:
    """Upload a sample CSV and return its dataset ID."""
    # The test_data.csv is auto-loaded from tables_dir
    resp = client.get("/api/datasets")
    data = resp.json()["data"]
    assert len(data) > 0
    return data[0]["id"]
