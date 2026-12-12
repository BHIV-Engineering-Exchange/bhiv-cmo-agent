"""Integrated End-to-End Business Journeys (A, B, C) & Failure-Path Smoke Suite (Convergence Plan Days 2-3)."""
from datetime import datetime, timezone
import json
from typing import Any, Dict, List
from fastapi.testclient import TestClient
import httpx
import pytest

from evidence_rag.api import dependencies
from evidence_rag.api.app import create_app
from evidence_rag.api.artha_client import ArthaClient
from evidence_rag.api.cmo_ops_store import CMOOpsStore
from evidence_rag.api.contract_validator import validate_intelligence_output
from evidence_rag.api.ecosystem_clients import (
    BucketClient,
    InsightFlowClient,
    NiyantranClient,
    VajraClient,
)
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter
from evidence_rag.api.prana_client import PranaClient
from evidence_rag.record_store import RecordStore
from evidence_rag.workflow import DecisionWorkflow

AUTH_HEADERS = {"Authorization": "Bearer mock-rs256-test-token"}


@pytest.fixture(autouse=True)
def _restore_prana_singleton():
    prev = dependencies._prana_client
    yield
    dependencies._prana_client = prev


def _setup_journey_app(tmp_path):
    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "wf_records"))
    wf.ensure_index()
    ops_store = CMOOpsStore(data_dir=tmp_path / "ops_records")
    artha = ArthaClient(artha_url="")
    prana_events: List[Dict[str, Any]] = []

    def prana_handler(request: httpx.Request) -> httpx.Response:
        prana_events.append(json.loads(request.content.decode("utf-8")))
        return httpx.Response(202, json={"accepted": True})

    prana = PranaClient(
        ingest_url="http://163.128.209.18:8103/prana/ingest",
        api_key="prana-test-key",
        http_client=httpx.Client(transport=httpx.MockTransport(prana_handler)),
    )
    app = create_app()
    dependencies._prana_client = prana
    app.dependency_overrides[dependencies.get_workflow] = lambda: wf
    app.dependency_overrides[dependencies.get_ops_store] = lambda: ops_store
    app.dependency_overrides[dependencies.get_artha_client] = lambda: artha
    app.dependency_overrides[dependencies.get_prana_client] = lambda: prana
    return app, prana_events


def test_journey_a_ceo_quarterly_growth_strategy(tmp_path) -> None:
    """Journey A: Strategy query (v1.1.1 validated), unsupported abstention, CXO CFO check, proposal hard-stop."""
    app, prana_events = _setup_journey_app(tmp_path)
    try:
        client = TestClient(app)

        # 1. Grounded strategy query -> v1.1.1 schema valid + chunk char_offsets
        q_ok = client.post(
            "/api/v1/query",
            headers=AUTH_HEADERS,
            json={"query": "What is the primary Q4 marketing objective and maximum campaign budget ceiling?"},
        )
        assert q_ok.status_code == 200
        body_ok = q_ok.json()
        assert body_ok["schema_version"] == "v1.1.1"
        assert body_ok["status"] == "ANSWERED"
        assert validate_intelligence_output(body_ok)["valid"] is True
        assert body_ok["trace_id"].startswith("TRC-QRY-")
        assert all(f["citation"]["char_offset"]["basis"] == "chunk" for f in body_ok["observed_facts"])

        # 2. Unsupported market/competitor query -> INSUFFICIENT_EVIDENCE + confidence=None
        q_abs = client.post(
            "/api/v1/query",
            headers=AUTH_HEADERS,
            json={"query": "What is our competitor pricing in EMEA for Q4?"},
        )
        assert q_abs.status_code == 200
        body_abs = q_abs.json()
        assert body_abs["status"] == "INSUFFICIENT_EVIDENCE"
        assert body_abs["confidence"] is None
        assert validate_intelligence_output(body_abs)["valid"] is True

        # 3. Strategic financial context request to CFO_ARTHA (honestly BLOCKED when offline)
        cfo = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={
                "destination": "CFO_ARTHA",
                "subject": "Quarterly Growth Budget Verification",
                "purpose": "Confirm FY26 Q4 headroom before strategic proposal",
                "evidence_refs": body_ok["evidence_ids"]["document_ids"],
            },
        )
        assert cfo.status_code == 200
        assert cfo.json()["status"] == "BLOCKED"
        assert cfo.json()["response_payload"]["live_balance_status"] == "UNKNOWN"

        # 4. Submit strategic budget proposal -> MUST stop at AWAITING_APPROVAL with approval=None
        prop = client.post(
            "/api/v1/proposals/evaluate",
            headers=AUTH_HEADERS,
            json={
                "proposal_id": "REQ-JRN-A-01",
                "title": "Q4 Enterprise Paid Search Growth Strategy",
                "proposal_text": "Allocate $18,000 for Paid Search (Google Ads) targeting enterprise engineering leads.",
                "requested_budget": 18000.0,
                "channel": "Paid Search (Google Ads)",
            },
        )
        assert prop.status_code == 200
        assert prop.json()["status"] == "AWAITING_APPROVAL"
        assert prop.json()["approval"] is None
        assert any(e["event_type"] == "cmo_execution_started" for e in prana_events)
    finally:
        app.dependency_overrides.clear()


