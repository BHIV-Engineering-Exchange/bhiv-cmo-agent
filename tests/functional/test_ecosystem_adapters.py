"""Tests for BHIV Bucket, InsightFlow, VAJRA, and Workflow Executor (Niyantran) adapters."""
import json
from typing import Any, Dict, List, Tuple
from fastapi.testclient import TestClient
import httpx

from evidence_rag.api import config as api_config, dependencies
from evidence_rag.api.app import create_app
from evidence_rag.api.ecosystem_clients import (
    BUCKET_MAX_PAYLOAD_BYTES,
    BucketClient,
    InsightFlowClient,
    NiyantranClient,
    VajraClient,
)
from evidence_rag.record_store import RecordStore
from evidence_rag.workflow import DecisionWorkflow

AUTH_HEADERS = {"Authorization": "Bearer mock-rs256-test-token"}


def test_integrations_status_requires_auth_and_reports_unconfigured_posture(tmp_path) -> None:
    app = create_app()
    client = TestClient(app)
    assert client.get("/api/v1/integrations/status").status_code == 401

    resp = client.get("/api/v1/integrations/status", headers=AUTH_HEADERS)
    assert resp.status_code == 200
    body = resp.json()
    for key in ("tantra", "masterdb", "artha", "prana", "bucket", "insightflow", "vajra", "workflow_executor_niyantran"):
        assert key in body
    assert body["workflow_executor_niyantran"]["execution_enabled"] is False


def test_bucket_insightflow_and_vajra_adapters_and_fail_closed_limits() -> None:
    # 1. Fail closed when required URL / keys missing (Bucket only requires URL while BKT-P1-04 is pending)
    assert BucketClient(base_url="", api_key="").get_latest_hash()["status"] == "BLOCKED_NOT_CONFIGURED"
    assert InsightFlowClient(ingest_url="", insight_token="").ingest_decision_telemetry(
        event_type="EVAL", decision_id="D-1", decision="ALLOW", reason="ok"
    )["status"] == "BLOCKED_NOT_CONFIGURED"
    assert VajraClient(base_url="https://vajra.blackholeinfiverse.com", secret="").check_permission(
        actor="CMO", action="READ", resource="cap-cmo", trace_id="TRC-1"
    )["status"] == "BLOCKED_NOT_CONFIGURED"

    # 2. Mocked contract verification for Bucket, InsightFlow, VAJRA
    calls: List[Tuple[str, str, Dict[str, str], Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8")) if request.content else None
        calls.append((request.method, request.url.path, dict(request.headers), body))
        if request.url.path == "/bucket/latest-hash":
            return httpx.Response(200, json={"last_hash": "abc123", "artifact_count": 846532})
        if request.url.path == "/bucket/artifact":
            for field in (
                "artifact_id",
                "trace_id",
                "timestamp_utc",
                "schema_version",
                "source_module_id",
                "artifact_type",
            ):
                assert body.get(field), f"Missing Bucket required field: {field}"
            assert "hash" not in body and "content_sha256" not in body
            if body.get("parent_hash") == "abc123":
                expected_head = "f" * 64
                return httpx.Response(
                    400,
                    json={
                        "detail": {
                            "error": "ValidationError",
                            "message": f"Artifact validation failed: Invalid parent_hash. Expected: {expected_head}, Got: abc123",
                            "artifact_id": body["artifact_id"],
                        }
                    },
                )
            assert body.get("parent_hash") == "f" * 64
            return httpx.Response(200, json={"stored": True, "artifact_id": body["artifact_id"], "hash": "srv-hash-01"})
        if request.url.path == "/telemetry/ingest":
            assert "X-Insight-Token" in {k.title(): v for k, v in request.headers.items()} or "x-insight-token" in request.headers
            assert "trace_id" not in body  # Per c4f180b: uses decision_id as correlation ID
            return httpx.Response(202, json={"ingested": True})
        if request.url.path in ("/api/v1/permission/check", "/api/vajra/evidence/record", "/api/governance/canonical-digest"):
            return httpx.Response(200, json={"allowed": True, "verified": True})
        return httpx.Response(404, json={"detail": "not found"})

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))

    bucket = BucketClient(base_url="http://163.128.209.18:8012", api_key="bkt-key", http_client=mock_http)
    assert bucket.get_latest_hash(trace_id="TRC-B1")["ok"] is True

    # Keyless mode (URL only, BKT-P1-04 pending) connects without sending empty X-API-Key
    keyless_bucket = BucketClient(base_url="http://163.128.209.18:8012", api_key="", http_client=mock_http)
    assert keyless_bucket.is_configured is True
    assert keyless_bucket.get_latest_hash(trace_id="TRC-B1-KEYLESS")["ok"] is True
    assert "x-api-key" not in {k.lower() for k in calls[-1][2]}
    art = bucket.store_artifact(
        artifact_id="ART-001",
        artifact_type="cmo_evidence",
        trace_id="TRC-B1",
        payload={"summary": "verified"},
    )
    assert art["ok"] is True
    assert art["data"]["hash"] == "srv-hash-01"

    # Enforce 16MB limit before sending HTTP call
    oversize_bucket = BucketClient(base_url="http://163.128.209.18:8012", api_key="bkt-key", http_client=mock_http)
    calls_before_oversize = len(calls)
    huge = oversize_bucket.store_artifact(
        artifact_id="ART-BIG",
        artifact_type="cmo_evidence",
        trace_id="TRC-B2",
        parent_hash="0" * 64,
        payload={"blob": "x" * (BUCKET_MAX_PAYLOAD_BYTES + 128)},
    )
    assert huge["status"] == "PAYLOAD_TOO_LARGE"
    assert len(calls) == calls_before_oversize

    insight = InsightFlowClient(
        ingest_url="http://insightflow.local:8002/telemetry/ingest",
        insight_token="ins-tok",
        http_client=mock_http,
    )
    ins_res = insight.ingest_decision_telemetry(
        event_type="PROPOSAL_EVALUATED",
        decision_id="TRC-DEC-01",
        decision="AWAITING_APPROVAL",
        reason="Policy caps checked",
    )
    assert ins_res["ok"] is True

    vajra = VajraClient(base_url="https://vajra.blackholeinfiverse.com", secret="vjr-sec", http_client=mock_http)
    assert vajra.check_permission(actor="CMO_AGENT", action="RETRIEVE", resource="cap-cmo", trace_id="TRC-V1")["ok"] is True
    assert vajra.record_evidence(evidence_id="EV-1", digest_sha256="a" * 64, trace_id="TRC-V1")["ok"] is True
    assert vajra.canonical_digest(payload={"k": "v"}, trace_id="TRC-V1")["ok"] is True


