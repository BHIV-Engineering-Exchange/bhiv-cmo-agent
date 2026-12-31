"""Security and negative tests for CMO outbound Sarathi EdDSA auth, NF2, NF4, and cross-audience blocking."""
from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import json
import uuid

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
import httpx
import jwt
import pytest

from evidence_rag.api import config as api_config
from evidence_rag.api import dependencies as deps
from evidence_rag.api.app import create_app
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter
from evidence_rag.api.sarathi_token_provider import SarathiTokenError, SarathiTokenProvider, build_signed_enforce_request
from evidence_rag.record_store import RecordStore
from evidence_rag.workflow import DecisionWorkflow
from evidence_rag.workflow_schemas import (
    ApprovalDecision,
    RecommendationReport,
    WorkflowRecord,
    WorkflowRequest,
    WorkflowStatus,
)


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _new_ed():
    priv = Ed25519PrivateKey.generate()
    x = _b64u(priv.public_key().public_bytes_raw())
    kid = f"kid-{uuid.uuid4().hex[:8]}"
    return priv, x, kid


def _mint_eddsa(
    priv: Ed25519PrivateKey,
    kid: str,
    *,
    iss: str = "https://sarathi.bhiv.internal/authority",
    aud: str = "masterdb",
    policy_ref: str = "masterdb.cmo.workflows.write@v1",
    verdict: str = "ALLOW",
    evaluator_id: str = "bhiv.cmo.agent.prod.v1",
    ttl_seconds: int = 60,
    nbf_offset: int = 0,
    jti: str | None = None,
) -> str:
    now_i = int(datetime.now(timezone.utc).timestamp())
    return jwt.encode(
        {
            "iss": iss,
            "aud": aud,
            "sub": f"sub-{uuid.uuid4().hex[:8]}",
            "jti": jti or f"jti-{uuid.uuid4().hex}",
            "iat": now_i,
            "nbf": now_i + nbf_offset,
            "exp": now_i + ttl_seconds,
            "sarathi:verdict": verdict,
            "sarathi:evaluator_id": evaluator_id,
            "sarathi:policy_reference": policy_ref,
            "sarathi:trace_id": "trc-cmo-test",
            "sarathi:execution_id": "exec-cmo-test",
        },
        priv,
        algorithm="EdDSA",
        headers={"kid": kid, "typ": "JWT"},
    )


def test_sarathi_token_provider_validates_contract_and_fails_closed():
    priv, _, kid = _new_ed()

    # Valid token
    prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        token_fetcher=lambda pol, aud, trc: _mint_eddsa(priv, kid, policy_ref=pol, aud=aud),
    )
    tok = prov.acquire_token(policy_reference="masterdb.cmo.workflows.write@v1")
    claims = jwt.decode(tok, options={"verify_signature": False})
    assert claims["aud"] == "masterdb"
    assert claims["iss"] == "https://sarathi.bhiv.internal/authority"

    # Reject wrong audience, wrong issuer, overlong TTL, nbf!=iat, DENY verdict
    for bad_fn in (
        lambda pol, aud, trc: _mint_eddsa(priv, kid, policy_ref=pol, aud="cmo"),
        lambda pol, aud, trc: _mint_eddsa(priv, kid, policy_ref=pol, iss="https://evil.invalid"),
        lambda pol, aud, trc: _mint_eddsa(priv, kid, policy_ref=pol, ttl_seconds=61),
        lambda pol, aud, trc: _mint_eddsa(priv, kid, policy_ref=pol, nbf_offset=1),
        lambda pol, aud, trc: _mint_eddsa(priv, kid, policy_ref=pol, verdict="DENY"),
    ):
        bad_prov = SarathiTokenProvider(enforce_url="https://sarathi.test/sarathi/enforce", token_fetcher=bad_fn)
        with pytest.raises(SarathiTokenError):
            bad_prov.acquire_token(policy_reference="masterdb.cmo.workflows.write@v1")

    # Unreachable Sarathi HTTP fails closed
    def fail_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sarathi down")

    http_prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        http_client=httpx.Client(transport=httpx.MockTransport(fail_handler)),
    )
    with pytest.raises(SarathiTokenError, match="unreachable"):
        http_prov.acquire_token(policy_reference="masterdb.cmo.workflows.write@v1")


