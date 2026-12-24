"""Functional and governance tests for CMO planning, content, calendar, tasks, and CXO exchanges."""
import httpx
import pytest
from fastapi.testclient import TestClient

from evidence_rag.api import config as api_config
from evidence_rag.api import dependencies
from evidence_rag.api.app import create_app
from evidence_rag.api.artha_client import ArthaClient
from evidence_rag.api.cmo_ops_store import CMOOpsStore
from evidence_rag.api.ecosystem_clients import CXOReceiverClient
from evidence_rag.record_store import RecordStore
from evidence_rag.workflow import DecisionWorkflow

AUTH_HEADERS = {"Authorization": "Bearer mock-rs256-test-token"}


@pytest.fixture(autouse=True)
def _enable_legacy_mock_auth(monkeypatch):
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", False)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", False)


def _build_isolated_ops_client(tmp_path, *, artha_live: bool = False):
    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "wf_records"))
    wf.ensure_index()
    ops_store = CMOOpsStore(data_dir=tmp_path / "ops_records")

    if artha_live:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v1/ledger/summary":
                return httpx.Response(200, json={"success": True, "data": {"netIncome": "50000.00", "isBalanced": True}})
            if request.url.path == "/api/v1/expenses":
                return httpx.Response(200, json={"success": True, "data": [{"vendor": "LinkedIn Ads", "amount": "15000.00"}]})
            return httpx.Response(200, json={"success": True, "data": {}})

        artha = ArthaClient(
            artha_url="http://artha.local:5000",
            http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
    else:
        artha = ArthaClient(artha_url="")

    app = create_app()
    app.dependency_overrides[dependencies.get_workflow] = lambda: wf
    app.dependency_overrides[dependencies.get_ops_store] = lambda: ops_store
    app.dependency_overrides[dependencies.get_artha_client] = lambda: artha
    return app


def test_cmo_ops_endpoints_require_bearer_auth(tmp_path) -> None:
    app = _build_isolated_ops_client(tmp_path)
    try:
        client = TestClient(app)
        for path in ("/api/v1/planning/campaigns", "/api/v1/content/briefs", "/api/v1/calendar/entries", "/api/v1/tasks", "/api/v1/cxo/exchanges"):
            assert client.get(path).status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_campaign_planning_content_brief_calendar_and_tasks_lifecycle(tmp_path) -> None:
    app = _build_isolated_ops_client(tmp_path)
    try:
        client = TestClient(app)

        # Invalid date ordering rejected with 400
        bad_dates = client.post(
            "/api/v1/planning/campaigns",
            headers=AUTH_HEADERS,
            json={
                "title": "Bad Date Plan",
                "objective": "Drive enterprise SQLs via LinkedIn",
                "channels": ["Paid Social (LinkedIn Ads)"],
                "planned_budget": 15000.0,
                "start_date": "2026-12-31",
                "end_date": "2026-10-01",
            },
        )
        assert bad_dates.status_code == 400

        # 1. Campaign Plan grounded via existing RAG kernel
        plan_resp = client.post(
            "/api/v1/planning/campaigns",
            headers=AUTH_HEADERS,
            json={
                "title": "Q4 Enterprise LinkedIn & Search Plan",
                "objective": "Increase sales-qualified enterprise leads using approved Q4 channels.",
                "target_icp": "VP Engineering and CTOs at mid-market SaaS firms",
                "channels": ["Paid Social (LinkedIn Ads)", "Paid Search (Google Ads)"],
                "planned_budget": 20000.0,
                "start_date": "2026-10-01",
                "end_date": "2026-12-31",
                "kpis": ["SQLs >= 120", "CAC <= $35"],
            },
        )
        assert plan_resp.status_code == 201
        plan = plan_resp.json()
        plan_id = plan["plan_id"]
        assert plan_id.startswith("PLN-CMO-")
        assert plan["requires_human_approval"] is True
        assert plan["external_publishing_enabled"] is False
        assert len(plan["evidence_ids"]["document_ids"]) >= 1
        assert len(plan["assumptions"]) >= 1
        assert len(plan["unknowns"]) >= 1
        assert plan_resp.headers["X-Trace-Id"] == plan["trace_id"]

        assert client.get(f"/api/v1/planning/campaigns/{plan_id}", headers=AUTH_HEADERS).status_code == 200

        # 2. Content Brief / Draft held strictly at DRAFT_AWAITING_APPROVAL
        brief_resp = client.post(
            "/api/v1/content/briefs",
            headers=AUTH_HEADERS,
            json={
                "campaign_plan_id": plan_id,
                "title": "GDPR Compliant Enterprise Security Whitepaper",
                "channel": "Paid Social (LinkedIn Ads)",
                "format_type": "social_post",
                "target_audience": "CTOs and CISOs",
                "key_message": "Certified privacy and GDPR compliance across enterprise workflows.",
                "cta": "Download Report",
            },
        )
        assert brief_resp.status_code == 201
        brief = brief_resp.json()
        brief_id = brief["brief_id"]
        assert brief["status"] == "DRAFT_AWAITING_APPROVAL"
        assert brief["requires_legal_review"] is True
        assert brief["approval_gate"] == "BRAND_LEGAL_GATE"
        assert brief["external_publishing_enabled"] is False

        # Missing campaign plan ref returns 404
        assert client.post(
            "/api/v1/content/briefs",
            headers=AUTH_HEADERS,
            json={
                "campaign_plan_id": "PLN-NONEXISTENT",
                "title": "Orphan Brief",
                "channel": "email",
                "target_audience": "CTOs",
                "key_message": "Short test message",
            },
        ).status_code == 404

        # 3. Channel Calendar entries sorted & filtered cleanly
        cal_resp = client.post(
            "/api/v1/calendar/entries",
            headers=AUTH_HEADERS,
            json={
                "campaign_plan_id": plan_id,
                "brief_id": brief_id,
                "channel": "Paid Social (LinkedIn Ads)",
                "title": "LinkedIn Launch Drop 1",
                "scheduled_date": "2026-10-15",
                "owner": "Rupam Patne",
                "dependencies": [brief_id],
            },
        )
        assert cal_resp.status_code == 201
        assert cal_resp.json()["status"] == "PLANNED_AWAITING_APPROVAL"
        assert cal_resp.json()["external_publishing_enabled"] is False
        cal_list = client.get("/api/v1/calendar/entries?channel=Paid Social (LinkedIn Ads)", headers=AUTH_HEADERS).json()
        assert len(cal_list) == 1

        # 4. Internal Tasks creation & traceable status update
        task_resp = client.post(
            "/api/v1/tasks",
            headers=AUTH_HEADERS,
            json={
                "title": "Complete Legal Sign-Off on Whitepaper",
                "description": "Obtain CLO sign-off prior to BRAND_LEGAL_GATE scheduling.",
                "owner": "Pratik Bhuwad",
                "department": "Legal",
                "priority": "HIGH",
                "due_date": "2026-10-10",
                "dependencies": [brief_id],
                "related_plan_id": plan_id,
            },
        )
        assert task_resp.status_code == 201
        task_id = task_resp.json()["task_id"]
        assert task_resp.json()["status"] == "OPEN"

        upd = client.patch(
            f"/api/v1/tasks/{task_id}/status",
            headers=AUTH_HEADERS,
            json={"status": "COMPLETED", "notes": "Signed off cleanly in review."},
        )
        assert upd.status_code == 200
        assert upd.json()["status"] == "COMPLETED"
        assert len(upd.json()["history"]) == 2
        assert client.get(f"/api/v1/tasks/{task_id}", headers=AUTH_HEADERS).status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_cross_cxo_exchange_honesty_artha_routing_and_idempotency(tmp_path) -> None:
    # 1. Offline ARTHA & External CXO services fail closed with BLOCKED (never simulated)
    app_offline = _build_isolated_ops_client(tmp_path / "offline", artha_live=False)
    try:
        client = TestClient(app_offline)

        cfo_blocked = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={
                "destination": "CFO_ARTHA",
                "subject": "Q4 Marketing Budget Check",
                "purpose": "Verify live marketing ledger headroom",
                "evidence_refs": ["DOC-MKT-002"],
                "idempotency_key": "cxo-cfo-001",
            },
        )
        assert cfo_blocked.status_code == 200
        body = cfo_blocked.json()
        assert body["status"] == "BLOCKED"
        assert body["error"]["error_code"] == "ARTHA_UNCONNECTED"
        assert body["response_payload"]["live_balance_status"] == "UNKNOWN"
        assert body["contract_version"] == "cmo.cxo_exchange.v1"

        # Duplicate idempotency_key replays original record without re-executing
        replay = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={
                "destination": "CFO_ARTHA",
                "subject": "Q4 Marketing Budget Check",
                "purpose": "Verify live marketing ledger headroom",
                "idempotency_key": "cxo-cfo-001",
            },
        )
        assert replay.status_code == 200
        assert replay.headers.get("X-Idempotent-Replay") == "true"
        assert replay.json()["request_id"] == body["request_id"]

        cto_blocked = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={
                "destination": "CTO",
                "subject": "Product Readiness Check",
                "purpose": "Journey B technical readiness",
            },
        )
        assert cto_blocked.status_code == 200
        assert cto_blocked.json()["status"] == "BLOCKED"
        assert cto_blocked.json()["error"]["error_code"] == "CXO_UPSTREAM_NOT_CONNECTED"

        exchanges = client.get("/api/v1/cxo/exchanges?destination=CTO", headers=AUTH_HEADERS).json()
        assert len(exchanges) == 1
    finally:
        app_offline.dependency_overrides.clear()

    # 2. Live Read-Only ARTHA routes CFO_ARTHA as ROUTED_READ_ONLY
    app_live = _build_isolated_ops_client(tmp_path / "live", artha_live=True)
    try:
        client_live = TestClient(app_live)
        cfo_live = client_live.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={
                "destination": "CFO_ARTHA",
                "subject": "Q4 Financial Check",
                "purpose": "Read-only economics check",
            },
        )
        assert cfo_live.status_code == 200
        assert cfo_live.json()["status"] == "ROUTED_READ_ONLY"
        assert cfo_live.json()["response_payload"]["live_balance_status"] == "LIVE"
        assert cfo_live.json()["response_payload"]["read_only"] is True
    finally:
        app_live.dependency_overrides.clear()


