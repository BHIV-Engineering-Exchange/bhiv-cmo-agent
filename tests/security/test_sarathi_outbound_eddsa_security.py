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
from evidence_rag.api.sarathi_token_provider import (
    SARATHI_APPROVED_ISSUER,
    SARATHI_MASTERDB_AUDIENCE,
    SarathiTokenError,
    SarathiTokenProvider,
    build_canonical_body_bytes,
    build_decision_signing_bytes,
    build_signed_enforce_request,
    compute_decision_hash,
    compute_decision_id,
    sign_enforce_request,
)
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
    trace_id: str = "trc-cmo-test",
    execution_id: str = "exec-cmo-test",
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
            "sarathi:trace_id": trace_id,
            "sarathi:execution_id": execution_id,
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

    dec_priv, _, _ = _new_ed()
    req_priv, _, _ = _new_ed()
    http_prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        api_key="test-api-key",
        decision_private_key=dec_priv.private_bytes_raw().hex(),
        signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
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
        api_key="test-api-key",
        decision_private_key=dec_priv.private_bytes_raw().hex(),
        signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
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
        "masterdb.read@v1",
        "masterdb.read@v1",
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


def test_a2_official_signing_vectors_through_cmo_helpers():
    import hashlib
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    decision = {
        "schema_version": "tantra.decision.v1",
        "trace_id": "nonprod-sample-trace-0001",
        "input_hash": "93c4270cc07bf81e1d902036cda7f3f5d14f4ff6afd88f7a68776b39b0c49557",
        "decision_id": "f1bcc56c-8c43-1545-6fbd-09a5c1aea680",
        "decision_hash": "54c371c5c11003e73b5fc27edfe7ed4bc9f175478795839cb081e640c99f122a",
        "verdict": "ALLOW",
        "policy_reference": "nonprod.sample.policy@v1",
        "evaluator_id": "bhiv.nonprod.sample_evaluator.dev.v1",
        "enforcement_binding": "CLEARED:nonprod sample - NOT a production decision",
        "timestamp": "2026-11-19T03:34:13.2066199Z",
        "signature": {
            "alg": "Ed25519",
            "key_id": "bhiv.nonprod.sample_evaluator.dev.v1#ed25519-nonprod-sample-0001",
            "encoding": "base64url_no_pad",
            "value": "WxmxtxFruXsBiN_OzyUsY9fBbIZwvWcTT2zfO7SmOPJAEzxTlyN9OXy9Jugs-Um1c99GN44LOM4P00FcjNnVBw",
        },
    }

    assert (
        compute_decision_hash(
            trace_id=decision["trace_id"],
            input_hash=decision["input_hash"],
            policy_reference=decision["policy_reference"],
            evaluator_id=decision["evaluator_id"],
        )
        == decision["decision_hash"]
    )
    assert (
        compute_decision_id(
            trace_id=decision["trace_id"],
            input_hash=decision["input_hash"],
            evaluator_id=decision["evaluator_id"],
        )
        == decision["decision_id"]
    )
    _, signing_bytes = build_decision_signing_bytes(
        trace_id=decision["trace_id"],
        input_hash=decision["input_hash"],
        decision_id=decision["decision_id"],
        decision_hash=decision["decision_hash"],
        policy_reference=decision["policy_reference"],
        evaluator_id=decision["evaluator_id"],
        enforcement_binding=decision["enforcement_binding"],
        timestamp_rfc3339=decision["timestamp"],
    )
    dec_pub = Ed25519PublicKey.from_public_bytes(
        bytes.fromhex("33490a5ee7ce06001b3aea05d80b14dd9082b7731f576bcbb732f515edf4c849")
    )
    sig_val = decision["signature"]["value"]
    dec_pub.verify(base64.urlsafe_b64decode(sig_val + ("=" * (-len(sig_val) % 4))), signing_bytes)

    canonical_body = build_canonical_body_bytes(decision)
    assert hashlib.sha256(canonical_body).hexdigest() == "6ee2763dbec8b507bb1f451fa938ae746eebc840c67cc6d6e11b34ac50ce7907"

    seed = hashlib.sha256(b"sarathi-nonprod-request-signing-test-vector-v1").digest()
    req_priv = Ed25519PrivateKey.from_private_bytes(seed)
    sig_b64 = sign_enforce_request(
        canonical_body_bytes=canonical_body,
        nonce="nonprod-sample-nonce-0001",
        timestamp_rfc3339="2026-11-19T03:34:15Z",
        issuer_id="nonprod-sample-core",
        request_private_key=req_priv,
    )
    assert sig_b64 == "37WQ8vomFturWhr2W7N28WedHTxNL4OnoXwSndzk6Wvmb4FqD30aDJSrmbdACZhPaxQzVzpAIaZhj/mCY90pCw=="


