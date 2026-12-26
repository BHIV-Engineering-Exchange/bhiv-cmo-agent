"""Regression & security tests for CMO NF1, NF2, and NF4 remediation."""
from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import uuid

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi.testclient import TestClient
import jwt
import pytest

from evidence_rag.api import config as api_config
from evidence_rag.api import dependencies as deps
from evidence_rag.api.app import create_app
from evidence_rag.api.cmo_schemas import GateSignOffRequest
from evidence_rag.api.cmo_store import CMOStore, get_cmo_store
from evidence_rag.api.security import (
    DecisionReplayError,
    DecisionReplayStore,
    JtiReplayStore,
    ReviewerIdentityMismatchError,
    authorize_biqos_identity,
    bind_identity_to_reviewer,
    reset_jti_replay_store,
    verify_bearer_token,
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


def _ed_pair():
    priv = Ed25519PrivateKey.generate()
    pub_pem = priv.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode("utf-8")
    x = _b64u(priv.public_key().public_bytes_raw())
    kid = f"kid-{uuid.uuid4().hex[:8]}"
    return priv, pub_pem, {"kid": kid, "x": x}


def _mint_sarathi(
    priv: Ed25519PrivateKey,
    kid: str,
    policy_ref: str,
    *,
    iss: str = "https://sarathi.bhiv.internal/authority",
    aud: str = "cmo",
    evaluator_id: str = "bhiv.cmo.e2e_client.test.v1",
    sub: str = "bhiv.cmo.e2e_client.test.v1",
) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "iss": iss,
            "aud": aud,
            "sub": sub,
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(seconds=60),
            "jti": f"jti-{uuid.uuid4().hex}",
            "sarathi:verdict": "ALLOW",
            "sarathi:evaluator_id": evaluator_id,
            "sarathi:policy_reference": policy_ref,
            "sarathi:trace_id": "trc-nf-test",
            "sarathi:execution_id": "exec-nf-test",
        },
        priv,
        algorithm="EdDSA",
        headers={"kid": kid},
    )


def _mint_role_token(
    priv: Ed25519PrivateKey,
    *,
    sub: str,
    roles: list[str],
    iss: str = "masterdb-production",
    aud: str = "cmo",
    extra: dict | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "iss": iss,
        "aud": aud,
        "sub": sub,
        "roles": roles,
        "iat": now,
        "nbf": now,
        "exp": now + timedelta(seconds=60),
        "jti": f"jti-{uuid.uuid4().hex}",
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, priv, algorithm="EdDSA")


def _sample_record(request_id: str, status: WorkflowStatus = WorkflowStatus.AWAITING_APPROVAL) -> WorkflowRecord:
    now = datetime.now(timezone.utc).isoformat()
    return WorkflowRecord(
        request_id=request_id,
        trace_id=f"TRC-{request_id}",
        status=status,
        request=WorkflowRequest(
            request_id=request_id,
            title="NF Security Test Proposal",
            proposal_text="Run LinkedIn sponsored ads within $10,000 budget.",
            channel="LinkedIn",
            requested_budget=10000.0,
        ),
        recommendation=RecommendationReport(
            summary="Aligned with Q4 strategy.",
            verified_facts=[],
            inferences=["Within budget."],
            assumptions=[],
            unknowns=[],
            risk_assessment="Low",
            recommended_action="APPROVE",
        ),
        created_at=now,
        updated_at=now,
    )


# ---------------------------------------------------------------------------
# NF1: Prevent issuer-based route-policy bypass & preserve BIQOS separation
# ---------------------------------------------------------------------------

