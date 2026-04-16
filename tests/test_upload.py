"""Tests for dataset upload, list, metadata, and delete endpoints."""

from io import BytesIO


def test_list_datasets_includes_defaults(client):
    """Default CSV from tables_dir should be auto-registered."""
    resp = client.get("/api/datasets")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert len(body["data"]) >= 1
    assert body["data"][0]["filename"] == "test_data.csv"


def test_upload_valid_csv(client, sample_csv_bytes):
    """Upload a valid CSV file."""
    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("new_data.csv", BytesIO(sample_csv_bytes), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["filename"] == "new_data.csv"
    assert body["data"]["row_count"] == 3
    assert body["data"]["column_count"] == 3


def test_upload_non_csv_rejected(client):
    """Uploading a non-CSV file should fail."""
    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("data.txt", BytesIO(b"hello"), "text/plain")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is False
    assert "CSV" in body["error"]


def test_upload_empty_file(client):
    """Uploading an empty file should fail."""
    resp = client.post(
        "/api/datasets/upload",
        files={"file": ("empty.csv", BytesIO(b""), "text/csv")},
    )
    body = resp.json()
    assert body["success"] is False


def test_get_dataset_metadata(client, uploaded_dataset_id):
    """Get metadata for a specific dataset."""
    resp = client.get(f"/api/datasets/{uploaded_dataset_id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["id"] == uploaded_dataset_id
    assert body["data"]["row_count"] == 5


def test_get_nonexistent_dataset(client):
    """Getting a nonexistent dataset should return 404."""
    resp = client.get("/api/datasets/nonexistent_id")
    assert resp.status_code == 404
    body = resp.json()
    assert body["success"] is False


def test_delete_dataset(client, uploaded_dataset_id):
    """Delete a dataset and verify it's gone."""
    resp = client.delete(f"/api/datasets/{uploaded_dataset_id}")
    assert resp.status_code == 200
    assert resp.json()["success"] is True

    # Verify it's gone
    resp = client.get(f"/api/datasets/{uploaded_dataset_id}")
    assert resp.status_code == 404


def test_delete_nonexistent_dataset(client):
    """Deleting a nonexistent dataset should return 404."""
    resp = client.delete("/api/datasets/nonexistent_id")
    assert resp.status_code == 404