def test_a3_real_outbound_http_path_with_mock_transport(tmp_path):
    token_priv, _, token_kid = _new_ed()
    dec_priv, _, _ = _new_ed()
    req_priv, _, _ = _new_ed()

    sarathi_requests = []
    mdb_requests = []

    def sarathi_handler(request: httpx.Request) -> httpx.Response:
        body_json = json.loads(request.content.decode("utf-8"))
        expected_canonical = json.dumps(body_json, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        assert request.content == expected_canonical
        required_headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-API-Key": "test-api-key",
            "X-Sarathi-Issuer-Id": "bhiv.cmo.agent.prod.v1",
            "X-Sarathi-Sig-Algorithm": "ed25519",
            "X-Sarathi-Token-Audience": "masterdb",
        }
        for hk, hv in required_headers.items():
            assert request.headers[hk] == hv
        for hk in ("X-Sarathi-Request-Nonce", "X-Sarathi-Timestamp", "X-Sarathi-Execution-ID", "X-Sarathi-Trace-ID", "X-Sarathi-Body-Signature"):
            assert request.headers.get(hk), f"Missing header {hk}"
        signed_msg = (
            request.content
            + b"\x1e"
            + request.headers["X-Sarathi-Request-Nonce"].encode("utf-8")
            + b"\x1e"
            + request.headers["X-Sarathi-Timestamp"].encode("utf-8")
            + b"\x1e"
            + request.headers["X-Sarathi-Issuer-Id"].encode("utf-8")
        )
        req_priv.public_key().verify(base64.b64decode(request.headers["X-Sarathi-Body-Signature"]), signed_msg)
        sarathi_requests.append((request.headers, body_json))
        tok = _mint_eddsa(
            token_priv,
            token_kid,
            policy_ref=body_json["policy_reference"],
            trace_id=body_json["trace_id"],
            execution_id=request.headers["X-Sarathi-Execution-ID"],
        )
        return httpx.Response(200, json={"capability_token_jwt": tok})

    def mdb_handler(request: httpx.Request) -> httpx.Response:
        mdb_requests.append(request)
        if len(mdb_requests) == 1:
            return httpx.Response(503, json={"detail": "transient"})
        if request.url.path.endswith("/contract"):
            return httpx.Response(200, json={"schema": "1.0"})
        return httpx.Response(200, json={"capability_id": "cap-cmo-marketing-intelligence"})

    prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        evaluator_id="bhiv.cmo.agent.prod.v1",
        issuer_id="bhiv.cmo.agent.prod.v1",
        api_key="test-api-key",
        decision_key_id="bhiv.cmo.agent.prod.v1#k1",
        decision_private_key=dec_priv.private_bytes_raw().hex(),
        signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
        http_client=httpx.Client(transport=httpx.MockTransport(sarathi_handler)),
    )
    adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.test",
        storage_dir=tmp_path,
        http_client=httpx.Client(transport=httpx.MockTransport(mdb_handler)),
        token_provider=prov,
    )
    res = adapter.get_capability_contract(trace_id="TRC-A3-STABLE")
    assert res["status"] == "OK"
    assert len(sarathi_requests) == 3  # 1 initial + 1 retry on 503 + 1 /contract
    nonces = [h["X-Sarathi-Request-Nonce"] for h, _ in sarathi_requests]
    exec_ids = [h["X-Sarathi-Execution-ID"] for h, _ in sarathi_requests]
    dec_ids = [b["decision_id"] for _, b in sarathi_requests]
    dec_hashes = [b["decision_hash"] for _, b in sarathi_requests]
    traces = [h["X-Sarathi-Trace-ID"] for h, _ in sarathi_requests]
    assert len(set(nonces)) == 3
    assert len(set(exec_ids)) == 3
    assert len(set(dec_ids)) == 3
    assert len(set(dec_hashes)) == 3
    assert traces == ["TRC-A3-STABLE"] * 3

    # 409 ERR_TANTRA_REPLAY and 403 fail closed through real MasterDBPersistenceAdapter with zero MasterDB requests
    for code, err_val in ((409, "ERR_TANTRA_REPLAY"), (403, "ERR_INBOUND_DENIED")):
        mdb_before = len(mdb_requests)
        err_prov = SarathiTokenProvider(
            enforce_url="https://sarathi.test/sarathi/enforce",
            api_key="test-api-key",
            decision_private_key=dec_priv.private_bytes_raw().hex(),
            signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
            http_client=httpx.Client(
                transport=httpx.MockTransport(lambda req, c=code, e=err_val: httpx.Response(c, json={"error": e}))
            ),
        )
        err_adapter = MasterDBPersistenceAdapter(
            base_url="https://kosha.test",
            storage_dir=tmp_path,
            http_client=httpx.Client(transport=httpx.MockTransport(mdb_handler)),
            token_provider=err_prov,
        )
        cap_fail = err_adapter.get_capability_contract(trace_id="TRC-ERR-CAP")
        assert cap_fail["status"] == "SARATHI_AUTH_FAILED"
        assert len(mdb_requests) == mdb_before

        now_iso = datetime.now(timezone.utc).isoformat()
        wf_rec = WorkflowRecord(
            request_id=f"REQ-ERR-{code}",
            trace_id=f"TRC-ERR-{code}",
            status=WorkflowStatus.AWAITING_APPROVAL,
            created_at=now_iso,
            updated_at=now_iso,
            request=WorkflowRequest(request_id=f"REQ-ERR-{code}", title="Err", proposal_text="Err", department="Marketing"),
        )
        wf_fail = err_adapter.create_remote_workflow(wf_rec)
        assert wf_fail["synced"] is False
        assert len(mdb_requests) == mdb_before

    # Mismatched trace_id, execution_id, or policy in returned token is rejected
    for bad_field, expected_msg in (("trace", "trace_id mismatch"), ("exec", "execution_id mismatch"), ("policy", "policy_reference mismatch")):
        def mismatch_handler(request: httpx.Request, bf=bad_field) -> httpx.Response:
            body_json = json.loads(request.content.decode("utf-8"))
            tok = _mint_eddsa(
                token_priv,
                token_kid,
                policy_ref="other.policy@v1" if bf == "policy" else body_json["policy_reference"],
                trace_id="wrong-trace" if bf == "trace" else body_json["trace_id"],
                execution_id="wrong-exec" if bf == "exec" else request.headers["X-Sarathi-Execution-ID"],
            )
            return httpx.Response(200, json={"capability_token_jwt": tok})

        mm_prov = SarathiTokenProvider(
            enforce_url="https://sarathi.test/sarathi/enforce",
            api_key="test-api-key",
            decision_private_key=dec_priv.private_bytes_raw().hex(),
            signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
            http_client=httpx.Client(transport=httpx.MockTransport(mismatch_handler)),
        )
        with pytest.raises(SarathiTokenError, match=expected_msg):
            mm_prov.acquire_token(policy_reference="masterdb.read@v1", trace_id="TRC-MM-1")


