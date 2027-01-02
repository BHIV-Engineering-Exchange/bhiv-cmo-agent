"""Comprehensive tests for TANTRA BLK-001 (EdDSA, JTI replay, identity separation) and MasterDB BLK-002/GAP-23/GAP-24."""
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from typing import Any, Dict, List, Optional
import uuid

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa
from fastapi.testclient import TestClient
import httpx
import jwt
import pytest

from evidence_rag.api import config as api_config
from evidence_rag.api.app import create_app
from evidence_rag.api.config import APISettings, validate_runtime_configuration
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter, MasterDBPersistenceError
from evidence_rag.api.security import (
    JWTAuthError,
    JWTReplayError,
    JtiReplayStore,
    ReplayStoreUnavailableError,
    ReviewerIdentityMismatchError,
    authorize_biqos_identity,
    bind_identity_to_reviewer,
    reset_jti_replay_store,
    verify_bearer_token,
)
from evidence_rag.workflow_schemas import (
    WorkflowRecord,
    WorkflowRequest,
    WorkflowStatus,
)


def _ed_pair():
    priv = ed25519.Ed25519PrivateKey.generate()
    pub = priv.public_key()
    pub_pem = pub.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    raw = pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    jwk = {
        "kty": "OKP",
        "crv": "Ed25519",
        "alg": "EdDSA",
        "use": "sig",
        "kid": "sarathi-ed-1",
        "x": base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii"),
    }
    return priv, pub_pem, jwk


def _ed_token(
    priv: ed25519.Ed25519PrivateKey,
    *,
    sub: str = "tantra-sarathi-reader",
    iss: str = "tantra-sarathi",
    aud: str = "masterdb",
    roles: Optional[List[str]] = None,
    jti: Optional[str] = None,
    iat_offset_s: int = 0,
    nbf_offset_s: int = -5,
    exp_offset_s: int = 600,
    extra: Optional[Dict[str, Any]] = None,
    kid: Optional[str] = "sarathi-ed-1",
) -> str:
    now = datetime.now(timezone.utc)
    payload: Dict[str, Any] = {
        "sub": sub,
        "iss": iss,
        "aud": aud,
        "roles": roles if roles is not None else ["ecosystem-reader"],
        "iat": now + timedelta(seconds=iat_offset_s),
        "nbf": now + timedelta(seconds=nbf_offset_s),
        "exp": now + timedelta(seconds=exp_offset_s),
    }
    if jti is not None:
        payload["jti"] = jti
    else:
        payload["jti"] = f"jti-{uuid.uuid4().hex}"
    if extra:
        payload.update(extra)
    headers = {"kid": kid} if kid else None
    return jwt.encode(payload, priv, algorithm="EdDSA", headers=headers)


def _sample_record(request_id: str = "REQ-TEST-001") -> WorkflowRecord:
    now_iso = datetime.now(timezone.utc).isoformat()
    return WorkflowRecord(
        request_id=request_id,
        trace_id=f"TRC-{request_id}",
        status=WorkflowStatus.AWAITING_APPROVAL,
        created_at=now_iso,
        updated_at=now_iso,
        request=WorkflowRequest(
            request_id=request_id,
            title="Q4 Campaign",
            proposal_text="Launch Q4 campaign with verified budget.",
            department="Marketing",
            requested_budget=5000.0,
            submitted_by="analyst",
        ),
    )