def test_nf1_no_issuer_bypass_and_default_deny_on_missing_policy(tmp_path, monkeypatch):
    priv, pub_pem, jwk = _ed_pair()
    pinned_json = json.dumps({jwk["kid"]: jwk["x"]})
    # Explicitly do NOT grant cmo.gate.approve@v1 to test caller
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
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_issuers", "https://sarathi.bhiv.internal/authority,masterdb-production,biqos")
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_audiences", "cmo")
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_public_key", pub_pem)
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", pinned_json)
    monkeypatch.setattr(api_config.api_settings, "sarathi_caller_entitlements_json", ent_json)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_db_path", str(tmp_path / "nf1_replay.db"))
    reset_jti_replay_store()

    try:
        # 1. Dependency factory without required_policy fails closed (default-deny 403)
        sarathi_tok = _mint_sarathi(priv, jwk["kid"], "cmo.intelligence.read@v1")
        unscoped_dep = deps.require_tantra_identity(required_policy=None, required_permission="cmo:read")
        with pytest.raises(Exception) as exc_info:
            unscoped_dep(authorization=f"Bearer {sarathi_tok}")
        assert getattr(exc_info.value, "status_code", None) == 403

        # 2. Incorrect issuer fails closed (401)
        bad_iss_tok = _mint_sarathi(priv, jwk["kid"], "cmo.intelligence.read@v1", iss="https://rogue.invalid/authority")
        with pytest.raises(Exception):
            verify_bearer_token(
                bad_iss_tok,
                tantra_eddsa_only=True,
                public_key_pem=pub_pem,
                replay_store=JtiReplayStore(str(tmp_path / "nf1_badiss.db")),
            )

        # 3. Non-Sarathi token carrying mismatched policy_ref cannot bypass route policy
        mismatched_role_tok = _mint_role_token(
            priv,
            sub="Aditi Rao",
            roles=["reviewer"],
            extra={"policy_ref": "cmo.intelligence.read@v1"},
        )
        gate_dep = deps.require_tantra_identity("cmo.gate.approve@v1", "cmo:approve")
        with pytest.raises(Exception) as exc_gate:
            gate_dep(authorization=f"Bearer {mismatched_role_tok}")
        assert getattr(exc_gate.value, "status_code", None) == 403

        # 4. BIQOS identity separation preserved
        biqos_tok = _mint_role_token(priv, sub="biqos-service", iss="biqos", roles=["biqos-reader"])
        biqos_ident = verify_bearer_token(
            biqos_tok,
            tantra_eddsa_only=True,
            public_key_pem=pub_pem,
            replay_store=JtiReplayStore(str(tmp_path / "nf1_biqos.db")),
        )
        assert authorize_biqos_identity(biqos_ident).actor == "biqos-service"
        with pytest.raises(ReviewerIdentityMismatchError):
            bind_identity_to_reviewer("Aditi Rao", biqos_ident)
    finally:
        reset_jti_replay_store()


# ---------------------------------------------------------------------------
# NF2: Audit ALL mutating routes (POST/PUT/PATCH/DELETE) for explicit policies
# ---------------------------------------------------------------------------

