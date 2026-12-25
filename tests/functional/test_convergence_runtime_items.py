"""Tests for POD-06 runtime /query validation, CMO-P1-14 JWT binding, TANTRA JWKS, PRANA transitions, and benchmark CLI."""
from datetime import datetime, timedelta, timezone
import json
from typing import Any, Dict, List, Tuple
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import httpx
import jwt

from evidence_rag.api import cmo_store, config as api_config, dependencies
from evidence_rag.api.app import create_app
from evidence_rag.api.prana_client import PranaClient
from evidence_rag.api.routes import query as query_route
from evidence_rag.api.security import verify_bearer_token
from evidence_rag.config import REPO_ROOT
from evidence_rag.record_store import RecordStore
from evidence_rag.workflow import DecisionWorkflow


def _make_rsa_jwk_pair(kid: str = "tantra-key-1") -> Tuple[Any, Dict[str, Any]]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk_dict = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    jwk_dict["kid"] = kid
    jwk_dict["use"] = "sig"
    jwk_dict["alg"] = "RS256"
    return private_key, {"keys": [jwk_dict]}


def test_pod06_query_runtime_validation_returns_structured_error_on_failure(tmp_path, monkeypatch) -> None:
    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "pod06_records"))
    wf.ensure_index()
    app = create_app()
    app.dependency_overrides[dependencies.get_workflow] = lambda: wf
    headers = {"Authorization": "Bearer mock-rs256-test-token"}

    try:
        client = TestClient(app)
        # Valid runtime path still emits v1.1.1 and passes runtime contract validation
        ok_resp = client.post(
            "/api/v1/query",
            headers=headers,
            json={"query": "What is the maximum allowable budget allocation for any single Q4 campaign proposal?"},
        )
        assert ok_resp.status_code == 200
        ok_body = ok_resp.json()
        assert ok_body["schema_version"] == "v1.1.1"
        assert ok_body["status"] == "ANSWERED"

        # Simulate a runtime contract validation defect in the constructed response
        monkeypatch.setattr(
            query_route,
            "validate_intelligence_output",
            lambda _payload: {
                "contract_id": "cmo.intelligence_output.v1.1.1",
                "valid": False,
                "error_count": 1,
                "errors": [{"path": "confidence", "message": "synthetic contract failure"}],
            },
        )
        fail_resp = client.post(
            "/api/v1/query",
            headers=headers,
            json={"query": "What is the maximum allowable budget allocation for any single Q4 campaign proposal?"},
        )
        assert fail_resp.status_code == 200
        fail_body = fail_resp.json()
        assert fail_body["schema_version"] == "v1.1.1"
        assert fail_body["status"] == "ERROR"
        assert fail_body["confidence"] is None
        assert fail_body["evidence_ids"] == {"document_ids": [], "chunk_ids": []}
        assert fail_body["error"]["error_code"] == "CONTRACT_VALIDATION_FAILED"
    finally:
        app.dependency_overrides.clear()