def test_blk001_valid_eddsa_and_alg_rejection(tmp_path):
    priv, pub_pem, jwk = _ed_pair()
    replay_store = JtiReplayStore(str(tmp_path / "replay.db"))

    # Valid EdDSA via PEM
    tok1 = _ed_token(priv)
    ident1 = verify_bearer_token(
        tok1,
        tantra_eddsa_only=True,
        public_key_pem=pub_pem,
        replay_store=replay_store,
    )
    assert ident1.auth_method == "EdDSA"
    assert ident1.actor_type == "machine"
    assert "cmo:masterdb:retrieve" in ident1.permissions

    # Valid EdDSA via JWKS
    tok2 = _ed_token(priv)
    ident2 = verify_bearer_token(
        tok2,
        tantra_eddsa_only=True,
        jwks_payload={"keys": [jwk]},
        replay_store=replay_store,
    )
    assert ident2.auth_method == "EdDSA"

    # Reject RS256 and HS256 on TANTRA EdDSA-only paths
    rsa_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rs_tok = jwt.encode(
        {
            "sub": "tantra-sarathi-reader",
            "iss": "tantra-sarathi",
            "aud": "masterdb",
            "roles": ["ecosystem-reader"],
            "jti": "j1",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        rsa_priv,
        algorithm="RS256",
    )
    with pytest.raises(JWTAuthError, match="requires EdDSA"):
        verify_bearer_token(rs_tok, tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)

    hs_tok = jwt.encode(
        {"sub": "tantra-sarathi-reader", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "some-secret",
        algorithm="HS256",
    )
    with pytest.raises(JWTAuthError, match="requires EdDSA"):
        verify_bearer_token(hs_tok, tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)


def test_blk001_invalid_sig_unknown_kid_iss_aud_exp_lifetime_and_claims(tmp_path):
    priv, pub_pem, jwk = _ed_pair()
    other_priv, _, _ = _ed_pair()
    replay_store = JtiReplayStore(str(tmp_path / "replay.db"))

    # Invalid signature
    with pytest.raises(JWTAuthError):
        verify_bearer_token(_ed_token(other_priv), tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)

    # Unknown kid in JWKS
    with pytest.raises(JWTAuthError, match="kid"):
        verify_bearer_token(_ed_token(priv, kid="unknown-kid"), tantra_eddsa_only=True, jwks_payload={"keys": [jwk]}, replay_store=replay_store)

    # Wrong issuer / audience
    with pytest.raises(JWTAuthError, match="issuer"):
        verify_bearer_token(_ed_token(priv, iss="bad-iss"), tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)
    with pytest.raises(JWTAuthError, match="audience"):
        verify_bearer_token(_ed_token(priv, aud="bad-aud"), tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)

    # Expired token
    with pytest.raises(JWTAuthError, match="expired"):
        verify_bearer_token(_ed_token(priv, exp_offset_s=-300), tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)

    # Excessive token lifetime (> 3600s)
    with pytest.raises(JWTAuthError, match="lifetime"):
        verify_bearer_token(_ed_token(priv, exp_offset_s=7200), tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)

    # Missing mandatory jti
    now = datetime.now(timezone.utc)
    no_jti = jwt.encode(
        {
            "sub": "tantra-sarathi-reader",
            "iss": "tantra-sarathi",
            "aud": "masterdb",
            "roles": ["ecosystem-reader"],
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(minutes=5),
        },
        priv,
        algorithm="EdDSA",
    )
    with pytest.raises(JWTAuthError, match="jti"):
        verify_bearer_token(no_jti, tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)


def test_blk001_concurrent_jti_replay_and_store_failure(tmp_path):
    priv, pub_pem, _ = _ed_pair()
    replay_store = JtiReplayStore(str(tmp_path / "concurrent_replay.db"))
    token = _ed_token(priv, jti="shared-concurrent-jti-001")

    def attempt():
        try:
            verify_bearer_token(token, tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)
            return "OK"
        except JWTReplayError:
            return "REPLAY"

    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(lambda _: attempt(), range(8)))

    assert outcomes.count("OK") == 1
    assert outcomes.count("REPLAY") == 7

    # Replay-store failure must fail closed
    broken_dir = tmp_path / "not_a_file"
    broken_dir.mkdir()
    with pytest.raises(ReplayStoreUnavailableError):
        JtiReplayStore(str(broken_dir))


def test_blk001_evaluator_policy_permissions_and_identity_separation(tmp_path):
    priv, pub_pem, _ = _ed_pair()
    replay_store = JtiReplayStore(str(tmp_path / "id_sep.db"))

    # Arbitrary permissions claim in token is ignored; permissions come from trusted role records
    tok = _ed_token(
        priv,
        sub="tantra-evaluator",
        roles=["tantra-evaluator"],
        extra={
            "evaluator_id": "eval-01",
            "policy_ref": "POL-CMO-01",
            "verdict": "ALLOW",
            "permissions": ["super:root:destroy"],
        },
    )
    ident = verify_bearer_token(
        tok,
        tantra_eddsa_only=True,
        public_key_pem=pub_pem,
        replay_store=replay_store,
        require_evaluator_claims=True,
    )
    assert "super:root:destroy" not in ident.permissions
    assert ident.permissions == ["cmo:read", "tantra:evaluate"]
    assert ident.actor_type == "machine"

    # Denied verdict fails closed
    bad_verdict_tok = _ed_token(
        priv,
        sub="tantra-evaluator",
        roles=["tantra-evaluator"],
        extra={"evaluator_id": "eval-01", "policy_ref": "POL-CMO-01", "verdict": "DENY"},
    )
    with pytest.raises(JWTAuthError, match="verdict"):
        verify_bearer_token(
            bad_verdict_tok,
            tantra_eddsa_only=True,
            public_key_pem=pub_pem,
            replay_store=replay_store,
            require_evaluator_claims=True,
        )

    # Machine JWT sub cannot be bound as human reviewer
    with pytest.raises(ReviewerIdentityMismatchError, match="machine JWT subject"):
        bind_identity_to_reviewer("tantra-evaluator", ident)

    reviewer, meta = bind_identity_to_reviewer("Aditi Rao - Marketing VP", ident)
    assert reviewer == "Aditi Rao - Marketing VP"
    assert meta["identity_separation"] == "MACHINE_HUMAN_SEPARATED"
    assert meta["machine_actor"] == "tantra-evaluator"


def test_blk001_biqos_isolation(tmp_path, monkeypatch):
    priv, pub_pem, _ = _ed_pair()
    replay_store = JtiReplayStore(str(tmp_path / "biqos.db"))
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_issuers", "tantra-sarathi,biqos")

    biqos_tok = _ed_token(priv, sub="biqos-service", iss="biqos", roles=["biqos-reader"])
    biqos_ident = verify_bearer_token(biqos_tok, tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)
    assert biqos_ident.actor_type == "biqos"
    assert authorize_biqos_identity(biqos_ident).actor == "biqos-service"

    with pytest.raises(ReviewerIdentityMismatchError, match="BIQOS"):
        bind_identity_to_reviewer("Aditi Rao", biqos_ident)

    human_tok = _ed_token(priv, sub="Aditi Rao", iss="tantra-sarathi", roles=["reviewer"])
    human_ident = verify_bearer_token(human_tok, tantra_eddsa_only=True, public_key_pem=pub_pem, replay_store=replay_store)
    with pytest.raises(ReviewerIdentityMismatchError, match="BIQOS"):
        authorize_biqos_identity(human_ident)


def test_masterdb_prod_self_loop_fallback_rejection_retries_and_dedup(tmp_path, monkeypatch):
    # 1. Production config rejects localhost self-loop and local fallback
    bad_cfg = APISettings(
        environment="production",
        masterdb_url="http://127.0.0.1:8000",
        masterdb_allow_local_fallback=True,
        auth_jwt_public_key="",
        auth_jwks_url="",
    )
    errs = validate_runtime_configuration(bad_cfg)
    assert any("loopback" in e.lower() for e in errs)
    assert any("MASTERDB_ALLOW_LOCAL_FALLBACK" in e for e in errs)

    # 2. Bounded retries on transient 503 + duplicate-write prevention via idempotency_key
    calls = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if request.url.path == "/pravah/events":
            if calls["count"] == 1:
                return httpx.Response(503, json={"detail": "transient"})
            return httpx.Response(201, json={"accepted": True})
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        return httpx.Response(404)

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))
    adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.blackholeinfiverse.com",
        storage_dir=tmp_path / "mdb_records",
        http_client=mock_client,
        max_retries=2,
        allow_local_fallback=False,
    )
    evt = adapter.build_pravah_event(
        event_type="VALIDATION_COMPLETED",
        entity_id="REQ-1",
        trace_id="TRC-1",
        idempotency_key="idem-unique-1",
        payload={"ok": True},
    )
    res1 = adapter.emit_pravah_event(evt)
    assert res1["synced"] is True
    assert calls["count"] == 2  # 1 transient 503 + 1 retry success

    # Re-emitting same idempotency_key deduplicates without another HTTP POST
    res2 = adapter.emit_pravah_event(evt)
    assert res2.get("deduplicated") is True
    assert calls["count"] == 2

    # 3. Production save_record fails closed when remote MasterDB is unreachable
    monkeypatch.setattr(api_config.api_settings, "environment", "production")
    monkeypatch.setattr(api_config.api_settings, "masterdb_allow_local_fallback", False)

    def fail_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    failing_adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.blackholeinfiverse.com",
        storage_dir=tmp_path / "mdb_fail",
        http_client=httpx.Client(transport=httpx.MockTransport(fail_handler)),
        max_retries=0,
        allow_local_fallback=False,
    )
    with pytest.raises(MasterDBPersistenceError, match="Production MasterDB persistence failed"):
        failing_adapter.save_record(_sample_record("REQ-FAIL-001"))

    # 4. /ready returns 503 in production when MasterDB is unreachable
    app = create_app()
    client = TestClient(app)
    monkeypatch.setattr(api_config.api_settings, "masterdb_url", "http://127.0.0.1:8000")
    ready_resp = client.get("/ready")
    assert ready_resp.status_code == 503
    assert ready_resp.json()["status"] == "degraded"
    reset_jti_replay_store()