def test_journey_b_product_gtm_programme(tmp_path) -> None:
    """Journey B: Campaign plan, content draft, channel calendar, internal tasks, and cross-CXO requests."""
    app, _ = _setup_journey_app(tmp_path)
    try:
        client = TestClient(app)

        plan = client.post(
            "/api/v1/planning/campaigns",
            headers=AUTH_HEADERS,
            json={
                "title": "AI Governance Suite GTM Programme",
                "objective": "Drive Q4 enterprise demos via Paid Social LinkedIn Ads.",
                "target_icp": "VP Engineering and CTO",
                "channels": ["Paid Social (LinkedIn Ads)"],
                "planned_budget": 15000.0,
                "start_date": "2026-12-08",
                "end_date": "2026-12-31",
                "kpis": ["Demo SQLs >= 40"],
            },
        ).json()
        assert plan["requires_human_approval"] is True
        assert plan["external_publishing_enabled"] is False

        brief = client.post(
            "/api/v1/content/briefs",
            headers=AUTH_HEADERS,
            json={
                "campaign_plan_id": plan["plan_id"],
                "title": "GDPR & Privacy Compliance Launch Note",
                "channel": "Paid Social (LinkedIn Ads)",
                "format_type": "social_post",
                "target_audience": "CTOs",
                "key_message": "Evidence-grounded governance with strict compliance guarantees.",
            },
        ).json()
        assert brief["status"] == "DRAFT_AWAITING_APPROVAL"
        assert brief["requires_legal_review"] is True

        cal = client.post(
            "/api/v1/calendar/entries",
            headers=AUTH_HEADERS,
            json={
                "campaign_plan_id": plan["plan_id"],
                "brief_id": brief["brief_id"],
                "channel": "Paid Social (LinkedIn Ads)",
                "title": "LinkedIn Drop 1",
                "scheduled_date": "2026-12-12",
                "owner": "Rupam Patne",
                "dependencies": [brief["brief_id"]],
            },
        ).json()
        assert cal["status"] == "PLANNED_AWAITING_APPROVAL"

        task = client.post(
            "/api/v1/tasks",
            headers=AUTH_HEADERS,
            json={
                "title": "CLO Sign-off for GTM Launch Note",
                "description": "Review claims prior to scheduling.",
                "owner": "Pratik Bhuwad",
                "department": "CLO",
                "priority": "HIGH",
                "dependencies": [brief["brief_id"]],
                "related_plan_id": plan["plan_id"],
            },
        ).json()
        assert task["status"] == "OPEN"

        for dest in ("CTO", "COO", "CHRO_SAMPADA", "CLO"):
            exch = client.post(
                "/api/v1/cxo/exchange",
                headers=AUTH_HEADERS,
                json={
                    "destination": dest,
                    "subject": f"GTM Readiness Check ({dest})",
                    "purpose": "Journey B cross-CXO dependency check",
                    "payload": {"plan_id": plan["plan_id"]},
                },
            ).json()
            assert exch["status"] == "BLOCKED"
            assert exch["trace_id"].startswith("TRC-CXO-")
            assert exch["audit_record"]["destination"] == dest
    finally:
        app.dependency_overrides.clear()


