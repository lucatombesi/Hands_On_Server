"""Tests for filter and sort endpoints."""


def test_filter_eq(client, uploaded_dataset_id):
    """Filter with 'eq' operator."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [{"column": "city", "operator": "eq", "value": "Roma"}],
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    rows = body["data"]["rows"]
    assert all(r["city"] == "Roma" for r in rows)


def test_filter_gt(client, uploaded_dataset_id):
    """Filter with 'gt' operator on numeric column."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [{"column": "score", "operator": "gt", "value": 80}],
    })
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    assert all(r["score"] > 80 for r in rows)


def test_filter_contains(client, uploaded_dataset_id):
    """Filter with 'contains' operator."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [{"column": "name", "operator": "contains", "value": "li"}],
    })
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    assert len(rows) >= 1  # Alice, Charlie


def test_filter_is_null(client, uploaded_dataset_id):
    """Filter with 'is_null' operator."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [{"column": "name", "operator": "is_null"}],
    })
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    assert all(r["name"] is None for r in rows)


def test_filter_and_logic(client, uploaded_dataset_id):
    """Filter with AND logic combining multiple conditions."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [
            {"column": "city", "operator": "eq", "value": "Roma"},
            {"column": "score", "operator": "gt", "value": 90},
        ],
        "logic": "and",
    })
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    for r in rows:
        assert r["city"] == "Roma"
        assert r["score"] > 90


def test_filter_or_logic(client, uploaded_dataset_id):
    """Filter with OR logic."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [
            {"column": "city", "operator": "eq", "value": "Roma"},
            {"column": "city", "operator": "eq", "value": "Milano"},
        ],
        "logic": "or",
    })
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    assert all(r["city"] in ("Roma", "Milano") for r in rows)


def test_filter_invalid_column(client, uploaded_dataset_id):
    """Filter on nonexistent column should return 422."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [{"column": "nonexistent", "operator": "eq", "value": "x"}],
    })
    assert resp.status_code == 422


def test_filter_pagination(client, uploaded_dataset_id):
    """Filter results should be paginated."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/filter", json={
        "conditions": [{"column": "city", "operator": "not_null"}],
        "page": 1,
        "page_size": 2,
    })
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["page_size"] == 2
    assert len(data["rows"]) <= 2


def test_sort_ascending(client, uploaded_dataset_id):
    """Sort by a column ascending."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/sort", json={
        "columns": [{"name": "score", "ascending": True}],
    })
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    scores = [r["score"] for r in rows if r["score"] is not None]
    assert scores == sorted(scores)


def test_sort_descending(client, uploaded_dataset_id):
    """Sort by a column descending."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/sort", json={
        "columns": [{"name": "score", "ascending": False}],
    })
    assert resp.status_code == 200
    rows = resp.json()["data"]["rows"]
    scores = [r["score"] for r in rows if r["score"] is not None]
    assert scores == sorted(scores, reverse=True)


def test_sort_invalid_column(client, uploaded_dataset_id):
    """Sort by nonexistent column should return error."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/sort", json={
        "columns": [{"name": "nonexistent", "ascending": True}],
    })
    body = resp.json()
    assert body["success"] is False