def test_a4_validate_records_single_auth_with_eddsa_and_replay_protection(tmp_path, monkeypatch):
    priv, x, kid = _new_ed()
    monkeypatch.setattr(api_config.api_settings, "environment", "staging")
    monkeypatch.setattr(api_config.api_settings, "auth_enabled", True)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", True)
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
    r1 = client.post(
        "/api/v1/masterdb/validate-records",
        headers={"Authorization": f"Bearer {read_tok}"},
        json={"records": [], "emit_pravah_event": False},
    )
    assert r1.status_code == 200
    r1_replay = client.post(
        "/api/v1/masterdb/validate-records",
        headers={"Authorization": f"Bearer {read_tok}"},
        json={"records": [], "emit_pravah_event": False},
    )
    assert r1_replay.status_code == 401

    eval_tok = _mint_eddsa(priv, kid, aud="cmo", evaluator_id="bhiv.cmo.e2e_client.test.v1", policy_ref="cmo.proposal.evaluate@v1")
    r2 = client.post(
        "/api/v1/masterdb/validate-records",
        headers={"Authorization": f"Bearer {eval_tok}"},
        json={"records": [], "emit_pravah_event": True},
    )
    assert r2.status_code == 200
    r2_replay = client.post(
        "/api/v1/masterdb/validate-records",
        headers={"Authorization": f"Bearer {eval_tok}"},
        json={"records": [], "emit_pravah_event": True},
    )
    assert r2_replay.status_code == 401


