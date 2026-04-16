"""Tests for analysis endpoints: stats, missing, value-counts."""


def test_descriptive_stats(client, uploaded_dataset_id):
    """Stats endpoint should return per-column statistics."""
    resp = client.get(f"/api/datasets/{uploaded_dataset_id}/stats")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    stats = body["data"]
    assert len(stats) == 4  # name, age, score, city

    # Find numeric column stats
    age_stats = next(s for s in stats if s["column"] == "age")
    assert age_stats["type"] == "numeric"
    assert "mean" in age_stats
    assert "std" in age_stats

    # Find categorical column stats
    city_stats = next(s for s in stats if s["column"] == "city")
    assert city_stats["type"] == "categorical"
    assert "unique_count" in city_stats


def test_missing_values_report(client, uploaded_dataset_id):
    """Missing endpoint should report null counts per column."""
    resp = client.get(f"/api/datasets/{uploaded_dataset_id}/missing")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    report = body["data"]
    assert len(report) == 4

    # Our test data has 1 missing name, 1 missing age, 1 missing score
    name_report = next(r for r in report if r["column"] == "name")
    assert name_report["missing_count"] == 1
    assert name_report["total_rows"] == 5


def test_value_counts(client, uploaded_dataset_id):
    """Value counts should list values with counts and percentages."""
    resp = client.get(f"/api/datasets/{uploaded_dataset_id}/value-counts/city")
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert data["column"] == "city"
    assert data["unique_count"] >= 2
    assert len(data["values"]) > 0
    assert "count" in data["values"][0]
    assert "percent" in data["values"][0]


def test_value_counts_nonexistent_column(client, uploaded_dataset_id):
    """Value counts for a nonexistent column should return 422."""
    resp = client.get(f"/api/datasets/{uploaded_dataset_id}/value-counts/nonexistent")
    assert resp.status_code == 422
    body = resp.json()
    assert body["success"] is False