def test_sarathi_official_issuer_and_cmo_audience(tmp_path):
    priv, _, jwk = _ed_pair()
    pinned = {jwk["kid"]: jwk["x"]}
    entitlements = {"bhiv.cmo.e2e_client.test.v1": {"cmo.intelligence.read@v1"}}
    replay_store = JtiReplayStore(str(tmp_path / "sarathi_iss_aud.db"))
    tok = _ed_token(
        priv,
        kid=jwk["kid"],
        iss="https://sarathi.bhiv.internal/authority",
        aud="cmo",
        nbf_offset_s=0,
        exp_offset_s=60,
        extra={
            "sarathi:verdict": "ALLOW",
            "sarathi:evaluator_id": "bhiv.cmo.e2e_client.test.v1",
            "sarathi:policy_reference": "cmo.intelligence.read@v1",
            "sarathi:trace_id": "trc-sarathi-1",
            "sarathi:execution_id": "exec-sarathi-1",
        },
    )
    # N1: even if public_key_pem is set to a different key, Sarathi tokens verify strictly against pinned_keys
    _, other_pub_pem, _ = _ed_pair()
    ident = verify_bearer_token(
        tok,
        tantra_eddsa_only=True,
        public_key_pem=other_pub_pem,
        pinned_keys=pinned,
        caller_entitlements=entitlements,
        replay_store=replay_store,
    )
    assert ident.issuer == "https://sarathi.bhiv.internal/authority"
    assert ident.is_tantra_verified is True
    assert ident.auth_method == "EdDSA"
    assert ident.evaluator_id == "bhiv.cmo.e2e_client.test.v1"
    assert ident.policy_reference == "cmo.intelligence.read@v1"


