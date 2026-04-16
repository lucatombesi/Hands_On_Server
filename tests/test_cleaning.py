"""Tests for cleaning endpoint (Phase 2 stub)."""


def test_clean_returns_501(client, uploaded_dataset_id):
    """Cleaning endpoint should return 501 Not Implemented."""
    resp = client.post(f"/api/datasets/{uploaded_dataset_id}/clean")
    assert resp.status_code == 501
    body = resp.json()
    assert body["success"] is False
    assert "Fase 2" in body["error"]