def test_fresh_jti_per_retry_and_no_cross_audience_forwarding(tmp_path):
    priv, _, kid = _new_ed()
    seen_jtis = []
    seen_idems = []
    attempts = {"count": 0}

    def mdb_handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        auth = request.headers.get("authorization", "")
        tok = auth.split(" ", 1)[1]
        claims = jwt.decode(tok, options={"verify_signature": False})
        seen_jtis.append(claims["jti"])
        seen_idems.append(request.headers.get("idempotency-key"))
        assert claims["aud"] == "masterdb"
        if attempts["count"] == 1:
            return httpx.Response(503, json={"detail": "transient"})
        return httpx.Response(200, json={"tenant_id": "t1", "version": 1, "record": {}})

    prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        token_fetcher=lambda pol, aud, trc: _mint_eddsa(priv, kid, policy_ref=pol, aud=aud),
    )
    adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.test",
        storage_dir=tmp_path,
        http_client=httpx.Client(transport=httpx.MockTransport(mdb_handler)),
        token_provider=prov,
        max_retries=2,
    )

    # Pass an incoming aud=cmo token as bearer_token; must NOT be forwarded
    cmo_tok = _mint_eddsa(priv, kid, aud="cmo", policy_ref="cmo.intelligence.read@v1")
    now_iso = datetime.now(timezone.utc).isoformat()
    rec = WorkflowRecord(
        request_id="REQ-RETRY-01",
        trace_id="TRC-RETRY-01",
        status=WorkflowStatus.AWAITING_APPROVAL,
        created_at=now_iso,
        updated_at=now_iso,
        request=WorkflowRequest(
            request_id="REQ-RETRY-01",
            title="Retry Test",
            proposal_text="Test fresh JTI on retry",
            department="Marketing",
        ),
    )
    res = adapter.create_remote_workflow(rec, bearer_token=cmo_tok, idempotency_key="idem-retry-1")
    assert res["synced"] is True
    assert len(seen_jtis) == 2
    assert seen_jtis[0] != seen_jtis[1]
    assert seen_idems[0] == seen_idems[1] == "idem-retry-1"


def test_non_prod_cross_audience_forwarding_blocked(tmp_path):
    priv, _, kid = _new_ed()
    cmo_tok = _mint_eddsa(priv, kid, aud="cmo", policy_ref="cmo.intelligence.read@v1")
    adapter = MasterDBPersistenceAdapter(base_url="https://kosha.test", storage_dir=tmp_path)
    assert adapter.resolve_auth_token(bearer_token=cmo_tok) is None