def test_test_indep_prana_telemetry_skip_guard(tmp_path, monkeypatch):
    from evidence_rag.api import dependencies as deps
    from evidence_rag.record_store import RecordStore
    from evidence_rag.workflow import DecisionWorkflow

    emitted: List[Dict[str, Any]] = []

    class FakePrana:
        def emit_transition(self, event_type, *, entity_id, trace_id, actor, payload=None):
            emitted.append({"event_type": event_type, "entity_id": entity_id, "actor": actor})
            return {"sent": True}

    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "prana_guard_records"))
    wf.ensure_index()
    app = create_app()
    app.dependency_overrides[deps.get_workflow] = lambda: wf
    monkeypatch.setattr("evidence_rag.api.routes.proposals.get_prana_client", lambda: FakePrana())
    monkeypatch.setattr(api_config.api_settings, "environment", "development")
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", False)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", False)

    client = TestClient(app)
    dev_headers = {"Authorization": "Bearer mock-rs256-test-token"}

    try:
        # 1. Authorized non-prod TEST-INDEP-* approve & reject skip PRANA telemetry while preserving state
        for idx, action in enumerate(("approve", "reject"), start=1):
            pid = f"TEST-INDEP-00{idx}"
            wf.record_store.save_record(_sample_record(pid))
            emitted.clear()
            resp = client.post(
                f"/api/v1/proposals/{pid}/{action}",
                headers=dev_headers,
                json={"reviewer_identity": "Samsoorya QA", "decision_notes": "Independent verification"},
            )
            assert resp.status_code == 200
            assert resp.json()["status"] == ("APPROVED" if action == "approve" else "REJECTED")
            assert emitted == []

        # 2. Normal proposal emits PRANA telemetry
        normal_id = "REQ-PROD-001"
        wf.record_store.save_record(_sample_record(normal_id))
        emitted.clear()
        resp_norm = client.post(
            f"/api/v1/proposals/{normal_id}/approve",
            headers=dev_headers,
            json={"reviewer_identity": "Aditi Rao", "decision_notes": "Approved"},
        )
        assert resp_norm.status_code == 200
        assert len(emitted) == 2
        assert emitted[0]["event_type"] == "approval_granted"

        # 3. Production non-admin user cannot bypass PRANA telemetry via TEST-INDEP-* prefix
        priv, pub_pem, jwk = _ed_pair()
        replay_store = JtiReplayStore(str(tmp_path / "prana_prod_bypass.db"))
        monkeypatch.setattr(api_config.api_settings, "environment", "production")
        monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", True)
        monkeypatch.setattr(api_config.api_settings, "auth_jwt_public_key", pub_pem)
        monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", json.dumps({jwk["kid"]: jwk["x"]}))
        monkeypatch.setattr(api_config.api_settings, "sarathi_caller_entitlements_json", json.dumps({"bhiv.cmo.e2e_client.test.v1": ["cmo.gate.approve@v1"]}))
        monkeypatch.setattr(api_config.api_settings, "auth_replay_db_path", str(tmp_path / "prana_prod_bypass.db"))
        reset_jti_replay_store()

        op_tok = _ed_token(
            priv,
            sub="Aditi Rao",
            iss="masterdb-production",
            aud="cmo-agent",
            roles=["operator", "reviewer"],
        )
        bypass_id = "TEST-INDEP-BYPASS-01"
        wf.record_store.save_record(_sample_record(bypass_id))
        emitted.clear()
        resp_bypass = client.post(
            f"/api/v1/proposals/{bypass_id}/approve",
            headers={"Authorization": f"Bearer {op_tok}"},
            json={"reviewer_identity": "Aditi Rao", "decision_notes": "Attempt bypass"},
        )
        assert resp_bypass.status_code == 200
        assert len(emitted) == 2  # Telemetry NOT skipped for non-admin in production
        assert replay_store is not None

        # 4. Authorized Sarathi test evaluator in production CAN skip TEST-INDEP-* telemetry (without roles)
        eval_tok = _ed_token(
            priv,
            kid=jwk["kid"],
            sub="tantra-evaluator",
            iss="https://sarathi.bhiv.internal/authority",
            aud="cmo",
            nbf_offset_s=0,
            exp_offset_s=60,
            extra={
                "sarathi:verdict": "ALLOW",
                "sarathi:evaluator_id": "bhiv.cmo.e2e_client.test.v1",
                "sarathi:policy_reference": "cmo.gate.approve@v1",
                "sarathi:trace_id": "trc-indep-1",
                "sarathi:execution_id": "exec-indep-1",
            },
        )
        auth_test_id = "TEST-INDEP-AUTH-01"
        wf.record_store.save_record(_sample_record(auth_test_id))
        emitted.clear()
        resp_auth_skip = client.post(
            f"/api/v1/proposals/{auth_test_id}/reject",
            headers={"Authorization": f"Bearer {eval_tok}"},
            json={"reviewer_identity": "Samsoorya QA", "decision_notes": "Authorized independent test"},
        )
        assert resp_auth_skip.status_code == 200
        assert resp_auth_skip.json()["status"] == "REJECTED"
        assert emitted == []
    finally:
        app.dependency_overrides.clear()
        reset_jti_replay_store()