def test_niyantran_workflow_executor_gate_and_mock_execution(tmp_path, monkeypatch) -> None:
    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "exec_wf"))
    wf.ensure_index()

    niyantran_calls: List[Tuple[Dict[str, str], Dict[str, Any]]] = []

    def exec_handler(request: httpx.Request) -> httpx.Response:
        niyantran_calls.append((dict(request.headers), json.loads(request.content.decode("utf-8"))))
        return httpx.Response(200, json={"execution_status": "ACCEPTED", "external_ref": "nyn-001"})

    app = create_app()
    app.dependency_overrides[dependencies.get_workflow] = lambda: wf

    try:
        client = TestClient(app)
        client.post(
            "/api/v1/proposals/evaluate",
            headers=AUTH_HEADERS,
            json={
                "proposal_id": "REQ-EXEC-NIY-01",
                "title": "Q4 Paid Search Campaign",
                "proposal_text": "Allocate $12,000 for Paid Search (Google Ads).",
                "requested_budget": 12000.0,
                "channel": "Paid Search (Google Ads)",
            },
        )
        client.post(
            "/api/v1/proposals/REQ-EXEC-NIY-01/approve",
            headers=AUTH_HEADERS,
            json={"reviewer_identity": "Pratik Bhuwad - CMO Product Owner", "decision_notes": "Approved for gated test."},
        )

        # 1. Default runtime blocks execution even with dispatch_to_niyantran=True
        blocked_default = client.post(
            "/api/v1/execution/execute",
            headers=AUTH_HEADERS,
            json={"proposal_id": "REQ-EXEC-NIY-01", "dispatch_to_niyantran": True},
        )
        assert blocked_default.status_code == 403

        # 2. Enable execution contract, but Niyantran key missing -> returns honest BLOCKED without side effect
        monkeypatch.setattr(api_config.api_settings, "cmo_execution_enabled", True)
        monkeypatch.setattr(api_config.api_settings, "cmo_execution_approved_contract_id", "CTR-EXEC-001")
        unconfigured_exec = NiyantranClient(base_url="https://niyantran.blackholeinfiverse.com", execution_key="")
        app.dependency_overrides[dependencies.get_niyantran_client] = lambda: unconfigured_exec

        blocked_no_key = client.post(
            "/api/v1/execution/execute",
            headers=AUTH_HEADERS,
            json={
                "proposal_id": "REQ-EXEC-NIY-01",
                "contract_id": "CTR-EXEC-001",
                "dispatch_to_niyantran": True,
            },
        )
        assert blocked_no_key.status_code == 200
        assert blocked_no_key.json()["executed"] is False
        assert blocked_no_key.json()["status"] == "BLOCKED"

        # 3. With configured Niyantran client -> dispatches exact /api/tantra/execution/participate contract
        live_exec = NiyantranClient(
            base_url="https://niyantran.blackholeinfiverse.com",
            execution_key="nyn-exec-key-123",
            tenant_id="tenant-cmo",
            http_client=httpx.Client(transport=httpx.MockTransport(exec_handler)),
        )
        app.dependency_overrides[dependencies.get_niyantran_client] = lambda: live_exec

        ok_exec = client.post(
            "/api/v1/execution/execute",
            headers=AUTH_HEADERS,
            json={
                "proposal_id": "REQ-EXEC-NIY-01",
                "contract_id": "CTR-EXEC-001",
                "execution_id": "exec-fixed-001",
                "dispatch_to_niyantran": True,
                "parameters": {"mode": "sandbox"},
            },
        )
        assert ok_exec.status_code == 200
        assert ok_exec.json()["executed"] is True
        assert ok_exec.json()["status"] == "EXECUTED_VIA_NIYANTRAN"
        assert len(niyantran_calls) == 1
        hdrs, payload = niyantran_calls[0]
        assert hdrs["x-execution-key"] == "nyn-exec-key-123"
        assert hdrs["x-tenant-id"] == "tenant-cmo"
        assert hdrs["x-execution-id"] == "exec-fixed-001"
        assert hdrs["x-trace-id"] == ok_exec.json()["trace_id"]
        assert payload["contract_version"] == "1.0"
        assert payload["execution_id"] == "exec-fixed-001"
        assert payload["tenant_id"] == "tenant-cmo"
        assert payload["governance"] == {
            "authority": "SETU",
            "route": "/api/tantra/execution/participate",
            "method": "POST",
            "policy_id": "CTR-EXEC-001",
            "decision": "allow",
        }
        assert payload["execution"]["action"] == "cmo_dry_run"
        assert payload["execution"]["requested_outcome"] == "completed"
        assert payload["execution"]["payload"]["contract_id"] == "CTR-EXEC-001"
        assert payload["execution"]["payload"]["proposal_id"] == "REQ-EXEC-NIY-01"
        assert payload["execution"]["payload"]["approved_by"] == "Pratik Bhuwad - CMO Product Owner"
        assert payload["execution"]["payload"]["parameters"] == {"mode": "sandbox"}
    finally:
        app.dependency_overrides.clear()


