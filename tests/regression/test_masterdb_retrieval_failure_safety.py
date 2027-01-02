"""Regression tests for Item 2: Retrieval-failure safety (abstain, never stale fallback)."""
import pytest
from fastapi.testclient import TestClient

from evidence_rag.api.app import app
from evidence_rag.api.dependencies import verify_tantra_token
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter


@pytest.fixture()
def dev_client(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("API_AUTH_ENABLED", "false")
    app.dependency_overrides[verify_tantra_token] = lambda: "test-token"
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_masterdb_unavailable_never_uses_stale_fallback(dev_client):
    """When MASTERDB is unavailable, health must not report CONNECTED."""
    resp = dev_client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json().get("masterdb_status") in ("MASTERDB_UNAVAILABLE", "LOCAL_STORE_FALLBACK")


def test_live_masterdb_query_abstains_when_unavailable(dev_client):
    """Live MASTERDB/kosha/ARTHA queries must abstain with INSUFFICIENT_EVIDENCE, never stale fallback."""
    resp = dev_client.post(
        "/api/v1/query",
        json={"query": "How much budget did ARTHA actually settle for Google Search last week?"},
        headers={"Authorization": "Bearer test-token"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "INSUFFICIENT_EVIDENCE"
    assert body["confidence"] is None
    assert body["citations"] == []