def test_cmo_client_remote_workflows_crud_and_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(api_config.api_settings, "environment", "production")
    monkeypatch.setattr(api_config.api_settings, "masterdb_allow_local_fallback", False)
    monkeypatch.setattr(api_config.api_settings, "masterdb_tenant_id", "tenant:cmo_agent")

    seen_headers: List[Dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_headers.append(dict(request.headers))
        if request.url.path == "/cmo/workflows" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            return httpx.Response(201, json={"tenant_id": "tenant:cmo_agent", "version": 1, "record": body["record"]})
        if request.url.path == "/cmo/workflows/REQ-REM-01" and request.method == "GET":
            rec = _sample_record("REQ-REM-01").model_dump(mode="json")
            return httpx.Response(200, json={"tenant_id": "tenant:cmo_agent", "version": 1, "record": rec})
        if request.url.path == "/cmo/workflows/REQ-REM-01" and request.method == "PATCH":
            body = json.loads(request.content.decode("utf-8"))
            rec = _sample_record("REQ-REM-01").model_dump(mode="json")
            rec["status"] = body["status"]
            return httpx.Response(200, json={"tenant_id": "tenant:cmo_agent", "version": 2, "record": rec})
        if request.url.path == "/cmo/workflows" and request.method == "GET":
            return httpx.Response(200, json={"items": [], "count": 0, "next_cursor": None})
        if request.url.path == "/pravah/events":
            return httpx.Response(201, json={"accepted": True})
        return httpx.Response(404)

    adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.blackholeinfiverse.com",
        storage_dir=tmp_path / "rem_wf",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
        allow_local_fallback=False,
    )
    rec = _sample_record("REQ-REM-01")
    saved = adapter.save_record(rec)
    assert saved.request_id == "REQ-REM-01"
    assert adapter._remote_versions["REQ-REM-01"] == 1
    assert any("idempotency-key" in h and h.get("x-tenant-id") == "tenant:cmo_agent" for h in seen_headers)

    fetched = adapter.get_remote_workflow("REQ-REM-01")
    assert fetched["status"] == "OK"
    assert fetched["record"].request_id == "REQ-REM-01"

    listed = adapter.list_remote_workflows(status_filter="AWAITING_APPROVAL")
    assert listed["status"] == "OK"

    rec_upd = _sample_record("REQ-REM-01")
    rec_upd.status = WorkflowStatus.APPROVED
    upd = adapter.update_remote_workflow(rec_upd)
    assert upd["synced"] is True
    assert upd["version"] == 2


def test_sarathi_authority_rejects_masterdb_audience_and_nonprod_local_failover_reporting(tmp_path, monkeypatch):
    priv, _, jwk = _ed_pair()
    pinned = {jwk["kid"]: jwk["x"]}
    entitlements = {"bhiv.cmo.e2e_client.test.v1": {"cmo.intelligence.read@v1"}}
    replay_store = JtiReplayStore(str(tmp_path / "sarathi_aud.db"))

    # Valid Sarathi authority token with aud='cmo' succeeds
    v15_claims = {
        "sarathi:verdict": "ALLOW",
        "sarathi:evaluator_id": "bhiv.cmo.e2e_client.test.v1",
        "sarathi:policy_reference": "cmo.intelligence.read@v1",
        "sarathi:trace_id": "trc-aud-1",
        "sarathi:execution_id": "exec-aud-1",
    }
    ok_tok = _ed_token(
        priv,
        kid=jwk["kid"],
        iss="https://sarathi.bhiv.internal/authority",
        aud="cmo",
        nbf_offset_s=0,
        exp_offset_s=60,
        extra=v15_claims,
    )
    ident = verify_bearer_token(ok_tok, tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)
    assert ident.issuer == "https://sarathi.bhiv.internal/authority"

    # Sarathi authority token with aud='masterdb' or mixed ['cmo', 'masterdb'] is rejected on CMO path
    bad_aud_tok = _ed_token(
        priv,
        kid=jwk["kid"],
        iss="https://sarathi.bhiv.internal/authority",
        aud="masterdb",
        nbf_offset_s=0,
        exp_offset_s=60,
        extra=v15_claims,
    )
    with pytest.raises(JWTAuthError, match="target audience 'cmo'"):
        verify_bearer_token(bad_aud_tok, tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)

    mixed_aud_tok = _ed_token(
        priv,
        kid=jwk["kid"],
        iss="https://sarathi.bhiv.internal/authority",
        aud=["cmo", "masterdb"],
        nbf_offset_s=0,
        exp_offset_s=60,
        extra=v15_claims,
    )
    with pytest.raises(JWTAuthError, match="target audience 'cmo'"):
        verify_bearer_token(mixed_aud_tok, tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)

    # Atomic JTI replay protection remains active throughout the 5s Sarathi clock-skew acceptance window
    skew_tok = _ed_token(
        priv,
        kid=jwk["kid"],
        iss="https://sarathi.bhiv.internal/authority",
        aud="cmo",
        iat_offset_s=-62,
        nbf_offset_s=-62,
        exp_offset_s=-2,
        jti="jti-clock-skew-window-1",
        extra=v15_claims,
    )
    verify_bearer_token(skew_tok, tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)
    with pytest.raises(JWTReplayError, match="replay"):
        verify_bearer_token(skew_tok, tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)

    # Non-production local RecordStore failover preserves records.json without claiming remote persistence
    monkeypatch.setattr(api_config.api_settings, "environment", "development")
    monkeypatch.setattr(api_config.api_settings, "masterdb_allow_local_fallback", True)

    def _unreachable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("MasterDB offline", request=request)

    adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.blackholeinfiverse.com",
        storage_dir=tmp_path / "dev_failover",
        http_client=httpx.Client(transport=httpx.MockTransport(_unreachable)),
        allow_local_fallback=True,
    )
    rec = _sample_record("REQ-FAILOVER-01")
    saved = adapter.save_record(rec)
    assert saved.request_id == "REQ-FAILOVER-01"
    assert (tmp_path / "dev_failover" / "records.json").exists()
    assert adapter.last_remote_workflow_sync["synced"] is False