def test_nf2_all_mutating_routes_enforce_explicit_policy_and_default_deny(tmp_path, monkeypatch):
    priv, pub_pem, jwk = _ed_pair()
    pinned_json = json.dumps({jwk["kid"]: jwk["x"]})
    ent_json = json.dumps({
        "bhiv.cmo.e2e_client.test.v1": ["cmo.intelligence.read@v1", "cmo.artha.read@v1"],
    })
    monkeypatch.setattr(api_config.api_settings, "environment", "production")
    monkeypatch.setattr(api_config.api_settings, "auth_enabled", True)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", True)
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", True)
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_issuers", "https://sarathi.bhiv.internal/authority,masterdb-production")
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_audiences", "cmo")
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_public_key", pub_pem)
    monkeypatch.setattr(api_config.api_settings, "sarathi_pinned_keys_json", pinned_json)
    monkeypatch.setattr(api_config.api_settings, "sarathi_caller_entitlements_json", ent_json)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_db_path", str(tmp_path / "nf2_replay.db"))
    reset_jti_replay_store()

    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "nf2_records"))
    wf.ensure_index()
    store = CMOStore(data_dir=tmp_path / "nf2_gov")
    app = create_app()
    app.dependency_overrides[deps.get_workflow] = lambda: wf
    app.dependency_overrides[get_cmo_store] = lambda: store
    client = TestClient(app)

    mutating_routes = []
    openapi_paths = app.openapi().get("paths", {})
    for path, path_item in openapi_paths.items():
        if not isinstance(path_item, dict):
            continue
        for method_key in path_item.keys():
            method_upper = method_key.upper()
            if method_upper in {"POST", "PUT", "PATCH", "DELETE"}:
                mutating_routes.append((method_upper, path))

    assert len(mutating_routes) >= 15

    try:
        # 1. Every mutating route rejects unauthenticated requests -> 401
        for method, path in mutating_routes:
            concrete_path = path.replace("{proposal_id}", "REQ-1").replace("{decision_id}", "DEC-1").replace("{task_id}", "TSK-1")
            resp = client.request(method, concrete_path, json={})
            assert resp.status_code == 401, f"{method} {concrete_path} returned {resp.status_code}"

        # 2. Sarathi read-only policy cannot invoke state-changing write routes -> 403
        write_routes = [
            ("POST", "/api/v1/artha/write", {"contract_id": "c1", "method": "POST", "upstream_path": "/x", "payload": {}}),
            ("POST", "/api/v1/auth/token", {"actor": "CMO_AGENT", "password": "secret"}),
            ("POST", "/api/v1/planning/campaigns", {"title": "t", "objective": "o", "channel": "LinkedIn", "budget_inr": 1000, "owner": "o"}),
            ("POST", "/api/v1/tasks", {"title": "t", "description": "d", "owner": "o", "department": "Marketing"}),
            ("PATCH", "/api/v1/tasks/TSK-1/status", {"status": "IN_PROGRESS"}),
            ("POST", "/api/v1/integrations/bucket/artifact", {"payload": {}}),
            ("POST", "/api/v1/integrations/insightflow/telemetry", {"event_type": "e", "decision_id": "d", "decision": "APPROVED", "reason": "r"}),
            ("POST", "/api/v1/proposals/evaluate", {"title": "t", "proposal_text": "LinkedIn campaign", "requested_budget": 5000}),
            ("POST", "/api/v1/proposals/REQ-1/approve", {"reviewer_identity": "Pratik Bhuwad", "decision_notes": "ok"}),
            ("POST", "/api/v1/proposals/REQ-1/reject", {"reviewer_identity": "Pratik Bhuwad", "decision_notes": "no"}),
            ("POST", "/api/v1/governance/decisions/DEC-1/sign-off", {"action": "APPROVED", "signer_identity": "Pratik Bhuwad", "signer_role": "CMO", "notes": "ok"}),
            ("POST", "/api/v1/execution/execute", {"proposal_id": "REQ-1", "action": "cmo_dry_run"}),
        ]
        for method, path, body in write_routes:
            tok = _mint_sarathi(priv, jwk["kid"], "cmo.artha.read@v1" if "artha" in path else "cmo.intelligence.read@v1")
            resp = client.request(method, path, headers={"Authorization": f"Bearer {tok}"}, json=body)
            assert resp.status_code == 403, f"Expected 403 for {method} {path}, got {resp.status_code}: {resp.text}"

        # 3. Human viewer role cannot invoke state-changing write routes -> 403
        for method, path, body in write_routes:
            vtok = _mint_role_token(priv, sub="Viewer User", roles=["viewer"])
            resp = client.request(method, path, headers={"Authorization": f"Bearer {vtok}"}, json=body)
            assert resp.status_code == 403, f"Expected 403 for viewer on {method} {path}, got {resp.status_code}"
    finally:
        app.dependency_overrides.clear()
        reset_jti_replay_store()


# ---------------------------------------------------------------------------
# NF4: Atomic, durable decision-level replay prevention (separate from JTI)
# ---------------------------------------------------------------------------