def test_configured_cxo_receiver_dispatch_and_timeout_fail_closed(tmp_path) -> None:
    """When CXO endpoints are supplied, CTO/CLO route with trace headers; timeouts fail closed cleanly."""
    import json
    captured = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        captured.append((str(request.url), dict(request.headers), body))
        if str(request.url).startswith("https://cto.example/receive"):
            return httpx.Response(200, json={"acknowledged": True, "ticket": "CTO-101"})
        if str(request.url).startswith("https://clo.example/receive"):
            raise httpx.ReadTimeout("simulated CLO timeout")
        return httpx.Response(503, json={"detail": "down"})

    cxo_client = CXOReceiverClient(
        endpoints={
            "CTO": "https://cto.example/receive",
            "CLO": "https://clo.example/receive",
            "COO": "https://coo.example/receive",
        },
        api_key="cxo-shared-key",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    app = _build_isolated_ops_client(tmp_path)
    app.dependency_overrides[dependencies.get_cxo_client] = lambda: cxo_client
    try:
        client = TestClient(app)

        ok_cto = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={
                "destination": "CTO",
                "subject": "Architecture Sign-off",
                "purpose": "Step 4 CTO integration check",
                "evidence_refs": ["DOC-MKT-001"],
                "idempotency_key": "cxo-cto-001",
            },
        )
        assert ok_cto.status_code == 200
        assert ok_cto.json()["status"] == "ROUTED"
        assert ok_cto.json()["response_payload"]["upstream_data"]["ticket"] == "CTO-101"
        assert len(captured) == 1
        assert captured[0][1]["x-cxo-api-key"] == "cxo-shared-key"
        assert captured[0][2]["contract_version"] == "cmo.cxo_exchange.v1"

        # Configured CLO timing out fails closed with TIMEOUT (not 500)
        clo_to = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={"destination": "CLO", "subject": "Legal Gate", "purpose": "Timeout test"},
        )
        assert clo_to.status_code == 200
        assert clo_to.json()["status"] == "TIMEOUT"
        assert clo_to.json()["error"]["error_code"] == "TIMEOUT"

        # Configured COO returning 503 fails closed with FAILED
        coo_err = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={"destination": "COO", "subject": "Ops Check", "purpose": "503 test"},
        )
        assert coo_err.status_code == 200
        assert coo_err.json()["status"] == "FAILED"
        assert coo_err.json()["error"]["error_code"] == "HTTP_503"

        # Unconfigured CHRO_SAMPADA remains honestly BLOCKED
        chro_blk = client.post(
            "/api/v1/cxo/exchange",
            headers=AUTH_HEADERS,
            json={"destination": "CHRO_SAMPADA", "subject": "Team Check", "purpose": "Unconfigured test"},
        )
        assert chro_blk.status_code == 200
        assert chro_blk.json()["status"] == "BLOCKED"
        assert chro_blk.json()["error"]["error_code"] == "CXO_UPSTREAM_NOT_CONNECTED"
    finally:
        app.dependency_overrides.clear()