def test_sarathi_v15_contract_pinned_keys_no_roles_and_entitlements(tmp_path):
    priv, _, jwk = _ed_pair()
    pinned = {jwk["kid"]: jwk["x"]}
    entitlements = {"bhiv.cmo.e2e_client.test.v1": {"cmo.gate.approve@v1"}}
    replay_store = JtiReplayStore(str(tmp_path / "sarathi_v15.db"))
    now = datetime.now(timezone.utc)

    def _sarathi_v15_tok(**overrides):
        claims: Dict[str, Any] = {
            "iss": "https://sarathi.bhiv.internal/authority",
            "aud": "cmo",
            "sub": "f1bcc56c-8c43-1545-6fbd-09a5c1aea680",
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(seconds=60),
            "jti": f"jti-{uuid.uuid4().hex}",
            "sarathi:verdict": "ALLOW",
            "sarathi:evaluator_id": "bhiv.cmo.e2e_client.test.v1",
            "sarathi:policy_reference": "cmo.gate.approve@v1",
            "sarathi:trace_id": "trc-v15-01",
            "sarathi:execution_id": "exec-v15-01",
        }
        claims.update(overrides)
        kid = claims.pop("_kid", jwk["kid"])
        return jwt.encode(claims, priv, algorithm="EdDSA", headers={"kid": kid} if kid else None)

    # 1. Valid Sarathi v1.5 token without `roles`, verified strictly via pinned kid -> x
    tok = _sarathi_v15_tok()
    ident = verify_bearer_token(
        tok,
        tantra_eddsa_only=True,
        pinned_keys=pinned,
        caller_entitlements=entitlements,
        replay_store=replay_store,
        required_policy="cmo.gate.approve@v1",
    )
    assert ident.actor_type == "machine"
    assert ident.roles == []
    assert ident.evaluator_id == "bhiv.cmo.e2e_client.test.v1"
    assert ident.policy_reference == "cmo.gate.approve@v1"
    assert ident.trace_id == "trc-v15-01"
    assert ident.execution_id == "exec-v15-01"

    # 2. Unpinned kid is rejected
    with pytest.raises(JWTAuthError, match="pinned Sarathi key"):
        verify_bearer_token(_sarathi_v15_tok(_kid="unknown-kid"), tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)

    # 3. Lowercase 'allow' verdict is rejected (must be exact 'ALLOW')
    with pytest.raises(JWTAuthError, match="exact 'ALLOW'"):
        verify_bearer_token(_sarathi_v15_tok(**{"sarathi:verdict": "allow"}), tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)

    # 4. Unknown evaluator_id or unentitled policy_reference is rejected
    with pytest.raises(JWTAuthError, match="entitled caller"):
        verify_bearer_token(_sarathi_v15_tok(**{"sarathi:evaluator_id": "unknown.caller"}), tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)
    with pytest.raises(JWTAuthError, match="not entitled to policy_reference"):
        verify_bearer_token(_sarathi_v15_tok(**{"sarathi:policy_reference": "cmo.execution.handoff@v1"}), tantra_eddsa_only=True, pinned_keys=pinned, caller_entitlements=entitlements, replay_store=replay_store)

    # 5. Excessive lifetime (>60s) and nbf != iat are rejected
    with pytest.raises(JWTAuthError, match="lifetime exceeds"):
        verify_bearer_token(_sarathi_v15_tok(exp=now + timedelta(seconds=61)), tantra_eddsa_only=True, pinned_keys=pinned, replay_store=replay_store)
    with pytest.raises(JWTAuthError, match="nbf' must equal 'iat'"):
        verify_bearer_token(_sarathi_v15_tok(nbf=now - timedelta(seconds=5)), tantra_eddsa_only=True, pinned_keys=pinned, replay_store=replay_store)


