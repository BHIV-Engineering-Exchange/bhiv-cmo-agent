"""Unit, contract, security, integration, and E2E tests for CMO Kernel -> FastAPI -> MASTERDB runtime."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from typing import Any, Dict, List, Tuple
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
import httpx
import jwt
import pytest
from fastapi.testclient import TestClient

from evidence_rag.api import config as api_config, dependencies
from evidence_rag.api.app import create_app
from evidence_rag.api.cmo_validation import CMORecordValidator
from evidence_rag.api.contract_validator import validate_intelligence_output
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter
from evidence_rag.api.security import JWTAuthError, verify_bearer_token
from evidence_rag.config import REPO_ROOT
from evidence_rag.record_store import RecordStore
from evidence_rag.workflow import DecisionWorkflow

AUTH_HEADERS = {"Authorization": "Bearer mock-rs256-test-token"}

ALLOWED_PRAVAH_EVENT_TYPES = {
    "INGESTION_REQUESTED",
    "VALIDATION_COMPLETED",
    "VERIFICATION_COMPLETED",
    "CERTIFICATION_GRANTED",
    "STATUS_CHANGED",
    "REPLAY_REQUESTED",
    "COMPLIANCE_EVALUATED",
    "PIPELINE_TRIGGERED",
    "TRANSITION_FAILED",
}
ALLOWED_PRAVAH_KEYS = {
    "event_id",
    "topic",
    "event_type",
    "entity_type",
    "entity_id",
    "producer",
    "timestamp",
    "target_status",
    "payload",
    "correlation_id",
    "idempotency_key",
}


def _generate_rsa_pair() -> Tuple[bytes, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


def _valid_campaign_record(now_utc: datetime) -> Dict[str, Any]:
    return {
        "campaign_id": "CMP-2026-SEARCH-001",
        "campaign_name": "Enterprise Q4 Search",
        "channel": "search",
        "impressions": 10000,
        "clicks": 500,
        "conversions": 50,
        "spend_usd": 1000.0,
        "revenue_usd": 3200.0,
        "roas": 3.2,
        "cac": 20.0,
        "attribution_model": "last_touch",
        "status": "ACTIVE",
        "start_date": "2026-10-01",
        "end_date": "2026-12-31",
        "last_updated_utc": now_utc.isoformat(),
        "provenance_source": "MASTERDB:cap-cmo-marketing-intelligence",
    }


def _make_mock_masterdb_adapter(
    tmp_path,
    *,
    recorded_requests: List[Tuple[str, str, Dict[str, str], Any]],
    campaign_records: List[Dict[str, Any]],
    tamper_digest: bool = False,
    mode: str = "ok",
    bearer_token: str = "service-jwt-token",
) -> MasterDBPersistenceAdapter:
    pravah_ledger: List[Dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8")) if request.content else None
        recorded_requests.append((request.method, request.url.path, dict(request.headers), body))

        if mode == "timeout":
            raise httpx.ReadTimeout("Simulated MASTERDB timeout", request=request)
        if mode == "connect_error":
            raise httpx.ConnectError("MASTERDB connection refused", request=request)

        path = request.url.path
        if request.method == "GET" and path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if request.method == "GET" and path == "/ready":
            return httpx.Response(200, json={"status": "ok", "checks": {"persistence": "ok", "vajra_db": "ok"}})
        if request.method == "GET" and path == "/runtime/identity":
            return httpx.Response(200, json={"service_name": "MASTERDB", "version": "1.3.0"})
        if request.method == "POST" and path == "/auth/token":
            if body and body.get("password") == "valid-secret":
                return httpx.Response(
                    200,
                    json={
                        "access_token": "masterdb-issued-jwt",
                        "actor": body.get("actor", "CMO_AGENT"),
                        "roles": ["operator"],
                        "expires_at": "2099-01-01T00:00:00+00:00",
                    },
                )
            return httpx.Response(401, json={"detail": "Invalid credentials."})
        if request.method == "GET" and path in ("/tantra/capabilities/cap-cmo-marketing-intelligence", "/capabilities/cap-cmo-marketing-intelligence"):
            return httpx.Response(
                200,
                json={"capability_id": "cap-cmo-marketing-intelligence", "status": "ACTIVE", "domain": "marketing"},
            )
        if request.method == "GET" and path in ("/tantra/capabilities/cap-cmo-marketing-intelligence/contract", "/capabilities/cap-cmo-marketing-intelligence/contract"):
            return httpx.Response(
                200,
                json={"capability_id": "cap-cmo-marketing-intelligence", "contract_version": "1.1.0"},
            )
        if request.method == "POST" and path in ("/tantra/access/request", "/access/request"):
            if mode == "access_denied":
                return httpx.Response(403, json={"detail": "DENY:INSUFFICIENT_ROLE"})
            return httpx.Response(
                200,
                json={
                    "request_id": body.get("request_id") or "req-mdb-001",
                    "application_id": body.get("application_id", "CMO_AGENT"),
                    "capability_id": body.get("capability_id"),
                    "capability_version": "1.0.0",
                    "contract_version": "1.0.0",
                    "purpose": body.get("purpose", "marketing_intelligence"),
                    "authorized": True,
                    "access_token": "grant-token-xyz",
                    "access_scope": ["RETRIEVE"],
                },
            )
        if request.method == "POST" and path in ("/tantra/capabilities/cap-cmo-marketing-intelligence/retrieve", "/capabilities/cap-cmo-marketing-intelligence/retrieve"):
            payload_data = {"dataset_id": "ds-cmo-marketing-001", "records": campaign_records}
            digest = hashlib.sha256(
                json.dumps(payload_data, sort_keys=True, default=str).encode("utf-8")
            ).hexdigest()
            if tamper_digest:
                digest = "0" * 64
            return httpx.Response(
                200,
                json={
                    "data": payload_data,
                    "capability": {"capability_id": "cap-cmo-marketing-intelligence"},
                    "contract_version": "1.0.0",
                    "provenance": {"dataset_id": "ds-cmo-marketing-001", "source": "MASTERDB"},
                    "request_id": body.get("request_id", "req-mdb-001"),
                    "access_metadata": {"authorized": True},
                    "trace_id": body.get("trace_id"),
                    "content_digest_sha256": digest,
                },
            )
        if request.method == "POST" and path == "/pravah/events":
            assert "authorization" in request.headers
            assert set(body.keys()) <= ALLOWED_PRAVAH_KEYS
            assert body["event_type"] in ALLOWED_PRAVAH_EVENT_TYPES
            assert body["entity_type"] in {"package", "dataset", "capability", "task", "pipeline"}
            seq = len(pravah_ledger) + 1
            pravah_ledger.append({"sequence_number": seq, "event": body, "status": "COMMITTED"})
            return httpx.Response(
                201,
                json={
                    "status": "COMMITTED",
                    "sequence_number": seq,
                    "event_id": body["event_id"],
                    "entity_id": body["entity_id"],
                    "current_status": "VALIDATED",
                    "version": 1,
                    "state_hash": "hash-abc",
                },
            )
        if request.method == "GET" and path == "/pravah/ledger":
            return httpx.Response(200, json=pravah_ledger)
        return httpx.Response(404, json={"detail": "Not found"})

    return MasterDBPersistenceAdapter(
        base_url="http://masterdb.internal:8000",
        record_store=RecordStore(storage_dir=tmp_path / "mdb_records"),
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        bearer_token=bearer_token,
    )


def test_rs256_jwt_strict_verification_and_claim_rejection(monkeypatch) -> None:
    priv_pem, pub_pem = _generate_rsa_pair()
    other_priv_pem, _ = _generate_rsa_pair()
    now = datetime.now(timezone.utc)

    valid_token = jwt.encode(
        {
            "sub": "CMO_AGENT",
            "roles": ["operator", "viewer"],
            "iss": "tantra-sarathi",
            "aud": "masterdb",
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(minutes=15),
        },
        priv_pem,
        algorithm="RS256",
    )

    identity = verify_bearer_token(valid_token, strict_rs256=True, public_key_pem=pub_pem)
    assert identity.actor == "CMO_AGENT"
    assert identity.roles == ["operator", "viewer"]
    assert identity.auth_method == "RS256"
    assert identity.is_tantra_verified is True

    # Reject placeholder token under strict RS256
    with pytest.raises(JWTAuthError, match="Mock tokens are rejected"):
        verify_bearer_token("mock-rs256-test-token", strict_rs256=True, public_key_pem=pub_pem)

    # Reject expired JWT
    expired = jwt.encode(
        {
            "sub": "CMO_AGENT",
            "roles": ["operator"],
            "iss": "tantra-sarathi",
            "aud": "masterdb",
            "exp": now - timedelta(minutes=5),
        },
        priv_pem,
        algorithm="RS256",
    )
    with pytest.raises(JWTAuthError, match="expired"):
        verify_bearer_token(expired, strict_rs256=True, public_key_pem=pub_pem)

    # Reject token signed by untrusted key
    wrong_sig = jwt.encode(
        {
            "sub": "CMO_AGENT",
            "roles": ["operator"],
            "iss": "tantra-sarathi",
            "aud": "masterdb",
            "exp": now + timedelta(minutes=10),
        },
        other_priv_pem,
        algorithm="RS256",
    )
    with pytest.raises(JWTAuthError):
        verify_bearer_token(wrong_sig, strict_rs256=True, public_key_pem=pub_pem)

    # Reject untrusted issuer and audience
    bad_iss = jwt.encode(
        {
            "sub": "CMO_AGENT",
            "roles": ["operator"],
            "iss": "rogue-issuer",
            "aud": "masterdb",
            "exp": now + timedelta(minutes=10),
        },
        priv_pem,
        algorithm="RS256",
    )
    with pytest.raises(JWTAuthError, match="Untrusted JWT issuer"):
        verify_bearer_token(bad_iss, strict_rs256=True, public_key_pem=pub_pem)

    # API strict RS256 enforcement test via /api/v1/auth/whoami
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", True)
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_public_key", pub_pem)
    app = create_app()
    client = TestClient(app)

    ok_resp = client.get("/api/v1/auth/whoami", headers={"Authorization": f"Bearer {valid_token}"})
    assert ok_resp.status_code == 200
    assert ok_resp.json()["actor"] == "CMO_AGENT"
    assert ok_resp.json()["is_tantra_verified"] is True

    mock_resp = client.get("/api/v1/auth/whoami", headers=AUTH_HEADERS)
    assert mock_resp.status_code == 401


def test_five_pillar_cmo_validation_unit_and_api(tmp_path) -> None:
    now = datetime.now(timezone.utc)
    valid_row = _valid_campaign_record(now)
    validator = CMORecordValidator(max_freshness_hours=48)
    pass_report = validator.validate_slice([valid_row], as_of_utc=now)
    assert pass_report["composite_integrity_score"] == 100.0
    assert pass_report["classification"] == "TRUSTED"
    assert pass_report["certification_status"] == "CERTIFIED"
    assert pass_report["risk_flags"] == []

    stale_bad_row = dict(valid_row)
    stale_bad_row["clicks"] = stale_bad_row["impressions"] + 50
    stale_bad_row["last_updated_utc"] = (now - timedelta(hours=96)).isoformat()
    stale_bad_row["provenance_source"] = ""
    fail_report = validator.validate_slice([valid_row, stale_bad_row], as_of_utc=now)
    assert fail_report["certification_status"] in ("CONDITIONAL_APPROVAL", "REJECTED")
    assert "TEMPORAL_STALENESS_DETECTED" in fail_report["risk_flags"]
    assert "DUPLICATE_RECORDS_DETECTED" in fail_report["risk_flags"]
    assert "MISSING_MANDATORY_FIELDS" in fail_report["risk_flags"]
    assert "METRIC_INTEGRITY_BOUNDARY_VIOLATION" in fail_report["risk_flags"]

    # Validate via REST endpoint
    recorded: List[Tuple[str, str, Dict[str, str], Any]] = []
    adapter = _make_mock_masterdb_adapter(tmp_path, recorded_requests=recorded, campaign_records=[valid_row])
    app = create_app()
    app.dependency_overrides[dependencies.get_persistence_adapter] = lambda: adapter
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/v1/masterdb/validate-records",
            headers=AUTH_HEADERS,
            json={"records": [valid_row], "emit_pravah_event": True, "entity_id": "ds-cmo-marketing-001"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["certification_status"] == "CERTIFIED"
        assert body["pravah_sync"]["synced"] is True
        assert body["pravah_sync"]["status"] == "COMMITTED"
    finally:
        app.dependency_overrides.clear()


def test_masterdb_end_to_end_runtime_and_pravah_trace_preservation(tmp_path) -> None:
    now = datetime.now(timezone.utc)
    recorded: List[Tuple[str, str, Dict[str, str], Any]] = []
    adapter = _make_mock_masterdb_adapter(
        tmp_path,
        recorded_requests=recorded,
        campaign_records=[_valid_campaign_record(now)],
    )
    wf = DecisionWorkflow(record_store=adapter)
    wf.ensure_index()

    app = create_app()
    app.dependency_overrides[dependencies.get_persistence_adapter] = lambda: adapter
    app.dependency_overrides[dependencies.get_workflow] = lambda: wf

    try:
        client = TestClient(app)

        # 1. MASTERDB Health/Readiness + Capability Discovery
        mdb_status = client.get("/api/v1/masterdb/status", headers=AUTH_HEADERS)
        assert mdb_status.status_code == 200
        assert mdb_status.json()["status"] == "MASTERDB_CONNECTED"
        assert mdb_status.json()["readiness"]["status"] == "ok"

        cap_resp = client.get("/api/v1/masterdb/capability", headers=AUTH_HEADERS)
        assert cap_resp.status_code == 200
        assert cap_resp.json()["capability"]["capability_id"] == "cap-cmo-marketing-intelligence"

        # 2. MASTERDB /auth/token negotiation (requires authenticated caller per M5)
        tok_unauth = client.post("/api/v1/auth/token", json={"actor": "CMO_AGENT", "password": "valid-secret"})
        assert tok_unauth.status_code == 401

        tok_ok = client.post("/api/v1/auth/token", headers=AUTH_HEADERS, json={"actor": "CMO_AGENT", "password": "valid-secret"})
        assert tok_ok.status_code == 200
        assert tok_ok.json()["access_token"] == "masterdb-issued-jwt"

        tok_bad = client.post("/api/v1/auth/token", headers=AUTH_HEADERS, json={"actor": "CMO_AGENT", "password": "wrong"})
        assert tok_bad.status_code == 401

        # 3. Governed retrieval + digest verification + 5-pillar validation
        ret_resp = client.post(
            "/api/v1/masterdb/retrieve",
            headers=AUTH_HEADERS,
            json={"query_params": {"channel": "search"}, "trace_id": "TRC-MDB-20261205-ABCDEF12"},
        )
        assert ret_resp.status_code == 200
        ret_data = ret_resp.json()
        assert ret_data["status"] == "RETRIEVED"
        assert ret_data["trace_id"] == "TRC-MDB-20261205-ABCDEF12"
        assert ret_data["digest_verified"] is True
        assert ret_data["validation_report"]["certification_status"] == "CERTIFIED"

        # 4. E2E Kernel -> FastAPI -> MASTERDB Pravah ledger flow (Evaluate -> Approve -> Blocked Execution)
        eval_resp = client.post(
            "/api/v1/proposals/evaluate",
            headers=AUTH_HEADERS,
            json={
                "proposal_id": "REQ-E2E-MDB-01",
                "title": "Q4 Paid Search Expansion",
                "proposal_text": "Allocate $18,000 for Paid Search (Google Ads) enterprise lead gen.",
                "requested_budget": 18000.0,
                "channel": "Paid Search (Google Ads)",
            },
        )
        assert eval_resp.status_code == 200
        rec = eval_resp.json()
        assert rec["status"] == "AWAITING_APPROVAL"
        assert rec["approval"] is None
        trace_id = rec["trace_id"]

        approve_resp = client.post(
            "/api/v1/proposals/REQ-E2E-MDB-01/approve",
            headers=AUTH_HEADERS,
            json={"reviewer_identity": "Rhugved - CMO Runtime Owner", "decision_notes": "Approved for staged ledger record."},
        )
        assert approve_resp.status_code == 200
        assert approve_resp.json()["status"] == "APPROVED"

        # Execution / campaign publishing MUST remain blocked even after approval
        exec_status = client.get("/api/v1/execution/status", headers=AUTH_HEADERS)
        assert exec_status.status_code == 200
        assert exec_status.json()["execution_enabled"] is False
        assert exec_status.json()["campaign_publishing_disabled"] is True

        exec_attempt = client.post(
            "/api/v1/execution/execute",
            headers=AUTH_HEADERS,
            json={"proposal_id": "REQ-E2E-MDB-01", "action": "PUBLISH_CAMPAIGN"},
        )
        assert exec_attempt.status_code == 403
        assert exec_attempt.json()["detail"]["error_code"] == "EXECUTION_DISABLED"

        # Pravah ledger recorded both evaluation and approval with identical trace_id
        ledger_resp = client.get("/api/v1/masterdb/pravah/ledger?entity_id=REQ-E2E-MDB-01", headers=AUTH_HEADERS)
        assert ledger_resp.status_code == 200
        entries = ledger_resp.json()["entries"]
        assert len(entries) >= 2
        assert entries[-1]["event"]["correlation_id"] == trace_id
        assert entries[-1]["event"]["event_type"] == "CERTIFICATION_GRANTED"
    finally:
        app.dependency_overrides.clear()


def test_masterdb_timeout_tamper_and_access_denied_handling(tmp_path) -> None:
    now = datetime.now(timezone.utc)
    recorded: List[Tuple[str, str, Dict[str, str], Any]] = []

    tampered = _make_mock_masterdb_adapter(
        tmp_path / "tamper",
        recorded_requests=recorded,
        campaign_records=[_valid_campaign_record(now)],
        tamper_digest=True,
    )
    res_tamper = tampered.fetch_marketing_intelligence(trace_id="TRC-TAMPER-01")
    assert res_tamper["status"] == "DIGEST_MISMATCH"

    timed_out = _make_mock_masterdb_adapter(
        tmp_path / "timeout",
        recorded_requests=recorded,
        campaign_records=[],
        mode="timeout",
    )
    res_timeout = timed_out.fetch_marketing_intelligence(trace_id="TRC-TIMEOUT-01")
    assert res_timeout["status"] == "TIMEOUT"
    assert res_timeout["data"] is None

    denied = _make_mock_masterdb_adapter(
        tmp_path / "denied",
        recorded_requests=recorded,
        campaign_records=[],
        mode="access_denied",
    )
    res_denied = denied.fetch_marketing_intelligence(trace_id="TRC-DENIED-01")
    assert res_denied["status"] == "ACCESS_DENIED"


def test_versioned_intelligence_contracts_v1_1_1_and_frontend_no_offline_sim(tmp_path) -> None:
    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "contract_records"))
    wf.ensure_index()
    app = create_app()
    app.dependency_overrides[dependencies.get_workflow] = lambda: wf
    try:
        client = TestClient(app)

        contract_meta = client.get("/api/v1/contracts/intelligence-output", headers=AUTH_HEADERS)
        assert contract_meta.status_code == 200
        assert contract_meta.json()["contract_id"] == "cmo.intelligence_output.v1.1.1"
        assert "v1.1.1" in contract_meta.json()["supported_schema_versions"]

        # Real /query answered + abstention validated strictly against Rupam's JSON Schema
        ans = client.post(
            "/api/v1/query",
            headers=AUTH_HEADERS,
            json={"query": "What is the maximum allowable budget allocation for any single Q4 campaign proposal?"},
        ).json()
        val_ans = client.post("/api/v1/contracts/intelligence-output/validate", headers=AUTH_HEADERS, json=ans).json()
        assert val_ans["valid"] is True, val_ans["errors"]

        abst = client.post(
            "/api/v1/query",
            headers=AUTH_HEADERS,
            json={"query": "What are the safety procedures for offshore deep-sea oil drilling?"},
        ).json()
        assert abst["status"] == "INSUFFICIENT_EVIDENCE"
        assert abst["confidence"] is None
        val_abst = validate_intelligence_output(abst)
        assert val_abst["valid"] is True, val_abst["errors"]

        # Verify live status & executive chat endpoints backing the Vite SPA
        mdb_status = client.get("/api/v1/masterdb/status", headers=AUTH_HEADERS)
        assert mdb_status.status_code == 200
        artha_status = client.get("/api/v1/artha/status", headers=AUTH_HEADERS)
        assert artha_status.status_code == 200
        chat_resp = client.post(
            "/api/v1/cmo/chat",
            headers=AUTH_HEADERS,
            json={"query": "What is our marketing ROI?"},
        )
        assert chat_resp.status_code == 200

        spa_resp = client.get("/")
        assert spa_resp.status_code == 200
        assert 'id="root"' in spa_resp.text
    finally:
        app.dependency_overrides.clear()

    static_dir = REPO_ROOT / "src" / "evidence_rag" / "api" / "static"
    html = (static_dir / "index.html").read_text(encoding="utf-8")
    assert 'id="root"' in html
    assert "OFFLINE SIMULATION FALLBACK" not in html
    assert "LOCAL SIMULATED PROTOTYPE" not in html

    js_bundles = sorted((static_dir / "assets").glob("index-*.js"))
    assert js_bundles, "Expected built Vite JS bundle in static/assets/"
    bundle_text = "\n".join(p.read_text(encoding="utf-8") for p in js_bundles)
    assert "OFFLINE SIMULATION FALLBACK" not in bundle_text
    assert "LOCAL SIMULATED PROTOTYPE" not in bundle_text
    assert "/api/v1/artha/status" in bundle_text
    assert "/api/v1/integrations/status" in bundle_text
    assert "/api/v1/query" in bundle_text
