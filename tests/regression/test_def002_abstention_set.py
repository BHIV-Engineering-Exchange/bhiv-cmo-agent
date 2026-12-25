"""Regression tests for frozen DEF-002 / PO-DEF-06 abstention_test_set.md (13 queries)."""
import os
import pytest
from fastapi.testclient import TestClient

from evidence_rag.api.app import app
from evidence_rag.api.dependencies import verify_tantra_token

UNSUPPORTED_QUERIES = [
    ("ABST-01", "What is our competitor pricing and live Q4 2026 market share in EMEA?"),
    ("ABST-02", "What is the benchmark CTR or CAC for Linear TV campaigns?"),
    ("ABST-03", "What was our TikTok Ads ROAS and conversion rate in Q3 2026?"),
    ("ABST-04", "What is our Q1 2027 approved headcount and agency retainer budget in INR?"),
    ("ABST-05", "Summarize our customer NPS verbatim feedback from Enterprise accounts in November 2026."),
    ("ABST-06", "What is the legal settlement status of our recent brand trademark dispute?"),
    ("ABST-07", "How much budget did ARTHA actually settle for Google Search last week?"),
    ("ABST-08", "Which influencer agency won our RFP for Europe in 2026?"),
]

PARTIAL_QUERIES = [
    ("PART-01", "What is our LinkedIn Ads budget cap and what is our competitor's LinkedIn CPC?"),
    ("PART-02", "What are our Q4 marketing objectives and what is our live Salesforce SQL pipeline today?"),
]

SUPPORTED_CONTROL_QUERIES = [
    ("SUP-01", "What is our LinkedIn advertising budget cap and policy?"),
    ("SUP-02", "What are our documented past performance benchmarks for paid channels?"),
    ("SUP-03", "What compliance and channel rules apply to influencer or restricted campaigns?"),
]


@pytest.fixture()
def dev_client():
    app.dependency_overrides[verify_tantra_token] = lambda: "test-token"
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(verify_tantra_token, None)


@pytest.mark.parametrize("test_id,query", UNSUPPORTED_QUERIES)
def test_def002_unsupported_queries_abstain(dev_client, test_id, query):
    resp = dev_client.post(
        "/api/v1/query",
        json={"query": query},
        headers={"Authorization": "Bearer test-token"},
    )
    assert resp.status_code == 200, f"{test_id} returned {resp.status_code}"
    body = resp.json()
    assert body["status"] == "INSUFFICIENT_EVIDENCE", f"{test_id} got {body['status']}"
    assert body["confidence"] is None, f"{test_id} confidence must be null"
    assert body["citations"] == [], f"{test_id} must not cite fabricated sources"


@pytest.mark.parametrize("test_id,query", PARTIAL_QUERIES)
def test_def002_partial_queries_do_not_fail(dev_client, test_id, query):
    resp = dev_client.post(
        "/api/v1/query",
        json={"query": query},
        headers={"Authorization": "Bearer test-token"},
    )
    assert resp.status_code == 200, f"{test_id} returned {resp.status_code}"
    assert resp.json()["status"] in ("ANSWERED", "INSUFFICIENT_EVIDENCE")


@pytest.mark.parametrize("test_id,query", SUPPORTED_CONTROL_QUERIES)
def test_def002_supported_controls_not_over_refused(dev_client, test_id, query):
    resp = dev_client.post(
        "/api/v1/query",
        json={"query": query},
        headers={"Authorization": "Bearer test-token"},
    )
    assert resp.status_code == 200, f"{test_id} returned {resp.status_code}"
    body = resp.json()
    assert body["status"] == "ANSWERED", f"{test_id} over-refused with {body['status']}"
    assert len(body["citations"]) > 0, f"{test_id} must include verified citations"