def test_sarathi_section6_route_policy_matrix_e2e(tmp_path, monkeypatch):
    from evidence_rag.api import dependencies as deps
    from evidence_rag.record_store import RecordStore
    from evidence_rag.workflow import DecisionWorkflow

    priv, _, jwk = _ed_pair()
    pinned_json = json.dumps({jwk["kid"]: jwk["x"]})
    # Exact Section 4 entitlements (cmo.gate.approve@v1 and cmo.execution.handoff@v1 omitted)
    ent_json = json.dumps({
        "bhiv.cmo.e2e_client.test.v1": [
            "cmo.intelligence.read@v1",
            "cmo.artha.read@v1",
            "cmo.ops.plan@v1",
            "cmo.proposal.evaluate@v1",
        ]
    })

    monkeypatch.setattr(api_config.api_settings, "environment", "production")
    monkeypatch.setattr(api_config.api_settings, "auth_enabled", True)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", True)
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", True)
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_issuers", "https://sarathi.bhiv.internal/authority")
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_audiences", "cmo")
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", pinned_json)
    monkeypatch.setattr(api_config.api_settings, "sarathi_caller_entitlements_json", ent_json)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_db_path", str(tmp_path / "sec6_replay.db"))
    reset_jti_replay_store()

    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "sec6_records"))
    wf.ensure_index()
    app = create_app()
    app.dependency_overrides[deps.get_workflow] = lambda: wf
    client = TestClient(app)

    def _mint(policy_ref: str, *, offset_s: int = 0) -> str:
        now = datetime.now(timezone.utc) + timedelta(seconds=offset_s)
        claims = {
            "iss": "https://sarathi.bhiv.internal/authority",
            "aud": "cmo",
            "sub": f"dec-{uuid.uuid4().hex[:8]}",
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(seconds=60),
            "jti": f"jti-{uuid.uuid4().hex}",
            "sarathi:verdict": "ALLOW",
            "sarathi:evaluator_id": "bhiv.cmo.e2e_client.test.v1",
            "sarathi:policy_reference": policy_ref,
            "sarathi:trace_id": "trc-sec6",
            "sarathi:execution_id": "exec-sec6",
        }
        return jwt.encode(claims, priv, algorithm="EdDSA", headers={"kid": jwk["kid"]})

    try:
        # 1. Read route with cmo.intelligence.read@v1 -> 200
        r1 = client.get("/api/v1/dashboard/kpis", headers={"Authorization": f"Bearer {_mint('cmo.intelligence.read@v1')}"})
        assert r1.status_code == 200

        # 2. POST /tasks with cmo.ops.plan@v1 -> 201
        tok_ops = _mint("cmo.ops.plan@v1")
        r2 = client.post(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {tok_ops}"},
            json={
                "title": "Sarathi E2E Task",
                "description": "Verify Sarathi cmo.ops.plan@v1 route authorization.",
                "owner": "Pratik Bhuwad",
                "department": "Marketing",
            },
        )
        assert r2.status_code == 201

        # 3. Same token sent a second time to the same route -> 401 replay
        r3 = client.post(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {tok_ops}"},
            json={
                "title": "Sarathi E2E Task Replay",
                "description": "Verify single-use JTI replay returns 401.",
                "owner": "Pratik Bhuwad",
                "department": "Marketing",
            },
        )
        assert r3.status_code == 401

        # 4. POST /tasks with cmo.intelligence.read@v1 -> 403 policy mismatch
        r4 = client.post(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {_mint('cmo.intelligence.read@v1')}"},
            json={
                "title": "Wrong Policy Task",
                "description": "Verify policy mismatch returns 403.",
                "owner": "Pratik Bhuwad",
                "department": "Marketing",
            },
        )
        assert r4.status_code == 403

        # 5. POST /proposals/evaluate with cmo.proposal.evaluate@v1 -> 200
        r5 = client.post(
            "/api/v1/proposals/evaluate",
            headers={"Authorization": f"Bearer {_mint('cmo.proposal.evaluate@v1')}"},
            json={
                "title": "LinkedIn Enterprise Q4",
                "proposal_text": "Launch a $10,000 LinkedIn sponsored content campaign.",
                "channel": "LinkedIn",
                "requested_budget": 10000.0,
            },
        )
        assert r5.status_code == 200
        prop_id = r5.json()["request_id"]

        # 6. Approve with cmo.gate.approve@v1 (omitted from entitlements) -> 403 not entitled
        r6 = client.post(
            f"/api/v1/proposals/{prop_id}/approve",
            headers={"Authorization": f"Bearer {_mint('cmo.gate.approve@v1')}"},
            json={"reviewer_identity": "Pratik Bhuwad", "decision_notes": "Should be 403"},
        )
        assert r6.status_code == 403

        # 7. POST /execution/execute with cmo.execution.handoff@v1 -> 403 not entitled
        r7 = client.post(
            "/api/v1/execution/execute",
            headers={"Authorization": f"Bearer {_mint('cmo.execution.handoff@v1')}"},
            json={"proposal_id": prop_id, "action": "cmo_dry_run"},
        )
        assert r7.status_code == 403

        # 8. Token used after 65 seconds -> 401 expired
        r8 = client.get(
            "/api/v1/dashboard/kpis",
            headers={"Authorization": f"Bearer {_mint('cmo.intelligence.read@v1', offset_s=-66)}"},
        )
        assert r8.status_code == 401

        # 9. Token with 1 character changed in signature payload -> 401
        valid_tok = _mint("cmo.intelligence.read@v1")
        tampered = valid_tok[:-5] + ("A" if valid_tok[-5] != "A" else "B") + valid_tok[-4:]
        r9 = client.get("/api/v1/dashboard/kpis", headers={"Authorization": f"Bearer {tampered}"})
        assert r9.status_code == 401
    finally:
        app.dependency_overrides.clear()
        reset_jti_replay_store()