def test_nf2_validate_records_and_replay_reject_read_policy_and_nf4_finalized_immutable(tmp_path, monkeypatch):
    priv, x, kid = _new_ed()
    monkeypatch.setattr(api_config.api_settings, "environment", "staging")
    monkeypatch.setattr(api_config.api_settings, "auth_enabled", True)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", True)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_protection_enabled", False)
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", json.dumps({kid: x}))
    monkeypatch.setattr(
        api_config.api_settings,
        "sarathi_caller_entitlements_json",
        json.dumps({"bhiv.cmo.e2e_client.test.v1": ["cmo.intelligence.read@v1", "cmo.proposal.evaluate@v1"]}),
    )

    store = RecordStore(storage_dir=tmp_path / "wf")
    wf = DecisionWorkflow(record_store=store)
    wf.ensure_index()
    app = create_app()
    app.dependency_overrides[deps.get_workflow] = lambda: wf
    client = TestClient(app)

    read_tok = _mint_eddsa(priv, kid, aud="cmo", evaluator_id="bhiv.cmo.e2e_client.test.v1", policy_ref="cmo.intelligence.read@v1")
    # NF2: validate-records with emit_pravah_event=True must reject read policy -> 403
    r_val = client.post(
        "/api/v1/masterdb/validate-records",
        headers={"Authorization": f"Bearer {read_tok}"},
        json={"records": [], "emit_pravah_event": True},
    )
    assert r_val.status_code == 403

    # NF2: /proposals/{id}/replay must reject read policy -> 403
    r_rep = client.post(
        "/api/v1/proposals/REQ-MISSING/replay",
        headers={"Authorization": f"Bearer {read_tok}"},
    )
    assert r_rep.status_code == 403

    # NF4: Finalized APPROVED record cannot be overwritten via /proposals/evaluate -> 409
    now_iso = datetime.now(timezone.utc).isoformat()
    final_rec = WorkflowRecord(
        request_id="REQ-FINAL-IMMUT-1",
        trace_id="TRC-FINAL-1",
        status=WorkflowStatus.APPROVED,
        created_at=now_iso,
        updated_at=now_iso,
        request=WorkflowRequest(
            request_id="REQ-FINAL-IMMUT-1",
            title="Finalized",
            proposal_text="Already approved campaign",
            department="Marketing",
        ),
        recommendation=None,
        approval=ApprovalDecision(
            request_id="REQ-FINAL-IMMUT-1",
            decision="APPROVED",
            reviewer="Pratik",
            decision_notes="Final",
        ),
    )
    store.save_record(final_rec)

    eval_tok = _mint_eddsa(priv, kid, aud="cmo", evaluator_id="bhiv.cmo.e2e_client.test.v1", policy_ref="cmo.proposal.evaluate@v1")
    r_ov = client.post(
        "/api/v1/proposals/evaluate",
        headers={"Authorization": f"Bearer {eval_tok}"},
        json={
            "proposal_id": "REQ-FINAL-IMMUT-1",
            "title": "Overwrite attempt",
            "proposal_text": "Attempt to overwrite approved proposal",
            "department": "Marketing",
        },
    )
    assert r_ov.status_code == 409

    # Direct RecordStore.save_record must also reject status overwrite
    with pytest.raises(ValueError, match="already finalized"):
        store.save_record(final_rec.model_copy(update={"status": WorkflowStatus.AWAITING_APPROVAL}))


def test_contract_v15_11_field_decision_and_signed_request_headers():
    import hashlib
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    seed = hashlib.sha256(b"sarathi-nonprod-request-signing-test-vector-v1").digest()
    req_priv = Ed25519PrivateKey.from_private_bytes(seed)
    dec_priv, _, _ = _new_ed()

    body_bytes, headers, meta = build_signed_enforce_request(
        evaluator_id="bhiv.cmo.agent.dev.v1",
        issuer_id="nonprod-sample-core",
        policy_reference="masterdb.read@v1",
        trace_id="trc-v15-01",
        method="GET",
        path="/tantra/capabilities/cap-cmo-marketing-intelligence",
        decision_private_key=dec_priv,
        request_private_key=req_priv,
        nonce="nonprod-sample-nonce-0001",
        timestamp_rfc3339="2026-11-19T03:34:15Z",
        call_id="call-0001",
        execution_id="exec-0001",
    )
    parsed = json.loads(body_bytes.decode("utf-8"))
    assert list(parsed.keys()) == sorted(parsed.keys())
    assert len(parsed) == 11
    assert set(parsed.keys()) == {
        "schema_version", "trace_id", "input_hash", "decision_id", "decision_hash",
        "verdict", "policy_reference", "evaluator_id", "enforcement_binding", "timestamp", "signature",
    }
    assert headers["Content-Type"] == "application/json"
    assert headers["X-Sarathi-Token-Audience"] == "masterdb"
    assert headers["X-Sarathi-Sig-Algorithm"] == "ed25519"
    assert headers["X-Sarathi-Execution-ID"] == "exec-0001"
    assert headers["X-Sarathi-Trace-ID"] == "trc-v15-01"

    # Verify request signature with 0x1E separator and padded standard base64
    msg = (
        body_bytes
        + b"\x1e"
        + b"nonprod-sample-nonce-0001"
        + b"\x1e"
        + b"2026-11-19T03:34:15Z"
        + b"\x1e"
        + b"nonprod-sample-core"
    )
    pub = Ed25519PublicKey.from_public_bytes(req_priv.public_key().public_bytes_raw())
    pub.verify(base64.b64decode(headers["X-Sarathi-Body-Signature"]), msg)

    # Verify 200 without capability_token_jwt fails closed
    def no_jwt_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"decision_id": meta["decision_id"]})

    prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        http_client=httpx.Client(transport=httpx.MockTransport(no_jwt_handler)),
    )
    with pytest.raises(SarathiTokenError, match="capability_token_jwt"):
        prov.acquire_token(policy_reference="masterdb.read@v1", trace_id="trc-v15-01")