def test_nf4_decision_replay_rejected_with_fresh_jwt_and_concurrent_submissions(tmp_path, monkeypatch):
    priv, pub_pem, _ = _ed_pair()
    monkeypatch.setattr(api_config.api_settings, "environment", "production")
    monkeypatch.setattr(api_config.api_settings, "auth_enabled", True)
    monkeypatch.setattr(api_config.api_settings, "auth_strict_rs256", True)
    monkeypatch.setattr(api_config.api_settings, "auth_tantra_eddsa_only", False)
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_issuers", "masterdb-production")
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_audiences", "cmo")
    monkeypatch.setattr(api_config.api_settings, "auth_jwt_public_key", pub_pem)
    monkeypatch.setattr(api_config.api_settings, "auth_replay_db_path", str(tmp_path / "nf4_jti.db"))
    reset_jti_replay_store()

    wf = DecisionWorkflow(record_store=RecordStore(tmp_path / "nf4_records"))
    wf.ensure_index()
    wf.record_store.save_record(_sample_record("REQ-NF4-01"))
    wf.record_store.save_record(_sample_record("REQ-NF4-CONC"))

    store = CMOStore(data_dir=tmp_path / "nf4_gov")
    app = create_app()
    app.dependency_overrides[deps.get_workflow] = lambda: wf
    app.dependency_overrides[get_cmo_store] = lambda: store
    client = TestClient(app)

    try:
        # 1. Approve proposal with fresh JWT #1 -> 200
        tok1 = _mint_role_token(priv, sub="Pratik Bhuwad", roles=["reviewer"])
        r1 = client.post(
            "/api/v1/proposals/REQ-NF4-01/approve",
            headers={"Authorization": f"Bearer {tok1}"},
            json={"reviewer_identity": "Pratik Bhuwad", "decision_notes": "Initial approval."},
        )
        assert r1.status_code == 200, r1.text

        # 2. Repeat same decision with a completely fresh JWT #2 -> 409 Conflict
        tok2 = _mint_role_token(priv, sub="Pratik Bhuwad", roles=["reviewer"])
        r2 = client.post(
            "/api/v1/proposals/REQ-NF4-01/approve",
            headers={"Authorization": f"Bearer {tok2}"},
            json={"reviewer_identity": "Pratik Bhuwad", "decision_notes": "Replay with fresh JWT."},
        )
        assert r2.status_code == 409

        # 3. Governance decision sign-off: fresh JWT #3 succeeds -> 200, fresh JWT #4 -> 409
        pending_dec_id = store.get_decision_queue(status_filter="AWAITING_APPROVAL").queue[0].decision_id
        tok3 = _mint_role_token(priv, sub="Pratik Bhuwad", roles=["reviewer"])
        g1 = client.post(
            f"/api/v1/governance/decisions/{pending_dec_id}/sign-off",
            headers={"Authorization": f"Bearer {tok3}"},
            json={"action": "APPROVED", "signer_identity": "Pratik Bhuwad", "signer_role": "CMO", "notes": "Signed."},
        )
        assert g1.status_code == 200, g1.text

        tok4 = _mint_role_token(priv, sub="Pratik Bhuwad", roles=["reviewer"])
        g2 = client.post(
            f"/api/v1/governance/decisions/{pending_dec_id}/sign-off",
            headers={"Authorization": f"Bearer {tok4}"},
            json={"action": "APPROVED", "signer_identity": "Pratik Bhuwad", "signer_role": "CMO", "notes": "Replay."},
        )
        assert g2.status_code == 409

        # 4. Concurrent decision submissions against DecisionReplayStore: exactly 1 succeeds
        conc_store = DecisionReplayStore(str(tmp_path / "nf4_conc.db"))

        def _try_consume(idx: int) -> bool:
            try:
                conc_store.consume_decision("proposal_decision", "REQ-NF4-CONC", "APPROVED", f"Reviewer {idx}")
                return True
            except DecisionReplayError:
                return False

        with ThreadPoolExecutor(max_workers=6) as ex:
            results = list(ex.map(_try_consume, range(6)))
        assert results.count(True) == 1
        assert results.count(False) == 5

        # 5. Persists durably across fresh RecordStore instance
        restarted_store = RecordStore(tmp_path / "nf4_records")
        with pytest.raises(ValueError, match="already finalized"):
            restarted_store.record_decision(
                "REQ-NF4-01",
                ApprovalDecision(
                    request_id="REQ-NF4-01",
                    decision="REJECTED",
                    reviewer="Pratik Bhuwad",
                    decision_notes="Post-restart replay attempt",
                ),
            )
    finally:
        app.dependency_overrides.clear()
        reset_jti_replay_store()