def test_sarathi_http_routes_single_verify_policy_and_auth_token_guard(tmp_path, monkeypatch):
    from evidence_rag.api import dependencies as deps
    from evidence_rag.api.cmo_ops_store import CMOOpsStore

    priv, _, jwk = _ed_pair()
    pinned_json = json.dumps({jwk["kid"]: jwk["x"]})
    entitlements_json = json.dumps({
        "bhiv.cmo.e2e_client.test.v1": ["cmo.ops.plan@v1", "cmo.intelligence.read@v1"],
    })
    replay_db = str(tmp_path / "http_sarathi_replay.db")
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", True)
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", True)
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", pinned_json)
    monkeypatch.setattr(api_config.api_settings, "sarathi_caller_entitlements_json", entitlements_json)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_db_path", replay_db)
    reset_jti_replay_store()

    app = create_app()
    app.dependency_overrides[deps.get_ops_store] = lambda: CMOOpsStore(data_dir=tmp_path / "ops")
    client = TestClient(app)

    now = datetime.now(timezone.utc)

    def _make_http_tok(policy: str) -> str:
        return jwt.encode(
            {
                "iss": "https://sarathi.bhiv.internal/authority",
                "aud": "cmo",
                "sub": "bhiv.cmo.e2e_client.test.v1",
                "iat": now,
                "nbf": now,
                "exp": now + timedelta(seconds=60),
                "jti": f"jti-http-{uuid.uuid4().hex}",
                "sarathi:verdict": "ALLOW",
                "sarathi:evaluator_id": "bhiv.cmo.e2e_client.test.v1",
                "sarathi:policy_reference": policy,
            },
            priv,
            algorithm="EdDSA",
            headers={"kid": jwk["kid"]},
        )

    try:
        # B2: cmo_ops write route verifies token ONCE (201) and rejects replay (401)
        ops_tok = _make_http_tok("cmo.ops.plan@v1")
        task_payload = {
            "title": "Sarathi B2 Test Task",
            "description": "Verify single-use JTI succeeds on cmo_ops write route.",
            "owner": "CMO Ops",
            "department": "Marketing",
            "due_date": "2026-12-31",
        }
        ok_resp = client.post("/api/v1/tasks", headers={"Authorization": f"Bearer {ops_tok}"}, json=task_payload)
        assert ok_resp.status_code == 201, ok_resp.text
        replay_resp = client.post("/api/v1/tasks", headers={"Authorization": f"Bearer {ops_tok}"}, json=task_payload)
        assert replay_resp.status_code == 401

        # M2: token with wrong policy_reference is refused with 403
        read_tok = _make_http_tok("cmo.intelligence.read@v1")
        forbidden_resp = client.post("/api/v1/tasks", headers={"Authorization": f"Bearer {read_tok}"}, json=task_payload)
        assert forbidden_resp.status_code == 403

        # M5: POST /auth/token requires authentication
        unauth_token_resp = client.post("/api/v1/auth/token", json={"actor": "CMO_AGENT"})
        assert unauth_token_resp.status_code == 401
    finally:
        app.dependency_overrides.clear()
        reset_jti_replay_store()


def test_p0_dev_token_revoked_and_role_permissions_enforced(tmp_path, monkeypatch):
    from evidence_rag.api import dependencies as deps
    from evidence_rag.record_store import RecordStore
    from evidence_rag.workflow import DecisionWorkflow

    priv, pub_pem, _ = _ed_pair()
    replay_db = str(tmp_path / "role_perms_replay.db")
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", False)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", False)
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_public_key", pub_pem)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_db_path", replay_db)
    reset_jti_replay_store()

    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "role_perms_records"))
    wf.ensure_index()
    wf.record_store.save_record(_sample_record("REQ-ROLE-01"))

    app = create_app()
    app.dependency_overrides[deps.get_workflow] = lambda: wf
    client = TestClient(app)

    try:
        # 1. Public /auth/session never issues development token
        sess = client.get("/api/v1/auth/session")
        assert sess.status_code == 200
        assert sess.json()["token"] is None
        assert sess.json()["mode"] == "tantra_auth_required"

        # 2. cmo-session-dev-token is revoked even in non-strict mode
        revoked = client.get("/api/v1/dashboard/kpis", headers={"Authorization": "Bearer cmo-session-dev-token"})
        assert revoked.status_code == 401

        # 3. viewer role is denied cmo:propose and cmo:approve (403)
        viewer_tok = _ed_token(priv, sub="Viewer User", iss="masterdb-production", roles=["viewer"])
        prop_payload = {
            "proposal_id": "REQ-ROLE-NEW-01",
            "title": "LinkedIn Q4",
            "proposal_text": "Run LinkedIn Ads within approved budget.",
            "requested_budget": 10000.0,
        }
        v_prop = client.post("/api/v1/proposals/evaluate", headers={"Authorization": f"Bearer {viewer_tok}"}, json=prop_payload)
        assert v_prop.status_code == 403
        v_app = client.post(
            "/api/v1/proposals/REQ-ROLE-01/approve",
            headers={"Authorization": f"Bearer {viewer_tok}"},
            json={"reviewer_identity": "Viewer User", "decision_notes": "Attempt"},
        )
        assert v_app.status_code == 403

        # 4. operator role can propose (200) but is denied cmo:approve (403)
        op_tok = _ed_token(priv, sub="Operator User", iss="masterdb-production", roles=["operator"])
        o_prop = client.post("/api/v1/proposals/evaluate", headers={"Authorization": f"Bearer {op_tok}"}, json=prop_payload)
        assert o_prop.status_code == 200
        o_app = client.post(
            "/api/v1/proposals/REQ-ROLE-01/approve",
            headers={"Authorization": f"Bearer {op_tok}"},
            json={"reviewer_identity": "Operator User", "decision_notes": "Attempt"},
        )
        assert o_app.status_code == 403
    finally:
        app.dependency_overrides.clear()
        reset_jti_replay_store()