def test_tantra_jwks_verification_and_cmo_p1_14_identity_binding(tmp_path, monkeypatch) -> None:
    priv_key, jwks_payload = _make_rsa_jwk_pair(kid="tantra-dev-01")
    now = datetime.now(timezone.utc)
    token_pratik = jwt.encode(
        {
            "sub": "Pratik Bhuwad",
            "roles": ["ecosystem-reader", "operator", "reviewer"],
            "iss": "tantra-sarathi",
            "aud": "masterdb",
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(minutes=20),
        },
        priv_key,
        algorithm="RS256",
        headers={"kid": "tantra-dev-01"},
    )

    # Direct JWKS resolution test (tantra-sarathi + masterdb + ecosystem-reader)
    identity = verify_bearer_token(token_pratik, strict_rs256=True, jwks_payload=jwks_payload)
    assert identity.actor == "Pratik Bhuwad"
    assert "ecosystem-reader" in identity.roles
    assert identity.issuer == "tantra-sarathi"
    assert identity.is_tantra_verified is True

    # Setup strict RS256 app using JWKS endpoint mock via monkeypatch
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", True)
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_public_key", "")
    monkeypatch.setattr(api_config.api_settings, "auth_jwks_url", "http://localhost:3001/.well-known/jwks.json")
    from evidence_rag.api import security as sec_mod
    sec_mod._JWKS_CACHE["http://localhost:3001/.well-known/jwks.json"] = jwks_payload

    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "p1_14_records"))
    wf.ensure_index()
    store = cmo_store.CMOStore(data_dir=tmp_path / "p1_14_gov")
    prana_calls: List[Tuple[str, Dict[str, Any], str]] = []

    def prana_handler(request: httpx.Request) -> httpx.Response:
        prana_calls.append(
            (
                request.headers.get("x-prana-api-key", ""),
                json.loads(request.content.decode("utf-8")),
                request.url.path,
            )
        )
        return httpx.Response(202, json={"accepted": True})

    prana = PranaClient(
        ingest_url="http://163.128.209.18:8103/prana/ingest",
        api_key="test-prana-key-123",
        http_client=httpx.Client(transport=httpx.MockTransport(prana_handler)),
    )
    prev_prana = dependencies._prana_client
    dependencies._prana_client = prana
    app = create_app()
    app.dependency_overrides[dependencies.get_workflow] = lambda: wf
    app.dependency_overrides[cmo_store.get_cmo_store] = lambda: store

    try:
        client = TestClient(app)
        jwt_headers = {"Authorization": f"Bearer {token_pratik}"}

        # Evaluate two proposals (emits cmo_execution_started + state_changed per evaluate)
        for pid in ("REQ-P1-14-OK", "REQ-P1-14-REJ"):
            ev = client.post(
                "/api/v1/proposals/evaluate",
                headers=jwt_headers,
                json={
                    "proposal_id": pid,
                    "title": "Q4 Paid Search Campaign",
                    "proposal_text": "Allocate $15,000 for Paid Search (Google Ads).",
                    "requested_budget": 15000.0,
                    "channel": "Paid Search (Google Ads)",
                },
            )
            assert ev.status_code == 200

        # Mismatched reviewer_identity rejected with 403 Forbidden (CMO-P1-14)
        spoof = client.post(
            "/api/v1/proposals/REQ-P1-14-OK/approve",
            headers=jwt_headers,
            json={"reviewer_identity": "Rupam Patne - Lead", "decision_notes": "Attempted spoof."},
        )
        assert spoof.status_code == 403
        assert "CMO-P1-14" in spoof.json()["detail"]

        # Matching reviewer_identity succeeds and records IDENTITY_BOUND
        ok_app = client.post(
            "/api/v1/proposals/REQ-P1-14-OK/approve",
            headers=jwt_headers,
            json={"reviewer_identity": "Pratik Bhuwad - CMO Product Owner", "decision_notes": "Verified identity match."},
        )
        assert ok_app.status_code == 200
        history_actions = [h.get("action") for h in ok_app.json()["history"]]
        assert "IDENTITY_BOUND" in history_actions

        # Reject also binds identity & emits approval_rejected + completed
        ok_rej = client.post(
            "/api/v1/proposals/REQ-P1-14-REJ/reject",
            headers=jwt_headers,
            json={"reviewer_identity": "Pratik Bhuwad - CMO Product Owner", "decision_notes": "Deferred to Q1."},
        )
        assert ok_rej.status_code == 200

        # 5-Gate governance sign-off also enforces CMO-P1-14
        gate_spoof = client.post(
            "/api/v1/governance/decisions/DEC-001/sign-off",
            headers=jwt_headers,
            json={
                "action": "APPROVED",
                "signer_identity": "Someone Else",
                "signer_role": "CMO",
                "notes": "Attempted mismatched signer.",
            },
        )
        assert gate_spoof.status_code == 403

        # Read-only /query MUST NOT emit any PRANA events
        before_query_count = len(prana_calls)
        q_resp = client.post(
            "/api/v1/query",
            headers=jwt_headers,
            json={"query": "What is the maximum allowable budget allocation for any single Q4 campaign proposal?"},
        )
        assert q_resp.status_code == 200
        assert len(prana_calls) == before_query_count

        # Blocked execution emits execution_failed
        exec_resp = client.post(
            "/api/v1/execution/execute",
            headers=jwt_headers,
            json={"proposal_id": "REQ-P1-14-OK", "action": "PUBLISH_CAMPAIGN"},
        )
        assert exec_resp.status_code == 403

        # PRANA status endpoint never exposes API key
        p_status = client.get("/api/v1/prana/status", headers=jwt_headers).json()
        assert p_status["configured"] is True
        assert "test-prana-key-123" not in json.dumps(p_status)

        emitted_types = [body["event_type"] for _, body, _ in prana_calls]
        assert "cmo_execution_started" in emitted_types
        assert "state_changed" in emitted_types
        assert "approval_granted" in emitted_types
        assert "approval_rejected" in emitted_types
        assert "completed" in emitted_types
        assert "execution_failed" in emitted_types
        assert all(key == "test-prana-key-123" for key, _, _ in prana_calls)
    finally:
        dependencies._prana_client = prev_prana
        app.dependency_overrides.clear()