def test_section_c_missing_credentials_and_prod_https_config(monkeypatch):
    dec_priv, _, _ = _new_ed()
    with pytest.raises(SarathiTokenError, match="decision_private_key is required"):
        build_signed_enforce_request(
            evaluator_id="bhiv.cmo.agent.prod.v1",
            issuer_id="bhiv.cmo.agent.prod.v1",
            policy_reference="masterdb.read@v1",
            trace_id="trc-sec-c",
            method="GET",
            path="/tantra/capabilities/cap-1",
            decision_private_key=None,
        )

    prov_missing = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        api_key="",
        decision_private_key=dec_priv.private_bytes_raw().hex(),
        signing_private_key_hex_or_b64="",
    )
    with pytest.raises(SarathiTokenError, match="credentials incomplete"):
        prov_missing.acquire_token(policy_reference="masterdb.read@v1")

    monkeypatch.setattr(api_config.api_settings, "environment", "production")
    monkeypatch.setattr(api_config.api_settings, "auth_enabled", True)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", True)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_protection_enabled", True)
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", json.dumps({"k": "x"}))
    monkeypatch.setattr(api_config.api_settings, "masterdb_url", "https://kosha.blackholeinfiverse.com")
    monkeypatch.setattr(api_config.api_settings, "masterdb_allow_local_fallback", False)
    monkeypatch.setattr(api_config.api_settings, "sarathi_enforce_url", "http://insecure.sarathi.local/sarathi/enforce")
    monkeypatch.setattr(api_config.api_settings, "sarathi_decision_key_id", "")
    monkeypatch.delenv("SARATHI_EVALUATOR_ID", raising=False)
    monkeypatch.delenv("SARATHI_ISSUER_ID", raising=False)
    errs = api_config.validate_runtime_configuration()
    assert any("https://" in e for e in errs)
    assert any("SARATHI_EVALUATOR_ID" in e for e in errs)
    assert any("SARATHI_ISSUER_ID" in e for e in errs)
    assert any("SARATHI_DECISION_KEY_ID" in e for e in errs)

    # Provider itself refuses non-HTTPS Sarathi URL in production before any network call
    req_priv, _, _ = _new_ed()
    prod_http_prov = SarathiTokenProvider(
        enforce_url="http://insecure.sarathi.local/sarathi/enforce",
        api_key="test-api-key",
        decision_private_key=dec_priv.private_bytes_raw().hex(),
        signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
    )
    with pytest.raises(SarathiTokenError, match="https://"):
        prod_http_prov.acquire_token(policy_reference="masterdb.read@v1")


