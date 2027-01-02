"""Regression tests for citation timestamp and freshness fields."""
from datetime import datetime
import pytest
from fastapi.testclient import TestClient

from evidence_rag.api.app import app
from evidence_rag.api.dependencies import verify_tantra_token


@pytest.fixture()
def dev_client(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("API_AUTH_ENABLED", "false")
    app.dependency_overrides[verify_tantra_token] = lambda: "test-token"
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_citations_include_timestamp_and_freshness(dev_client):
    resp = dev_client.post(
        "/api/v1/query",
        json={"query": "What is our LinkedIn advertising budget cap and policy?"},
        headers={"Authorization": "Bearer test-token"},
    )
    assert resp.status_code == 200
    data = resp.json()
    citations = data.get("citations", [])
    assert len(citations) > 0, "Expected at least one citation for supported query"
    for cit in citations:
        assert "timestamp" in cit and cit["timestamp"], "Citation missing timestamp"
        datetime.fromisoformat(cit["timestamp"])
        assert "freshness" in cit and cit["freshness"], "Citation missing freshness"