def test_journey_c_campaign_operations_hard_stop_and_replay_integrity(tmp_path) -> None:
    """Journey C: ARTHA read-only check, proposal evaluate, placeholder reject, approve, duplicate 409, exec 403."""
    app, prana_events = _setup_journey_app(tmp_path)
    try:
        client = TestClient(app)

        # 1. ARTHA read-only & write rejection
        econ = client.get("/api/v1/artha/economics", headers=AUTH_HEADERS)
        assert econ.status_code == 200
        assert econ.json()["read_only"] is True
        artha_write = client.post(
            "/api/v1/artha/write",
            headers=AUTH_HEADERS,
            json={"contract_id": "none", "method": "POST", "upstream_path": "/api/v1/expenses", "payload": {}},
        )
        assert artha_write.status_code == 403

        # 2. Evaluate LinkedIn proposal
        ev = client.post(
            "/api/v1/proposals/evaluate",
            headers=AUTH_HEADERS,
            json={
                "proposal_id": "REQ-JRN-C-01",
                "title": "Q4 LinkedIn Lead Gen",
                "proposal_text": "Allocate $14,000 for Paid Social LinkedIn Ads targeting CTOs.",
                "requested_budget": 14000.0,
                "channel": "Paid Social (LinkedIn Ads)",
            },
        )
        assert ev.status_code == 200
        assert ev.json()["status"] == "AWAITING_APPROVAL"

        # 3. Placeholder reviewer rejected with 422
        bad_rev = client.post(
            "/api/v1/proposals/REQ-JRN-C-01/approve",
            headers=AUTH_HEADERS,
            json={"reviewer_identity": "Prof_Evaluator", "decision_notes": "Invalid placeholder."},
        )
        assert bad_rev.status_code == 422

        # 4. Valid human approval succeeds
        ok_app = client.post(
            "/api/v1/proposals/REQ-JRN-C-01/approve",
            headers=AUTH_HEADERS,
            json={"reviewer_identity": "Pratik Bhuwad - CMO Product Owner", "decision_notes": "Within $15k cap."},
        )
        assert ok_app.status_code == 200
        assert ok_app.json()["status"] == "APPROVED"

        # 5. Duplicate decision triggers 409 Conflict
        dup = client.post(
            "/api/v1/proposals/REQ-JRN-C-01/approve",
            headers=AUTH_HEADERS,
            json={"reviewer_identity": "Pratik Bhuwad - CMO Product Owner", "decision_notes": "Duplicate attempt."},
        )
        assert dup.status_code == 409

        # 6. Execution gate blocks real-world execution with 403 EXECUTION_DISABLED
        exec_blk = client.post(
            "/api/v1/execution/execute",
            headers=AUTH_HEADERS,
            json={"proposal_id": "REQ-JRN-C-01", "action": "PUBLISH_CAMPAIGN"},
        )
        assert exec_blk.status_code == 403
        assert exec_blk.json()["detail"]["error_code"] == "EXECUTION_DISABLED"

        ev_types = [e["event_type"] for e in prana_events]
        assert "approval_granted" in ev_types
        assert "execution_failed" in ev_types
    finally:
        app.dependency_overrides.clear()


def test_integrated_failure_suite_timeouts_unavailable_permissions_and_invalid_input(tmp_path) -> None:
    """Day 3 Integrated Failure Suite: timeouts, HTTP 503/403, unreachable dependencies, invalid input."""

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Simulated upstream read timeout", request=request)

    def error_503_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "Service temporarily unavailable"})

    timeout_client = httpx.Client(transport=httpx.MockTransport(timeout_handler))
    unavailable_client = httpx.Client(transport=httpx.MockTransport(error_503_handler))

    # Timeouts across all shared adapters fail closed without unhandled exceptions
    assert BucketClient(base_url="http://bkt.local", api_key="k", http_client=timeout_client).get_latest_hash()["status"] == "TIMEOUT"
    assert InsightFlowClient(ingest_url="http://ins.local", insight_token="k", http_client=timeout_client).ingest_decision_telemetry(
        event_type="E", decision_id="D", decision="ALLOW", reason="test"
    )["status"] == "TIMEOUT"
    assert VajraClient(base_url="https://vjr.local", secret="k", http_client=timeout_client).check_permission(
        actor="a", action="r", resource="x", trace_id="TRC-T1"
    )["status"] == "TIMEOUT"
    assert NiyantranClient(base_url="https://nyn.local", execution_key="k", http_client=timeout_client).participate(
        proposal_id="P1", action="PUBLISH", contract_id="C1", trace_id="TRC-T2", approved_by="Pratik Bhuwad"
    )["status"] == "TIMEOUT"

    # Unavailable 503 responses return structured HTTP_503 status
    assert BucketClient(base_url="http://bkt.local", api_key="k", http_client=unavailable_client).get_latest_hash()["status"] == "HTTP_503"
    assert MasterDBPersistenceAdapter(
        base_url="http://mdb.local",
        record_store=RecordStore(tmp_path / "mdb_503"),
        http_client=unavailable_client,
    ).check_connection()["status"] == "MASTERDB_UNAVAILABLE"

    # API input validation / missing refs fail cleanly
    app, _ = _setup_journey_app(tmp_path)
    try:
        client = TestClient(app)
        assert client.post("/api/v1/query", headers=AUTH_HEADERS, json={"query": "hi"}).status_code == 422
        assert client.post("/api/v1/query", json={"query": "Valid question?"}).status_code == 401
        assert client.get("/api/v1/planning/campaigns/NONEXISTENT", headers=AUTH_HEADERS).status_code == 404
        assert client.patch(
            "/api/v1/tasks/NONEXISTENT/status",
            headers=AUTH_HEADERS,
            json={"status": "COMPLETED", "notes": "Missing task"},
        ).status_code == 404
    finally:
        app.dependency_overrides.clear()