def test_benchmark_cli_supports_external_queries_and_output(tmp_path) -> None:
    import sys
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import evaluate_cmo_marketing_reproducible as eval_mod

    custom_queries = tmp_path / "abstention_only.json"
    custom_queries.write_text(
        json.dumps([
            {"id": "AB-1", "query": "What is our Q4 competitor pricing in EMEA?", "expected_status": "INSUFFICIENT_EVIDENCE"},
            {"id": "AB-2", "query": "What are the safety procedures for offshore deep-sea oil drilling?", "expected_status": "INSUFFICIENT_EVIDENCE"},
        ]),
        encoding="utf-8",
    )
    out_file = tmp_path / "custom_eval.json"
    eval_mod.main(["--queries", str(custom_queries), "--output", str(out_file)])

    assert out_file.exists()
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["total_queries"] == 2
    assert data["applicable_retrieval_queries"] == 0
    assert data["mean_recall_at_4"] is None
    assert data["abstention_expected_count"] == 2
    assert data["abstention_correct_count"] == 2
    assert data["abstention_accuracy"] == 1.0


def test_pod12_26q_abstention_accuracy_is_100_percent(tmp_path) -> None:
    """POD-12 gate: all 13/13 expected abstention queries in query_set.csv must abstain."""
    import sys
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import evaluate_cmo_marketing_reproducible as eval_mod

    csv_path = REPO_ROOT / "CMO_V2_CONVERGENCE_RUPAM" / "CMO_RETRIEVAL_EVALUATION" / "query_set.csv"
    out_file = tmp_path / "pod12_26q_eval.json"
    eval_mod.main(["--queries", str(csv_path), "--output", str(out_file)])

    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["abstention_expected_count"] == 13
    assert data["abstention_correct_count"] == 13
    assert data["abstention_accuracy"] == 1.0
    assert data["status_accuracy"] == 1.0
    assert data["mean_recall_at_4"] == 1.0
    assert data["domain_isolation"] == 1.0
    statuses = {row["id"]: row["actual_status"] for row in data["results"]}
    assert statuses["ISO-01"] == "ANSWERED"
    for qid in ("GAP-CUST-02", "GAP-COMP-02", "GAP-PROD-02", "GAP-REP-02"):
        assert statuses[qid] == "INSUFFICIENT_EVIDENCE"