def test_niyantran_rudra_spec_defaults_and_retry_idempotency() -> None:
    """Verify Rudra Niyantran Execution Contract v1.0 headers/body defaults and byte-identical retries."""
    raw_requests: List[Tuple[Dict[str, str], str, Dict[str, Any]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        raw_text = request.content.decode("utf-8")
        body = json.loads(raw_text)
        raw_requests.append((dict(request.headers), raw_text, body))
        if len(raw_requests) == 1:
            return httpx.Response(503, json={"detail": "transient failure"})
        if len(raw_requests) == 2:
            return httpx.Response(200, json={"execution_status": "ACCEPTED", "external_ref": "nyn-retry-001"})
        return httpx.Response(409, json={"detail": "contract_mutation"})

    client = NiyantranClient(
        base_url="https://niyantran.blackholeinfiverse.com",
        execution_key="exec-key-rudra",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )

    first = client.participate(
        proposal_id="REQ-RUDRA-01",
        trace_id="TRC-RUDRA-01",
        approved_by="Pratik Bhuwad",
        parameters={"channel": "LinkedIn", "dry_run": True},
        execution_id="exec-rudra-001",
    )
    assert first["ok"] is False
    assert first["status"] == "HTTP_503"

    # Retry with same execution_id and omitted issued_at -> must send exact same issued_at & JSON payload
    retry = client.participate(
        proposal_id="REQ-RUDRA-01",
        trace_id="TRC-RUDRA-01",
        approved_by="Pratik Bhuwad",
        parameters={"channel": "LinkedIn", "dry_run": True},
        execution_id="exec-rudra-001",
    )
    assert retry["ok"] is True
    assert retry["issued_at"] == first["issued_at"]

    hdrs_1, raw_1, body_1 = raw_requests[0]
    hdrs_2, raw_2, body_2 = raw_requests[1]
    assert hdrs_1["x-execution-key"] == "exec-key-rudra"
    assert hdrs_1["x-tenant-id"] == "ten-bhiv-core"
    assert hdrs_1["x-execution-id"] == "exec-rudra-001"
    assert hdrs_1["x-trace-id"] == "TRC-RUDRA-01"
    assert body_1["contract_version"] == "1.0"
    assert body_1["tenant_id"] == "ten-bhiv-core"
    assert body_1["governance"] == {
        "authority": "SETU",
        "route": "/api/tantra/execution/participate",
        "method": "POST",
        "policy_id": "cmo.execution_dry_run.v1",
        "decision": "allow",
    }
    assert body_1["execution"] == {
        "action": "cmo_dry_run",
        "requested_outcome": "completed",
        "payload": {
            "contract_id": "cmo.execution_dry_run.v1",
            "proposal_id": "REQ-RUDRA-01",
            "approved_by": "Pratik Bhuwad",
            "parameters": {"channel": "LinkedIn", "dry_run": True},
        },
    }
    assert raw_1 == raw_2
    assert body_1 == body_2
    assert hdrs_2["x-execution-id"] == "exec-rudra-001"
    assert hdrs_2["x-trace-id"] == "TRC-RUDRA-01"

    # Mutated payload with same execution_id surfaces upstream 409 contract_mutation
    mutated = client.participate(
        proposal_id="REQ-RUDRA-01",
        trace_id="TRC-RUDRA-01",
        approved_by="Pratik Bhuwad",
        parameters={"channel": "Google", "dry_run": True},
        execution_id="exec-rudra-001",
    )
    assert mutated["ok"] is False
    assert mutated["http_status"] == 409
    assert mutated["status"] == "HTTP_409"
    assert mutated["data"] == {"detail": "contract_mutation"}


def test_vajra_canonical_digest_endpoint(tmp_path) -> None:
    def vajra_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/governance/canonical-digest"
        return httpx.Response(
            200,
            json={"byte_length": 18, "content_digest": "sha256:abc", "record_count": 1},
        )

    app = create_app()
    vajra = VajraClient(
        base_url="https://vajra.blackholeinfiverse.com",
        secret="vjr-test-sec",
        http_client=httpx.Client(transport=httpx.MockTransport(vajra_handler)),
    )
    app.dependency_overrides[dependencies.get_vajra_client] = lambda: vajra
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/v1/integrations/vajra/canonical-digest",
            headers=AUTH_HEADERS,
            json={"payload": {"k": "v"}, "trace_id": "TRC-VJR-DIG-01"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["ok"] is True
        assert body["status"] == "VERIFIED_RESPONSE"
        assert body["data"]["content_digest"] == "sha256:abc"
        assert resp.headers.get("X-Trace-Id") == "TRC-VJR-DIG-01"
    finally:
        app.dependency_overrides.clear()