def test_multi_request_token_acquisition_for_capability_and_intelligence(tmp_path):
    priv, _, kid = _new_ed()
    calls = []

    def token_fetcher(policy: str, aud: str, trc: str | None) -> str:
        tok = _mint_eddsa(priv, kid, policy_ref=policy, aud=aud)
        jti = jwt.decode(tok, options={"verify_signature": False})["jti"]
        calls.append((policy, jti))
        return tok

    def mdb_handler(request: httpx.Request) -> httpx.Response:
        p = request.url.path
        if p == "/tantra/capabilities/cap-cmo-marketing-intelligence":
            return httpx.Response(200, json={"capability_id": "cap-cmo-marketing-intelligence"})
        if p == "/tantra/capabilities/cap-cmo-marketing-intelligence/contract":
            return httpx.Response(200, json={"contract_version": "1.0.0"})
        if p == "/tantra/access/request":
            return httpx.Response(200, json={"authorized": True, "access_token": "gt-1", "request_id": "r-1"})
        if p == "/tantra/capabilities/cap-cmo-marketing-intelligence/retrieve":
            return httpx.Response(200, json={"data": {"records": []}, "trace_id": "trc-1", "request_id": "r-1"})
        return httpx.Response(404)

    prov = SarathiTokenProvider(enforce_url="https://sarathi.test/sarathi/enforce", token_fetcher=token_fetcher)
    adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.test",
        storage_dir=tmp_path,
        http_client=httpx.Client(transport=httpx.MockTransport(mdb_handler)),
        token_provider=prov,
    )

    cap_res = adapter.get_capability_contract()
    assert cap_res["status"] == "OK"
    intel_res = adapter.fetch_marketing_intelligence()
    assert intel_res["status"] == "RETRIEVED"

    assert len(calls) == 4
    assert [c[0] for c in calls] == [
        "masterdb.capabilities.read@v1",
        "masterdb.capabilities.read@v1",
        "masterdb.tantra.access.request@v1",
        "masterdb.tantra.retrieve@v1",
    ]
    assert len({c[1] for c in calls}) == 4


def test_trace_id_validation_and_prod_pinned_key_isolation(monkeypatch):
    dec_priv, _, _ = _new_ed()
    # Reject invalid or >128-char trace_id
    with pytest.raises(SarathiTokenError, match="Invalid trace_id"):
        build_signed_enforce_request(
            evaluator_id="bhiv.cmo.agent.dev.v1",
            issuer_id="bhiv.cmo.agent.dev.v1",
            policy_reference="masterdb.read@v1",
            trace_id="bad trace\nwith spaces",
            method="GET",
            path="/tantra/capabilities",
            decision_private_key=dec_priv,
        )
    with pytest.raises(SarathiTokenError, match="Invalid trace_id"):
        build_signed_enforce_request(
            evaluator_id="bhiv.cmo.agent.dev.v1",
            issuer_id="bhiv.cmo.agent.dev.v1",
            policy_reference="masterdb.read@v1",
            trace_id="a" * 129,
            method="GET",
            path="/tantra/capabilities",
            decision_private_key=dec_priv,
        )

    # Production pinned key (34c9360e...) rejects throwaway/unknown kid when verify_pinned_signature=True
    prod_kid = "34c9360e7c217c451550d82a78a2321fbe219e4e8ca7abedbabd64428ec4b164"
    prod_x = "-n20blueFa_FLURCtxozlATby0PqafpgQy7b4cR-V8I"
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", json.dumps({prod_kid: prod_x}))
    test_priv, _, test_kid = _new_ed()
    prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        token_fetcher=lambda pol, aud, trc: _mint_eddsa(test_priv, test_kid, policy_ref=pol, aud=aud),
        verify_pinned_signature=True,
    )
    with pytest.raises(SarathiTokenError, match="unknown kid"):
        prov.acquire_token(policy_reference="masterdb.read@v1")

    # Missing pinned key config fails closed
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", "")
    with pytest.raises(SarathiTokenError, match="SARATHI_PINNED_KEYS_JSON cannot be empty"):
        prov.acquire_token(policy_reference="masterdb.read@v1")