def test_prana_timeout_status_and_replay_verification() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/prana/ingest":
            raise httpx.ReadTimeout("downstream forwarding timed out", request=request)
        if request.url.path == "/replay/TRC-PRN-TO-01":
            return httpx.Response(200, json={"trace_id": "TRC-PRN-TO-01", "execution_token": "tok-123"})
        return httpx.Response(404, json={"detail": "not found"})

    client = PranaClient(
        ingest_url="http://163.128.209.18:8103/prana/ingest",
        api_key="test-key",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    res = client.emit_transition("state_changed", entity_id="E-1", trace_id="TRC-PRN-TO-01")
    assert res["sent"] is False
    assert res["status"] == "TIMEOUT"

    rep = client.verify_replay("TRC-PRN-TO-01")
    assert rep["found"] is True
    assert rep["status"] == "VERIFIED_IN_PRANA_DB"
    assert rep["data"]["execution_token"] == "tok-123"


def test_po_dep_01_dockerfiles_copy_frozen_contracts_and_missing_schema_fails_cleanly(monkeypatch) -> None:
    """PO-DEP-01: Both Dockerfiles must package frozen v1.1.1 contracts and endpoints must never 500 on missing file."""
    for name in ("Dockerfile", "Dockerfile.prod"):
        text = (REPO_ROOT / name).read_text(encoding="utf-8")
        assert "CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/" in text

    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", False)
    app = create_app()
    client = TestClient(app)

    # Normal behavior: both endpoints return 200
    assert client.get("/api/v1/contracts/intelligence-output", headers={"Authorization": "Bearer mock-rs256-test-token"}).status_code == 200

    # If schema were missing in a mispackaged runtime, degrade cleanly instead of HTTP 500
    import evidence_rag.api.routes.contracts as contracts_route
    import evidence_rag.api.routes.query as query_route

    def _raise_missing(*args, **kwargs):
        raise FileNotFoundError("Simulated missing schema")

    monkeypatch.setattr(contracts_route, "load_intelligence_contract_schema", _raise_missing)
    monkeypatch.setattr(query_route, "validate_intelligence_output", _raise_missing)

    c_resp = client.get(
        "/api/v1/contracts/intelligence-output",
        headers={"Authorization": "Bearer mock-rs256-test-token"},
    )
    assert c_resp.status_code == 503
    assert c_resp.json()["detail"]["error_code"] == "CONTRACT_SCHEMA_UNAVAILABLE"

    q_resp = client.post(
        "/api/v1/query",
        headers={"Authorization": "Bearer mock-rs256-test-token"},
        json={"query": "What is our Q4 marketing budget cap?"},
    )
    assert q_resp.status_code == 200
    q_body = q_resp.json()
    assert q_body["status"] == "ERROR"
    assert q_body["confidence"] is None
    assert q_body["error"]["error_code"] == "CONTRACT_SCHEMA_UNAVAILABLE"


def test_ind_sec_01_rejects_arbitrary_and_forged_bearer_tokens_in_non_strict_mode(monkeypatch) -> None:
    """IND-SEC-01: Arbitrary opaque strings and forged JWTs must return HTTP 401 even when AUTH_STRICT_RS256=false."""
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", False)
    app = create_app()
    client = TestClient(app)

    # Arbitrary opaque string rejected
    arb = client.get("/api/v1/auth/whoami", headers={"Authorization": "Bearer invalid-mock-token-999"})
    assert arb.status_code == 401

    # Forged / unverified 3-segment RS256 JWT rejected (no fallback to DEV_BEARER)
    forged_jwt = "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJtb2NrIn0.invalidsig"
    forged = client.get("/api/v1/auth/whoami", headers={"Authorization": f"Bearer {forged_jwt}"})
    assert forged.status_code == 401

    # Unsecured alg=none JWT rejected
    none_jwt = "eyJhbGciOiJub25lIn0.eyJzdWIiOiJtb2NrIn0.sig"
    none_resp = client.get("/api/v1/auth/whoami", headers={"Authorization": f"Bearer {none_jwt}"})
    assert none_resp.status_code == 401

    # Revoked public development session token is always rejected with 401
    revoked = client.get("/api/v1/auth/whoami", headers={"Authorization": "Bearer cmo-session-dev-token"})
    assert revoked.status_code == 401

    # Non-strict dev mock token works only when AUTH_STRICT_RS256=false & non-production
    dev_ok = client.get("/api/v1/auth/whoami", headers={"Authorization": "Bearer mock-rs256-test-token"})
    assert dev_ok.status_code == 200
    assert dev_ok.json()["auth_method"] == "DEV_BEARER"


def test_prana_async_ack_handling_and_base_url_resolution(monkeypatch) -> None:
    """Verify GAP-25 async ACK fields (accepted, persisted, propagation_mode=async) and PRANA_BASE_URL support."""
    monkeypatch.delenv("PRANA_INGEST_URL", raising=False)
    monkeypatch.setenv("PRANA_BASE_URL", "http://163.128.209.18:8103")
    assert api_config._resolve_prana_ingest_url() == "http://163.128.209.18:8103/prana/ingest"

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if body["entity_id"] == "ENT-REJECT":
            return httpx.Response(200, json={"accepted": False, "persisted": False, "propagation_mode": "async"})
        return httpx.Response(
            200,
            json={
                "status": "forwarded",
                "accepted": True,
                "propagation_mode": "async",
                "event_id": "evt-async-1",
                "trace_id": body["trace_id"],
                "execution_token": "should-never-leak-into-status",
                "persisted": True,
                "total_elapsed_ms": 120,
                "forwarding_status": {"karma": "queued", "bucket": "queued"},
            },
        )

    prana = PranaClient(
        base_url="http://163.128.209.18:8103",
        api_key="test-key",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert prana.ingest_url == "http://163.128.209.18:8103/prana/ingest"

    ok = prana.emit_transition("state_changed", entity_id="ENT-ASYNC", trace_id="TRC-PRN-ASYNC-01")
    assert ok["sent"] is True
    assert ok["status"] == "INGESTED"
    assert ok["accepted"] is True
    assert ok["persisted"] is True
    assert ok["propagation_mode"] == "async"
    assert ok["prana_event_id"] == "evt-async-1"
    assert "execution_token" not in ok
    assert prana.status_snapshot()["last_event"]["propagation_mode"] == "async"

    rejected = prana.emit_transition("execution_failed", entity_id="ENT-REJECT", trace_id="TRC-PRN-ASYNC-02")
    assert rejected["sent"] is False
    assert rejected["status"] == "PRANA_NOT_ACCEPTED"
    assert rejected["accepted"] is False
    assert rejected["persisted"] is False


def test_tantra_eddsa_ed25519_okp_jwks_pem_and_cmo_p1_14_binding() -> None:
    """Verify TANTRA EdDSA (Ed25519) + OKP JWKS alongside RS256 and CMO-P1-14 identity binding."""
    import base64
    import time
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519, rsa
    import jwt
    import pytest
    from evidence_rag.api.security import (
        JWTAuthError,
        ReviewerIdentityMismatchError,
        bind_identity_to_reviewer,
        verify_bearer_token,
    )

    ed_priv = ed25519.Ed25519PrivateKey.generate()
    ed_pub = ed_priv.public_key()
    ed_pub_pem = ed_pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    ed_raw = ed_pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    x_b64 = base64.urlsafe_b64encode(ed_raw).rstrip(b"=").decode("ascii")

    # Build mixed JWKS containing both OKP (Ed25519) and RSA keys
    rsa_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rsa_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(rsa_priv.public_key()))
    rsa_jwk.update({"kid": "tantra-rsa-01", "use": "sig", "alg": "RS256"})

    mixed_jwks = {
        "keys": [
            rsa_jwk,
            {
                "kty": "OKP",
                "crv": "Ed25519",
                "x": x_b64,
                "kid": "tantra-ed25519-01",
                "use": "sig",
                "alg": "EdDSA",
            },
        ]
    }

    now = int(time.time())
    claims = {
        "sub": "Rhugved",
        "iss": "tantra-sarathi",
        "aud": "masterdb",
        "roles": ["ecosystem-reader"],
        "iat": now,
        "nbf": now - 5,
        "exp": now + 600,
    }
    ed_token_with_kid = jwt.encode(
        claims,
        ed_priv,
        algorithm="EdDSA",
        headers={"kid": "tantra-ed25519-01"},
    )
    ed_token_no_kid = jwt.encode(claims, ed_priv, algorithm="EdDSA")

    # 1. Mixed JWKS selection by kid and by OKP/Ed25519 fallback
    ident_kid = verify_bearer_token(ed_token_with_kid, strict_rs256=True, jwks_payload=mixed_jwks)
    assert ident_kid.actor == "Rhugved"
    assert ident_kid.auth_method == "EdDSA"
    assert ident_kid.issuer == "tantra-sarathi"
    assert ident_kid.is_tantra_verified is True

    ident_no_kid = verify_bearer_token(ed_token_no_kid, strict_rs256=True, jwks_payload=mixed_jwks)
    assert ident_no_kid.auth_method == "EdDSA"

    # 2. Direct Ed25519 PEM verification
    ident_pem = verify_bearer_token(ed_token_no_kid, strict_rs256=True, public_key_pem=ed_pub_pem)
    assert ident_pem.actor == "Rhugved"
    assert ident_pem.auth_method == "EdDSA"

    # 3. Reject tampered/wrong-key signature, bad issuer, and bad audience
    other_ed_priv = ed25519.Ed25519PrivateKey.generate()
    bad_sig_token = jwt.encode(claims, other_ed_priv, algorithm="EdDSA", headers={"kid": "tantra-ed25519-01"})
    with pytest.raises(JWTAuthError):
        verify_bearer_token(bad_sig_token, strict_rs256=True, jwks_payload=mixed_jwks)

    bad_iss_token = jwt.encode({**claims, "iss": "unknown-issuer"}, ed_priv, algorithm="EdDSA")
    with pytest.raises(JWTAuthError, match="issuer"):
        verify_bearer_token(bad_iss_token, strict_rs256=True, jwks_payload=mixed_jwks)

    bad_aud_token = jwt.encode({**claims, "aud": "wrong-audience"}, ed_priv, algorithm="EdDSA")
    with pytest.raises(JWTAuthError, match="audience"):
        verify_bearer_token(bad_aud_token, strict_rs256=True, jwks_payload=mixed_jwks)

    # 4. CMO-P1-14 reviewer identity binding enforced for EdDSA even when strict=False
    with pytest.raises(ReviewerIdentityMismatchError, match="CMO-P1-14"):
        bind_identity_to_reviewer("Spoofed Reviewer", ident_kid, strict=False)

    bound_reviewer, meta = bind_identity_to_reviewer("Rhugved - Runtime Lead", ident_kid, strict=False)
    assert bound_reviewer == "Rhugved - Runtime Lead"
    assert meta["identity_bound"] is True
    assert meta["token_auth_method"] == "EdDSA"
    assert meta["token_verified"] is True