def test_section_c_patch_input_hash_and_error_refusal_logging(tmp_path, monkeypatch):
    import hashlib
    from evidence_rag.api import sarathi_token_provider as stp_mod

    token_priv, _, token_kid = _new_ed()
    dec_priv, _, _ = _new_ed()
    req_priv, _, _ = _new_ed()
    captured = []
    mdb_requests = []
    acquire_calls = []
    call_ids = []

    orig_compute_input_hash = stp_mod.compute_input_hash

    def spy_compute_input_hash(*, method: str, path: str, body_sha256: str = "", call_id: str) -> str:
        call_ids.append(call_id)
        return orig_compute_input_hash(method=method, path=path, body_sha256=body_sha256, call_id=call_id)

    monkeypatch.setattr(stp_mod, "compute_input_hash", spy_compute_input_hash)

    def sarathi_handler(request: httpx.Request) -> httpx.Response:
        body_json = json.loads(request.content.decode("utf-8"))
        captured.append(body_json)
        tok = _mint_eddsa(
            token_priv,
            token_kid,
            policy_ref=body_json["policy_reference"],
            trace_id=body_json["trace_id"],
            execution_id=request.headers["X-Sarathi-Execution-ID"],
        )
        return httpx.Response(200, json={"capability_token_jwt": tok})

    def mdb_handler(request: httpx.Request) -> httpx.Response:
        mdb_requests.append(request)
        return httpx.Response(200, json={"version": 2})

    prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        api_key="test-api-key",
        decision_private_key=dec_priv.private_bytes_raw().hex(),
        signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
        http_client=httpx.Client(transport=httpx.MockTransport(sarathi_handler)),
    )
    orig_acquire = prov.acquire_token

    def spy_acquire_token(**kwargs):
        acquire_calls.append(dict(kwargs))
        return orig_acquire(**kwargs)

    monkeypatch.setattr(prov, "acquire_token", spy_acquire_token)

    adapter = MasterDBPersistenceAdapter(
        base_url="https://kosha.test",
        storage_dir=tmp_path,
        http_client=httpx.Client(transport=httpx.MockTransport(mdb_handler)),
        token_provider=prov,
    )
    now_iso = datetime.now(timezone.utc).isoformat()
    rec = WorkflowRecord(
        request_id="REQ-PATCH-IH",
        trace_id="TRC-PATCH-IH",
        status=WorkflowStatus.APPROVED,
        created_at=now_iso,
        updated_at=now_iso,
        request=WorkflowRequest(request_id="REQ-PATCH-IH", title="Patch", proposal_text="Patch", department="Marketing"),
        approval=ApprovalDecision(request_id="REQ-PATCH-IH", decision="APPROVED", reviewer="Rev", decision_notes="ok", decided_at=now_iso),
    )
    up = adapter.update_remote_workflow(rec, expected_version=1)
    assert up["synced"] is True
    assert len(captured) == 1
    assert len(acquire_calls) == 1
    assert len(mdb_requests) == 1
    assert len(call_ids) == 1

    # Assert exact PATCH binding passed into acquire_token and sent to MasterDB
    assert acquire_calls[0]["method"] == "PATCH"
    assert acquire_calls[0]["path"] == "/cmo/workflows/REQ-PATCH-IH"
    assert acquire_calls[0]["policy_reference"] == "masterdb.cmo.workflows.write@v1"
    assert mdb_requests[0].method == "PATCH"
    assert mdb_requests[0].url.path == "/cmo/workflows/REQ-PATCH-IH"
    outgoing_canonical_bytes = json.dumps(
        json.loads(mdb_requests[0].content.decode("utf-8")),
        separators=(",", ":"),
        sort_keys=True,
        default=str,
    ).encode("utf-8")
    expected_body_sha256 = hashlib.sha256(outgoing_canonical_bytes).hexdigest()
    assert acquire_calls[0]["body_sha256"] == expected_body_sha256
    assert captured[0]["policy_reference"] == "masterdb.cmo.workflows.write@v1"
    assert captured[0]["input_hash"] == orig_compute_input_hash(
        method="PATCH",
        path="/cmo/workflows/REQ-PATCH-IH",
        body_sha256=expected_body_sha256,
        call_id=call_ids[0],
    )

    # Verify refusal logging reads Sarathi's `error` field first
    refuse_prov = SarathiTokenProvider(
        enforce_url="https://sarathi.test/sarathi/enforce",
        api_key="test-api-key",
        decision_private_key=dec_priv.private_bytes_raw().hex(),
        signing_private_key_hex_or_b64=req_priv.private_bytes_raw().hex(),
        http_client=httpx.Client(
            transport=httpx.MockTransport(lambda req: httpx.Response(403, json={"error": "ERR_INBOUND_POLICY_DENIED", "detail": "generic detail"}))
        ),
    )
    logged_msgs = []
    monkeypatch.setattr(stp_mod.logger, "warning", lambda msg, *args: logged_msgs.append(msg % args if args else msg))
    with pytest.raises(SarathiTokenError, match="HTTP 403"):
        refuse_prov.acquire_token(policy_reference="masterdb.read@v1", trace_id="TRC-REF-LOG")
    assert any("error_code=ERR_INBOUND_POLICY_DENIED" in m for m in logged_msgs)
