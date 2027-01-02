"""MASTERDB Persistence, Capability Access, and Pravah Sync Client Adapter.

Connects the CMO Agent to BHIV MASTERDB (cap-cmo-marketing-intelligence) while
maintaining complete failover resilience to local RecordStore persistence when
MASTERDB is offline or unconfigured.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import threading
import time
from typing import Any, Callable, Dict, List, Optional
from urllib.parse import urlparse
import uuid
import httpx
import jwt

from evidence_rag.api.config import api_settings, is_production_environment
from evidence_rag.api.sarathi_token_provider import SarathiTokenError, SarathiTokenProvider
from evidence_rag.logging_config import setup_logger
from evidence_rag.record_store import RecordStore
from evidence_rag.workflow_schemas import ApprovalDecision, WorkflowRecord, WorkflowStatus

logger = setup_logger("evidence_rag.api.masterdb_client")

_probe_guard = threading.local()


class MasterDBPersistenceError(RuntimeError):
    """Raised when remote MasterDB persistence fails in production without fallback."""


# Valid MASTERDB PravahEventType values from bhiv-masterdb-ingestion-certification-service/models_pravah.py
_WORKFLOW_TO_PRAVAH_EVENT = {
    WorkflowStatus.AWAITING_APPROVAL: "VALIDATION_COMPLETED",
    WorkflowStatus.RECOMMENDATION_READY: "VALIDATION_COMPLETED",
    WorkflowStatus.CONFLICT_DETECTED: "COMPLIANCE_EVALUATED",
    WorkflowStatus.INSUFFICIENT_EVIDENCE: "COMPLIANCE_EVALUATED",
    WorkflowStatus.APPROVED: "CERTIFICATION_GRANTED",
    WorkflowStatus.REJECTED: "STATUS_CHANGED",
    WorkflowStatus.INVALID_REQUEST: "TRANSITION_FAILED",
    WorkflowStatus.INDEX_UNAVAILABLE: "TRANSITION_FAILED",
}


class MasterDBPersistenceAdapter(RecordStore):
    """Hybrid persistence & capability client targeting MASTERDB with RecordStore fallback."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        capability_id: Optional[str] = None,
        application_id: Optional[str] = None,
        storage_dir: Optional[Path] = None,
        record_store: Optional[RecordStore] = None,
        http_client: Optional[httpx.Client] = None,
        timeout_seconds: Optional[float] = None,
        bearer_token: Optional[str] = None,
        allow_local_fallback: Optional[bool] = None,
        max_retries: Optional[int] = None,
        token_provider: Optional[SarathiTokenProvider] = None,
    ) -> None:
        target_dir = storage_dir or (record_store.storage_dir if record_store else None)
        super().__init__(storage_dir=target_dir)
        self.base_url = (api_settings.masterdb_url if base_url is None else base_url).strip().rstrip("/")
        self.capability_id = capability_id or api_settings.masterdb_capability_id
        self.application_id = application_id or api_settings.masterdb_app_id
        self.record_store = self
        self._http_client = http_client
        self.timeout_seconds = (
            api_settings.masterdb_timeout_seconds if timeout_seconds is None else timeout_seconds
        )
        self.max_retries = max(
            0, api_settings.masterdb_max_retries if max_retries is None else max_retries
        )
        self.allow_local_fallback = (
            api_settings.masterdb_allow_local_fallback
            if allow_local_fallback is None
            else allow_local_fallback
        )
        self._configured_bearer_token = (
            "" if (is_production_environment() and http_client is None)
            else (api_settings.masterdb_bearer_token if bearer_token is None else bearer_token).strip()
        )
        self._cached_service_token: Optional[str] = None
        self._token_provider = token_provider or SarathiTokenProvider()
        self.last_pravah_sync: Optional[Dict[str, Any]] = None
        self.pravah_sync_log: List[Dict[str, Any]] = []
        self._idempotency_lock = threading.Lock()
        self._committed_idempotency_keys: Dict[str, Dict[str, Any]] = {}
        self._remote_versions: Dict[str, int] = {}
        self.last_remote_workflow_sync: Optional[Dict[str, Any]] = None

    def _is_self_loop_url(self) -> bool:
        """Detect self-referential port probes, and any loopback host in production."""
        if self._http_client is not None or not self.base_url:
            return False
        parsed = urlparse(self.base_url)
        host = (parsed.hostname or "").lower()
        if is_production_environment() and host in ("127.0.0.1", "localhost", "0.0.0.0", "::1"):
            return True
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        return host in ("127.0.0.1", "localhost", "0.0.0.0") and port == api_settings.api_port

    def _request(
        self,
        method: str,
        path: str,
        *,
        headers: Optional[Dict[str, str]] = None,
        header_factory: Optional[Callable[[], Dict[str, str]]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
        idempotent: Optional[bool] = None,
    ) -> httpx.Response:
        url = f"{self.base_url}{path}"
        effective_timeout = timeout if timeout is not None else self.timeout_seconds
        is_idempotent = (
            idempotent
            if idempotent is not None
            else (method.upper() == "GET" or (isinstance(json_body, dict) and bool(json_body.get("idempotency_key"))))
        )
        attempts = (self.max_retries + 1) if is_idempotent else 1

        last_exc: Optional[Exception] = None
        for attempt in range(attempts):
            attempt_headers = header_factory() if header_factory is not None else headers
            try:
                if self._http_client is not None:
                    resp = self._http_client.request(
                        method,
                        url,
                        headers=attempt_headers,
                        json=json_body,
                        params=params,
                        timeout=effective_timeout,
                    )
                else:
                    with httpx.Client(timeout=effective_timeout) as client:
                        resp = client.request(
                            method,
                            url,
                            headers=attempt_headers,
                            json=json_body,
                            params=params,
                        )
                if is_idempotent and resp.status_code in (502, 503, 504) and attempt + 1 < attempts:
                    time.sleep(0.15 * (2 ** attempt))
                    continue
                return resp
            except (httpx.TimeoutException, httpx.ConnectError) as exc:
                last_exc = exc
                if attempt + 1 < attempts:
                    time.sleep(0.15 * (2 ** attempt))
                    continue
                raise
        assert last_exc is not None
        raise last_exc

    @staticmethod
    def _is_cross_audience_token(candidate: str) -> bool:
        """Return True if candidate is a JWT whose aud does not target masterdb."""
        if candidate.count(".") != 2:
            return False
        try:
            claims = jwt.decode(candidate, options={"verify_signature": False})
        except Exception:
            return True
        aud = claims.get("aud")
        if isinstance(aud, str):
            return aud.strip() != "masterdb"
        if isinstance(aud, list):
            return "masterdb" not in [str(a).strip() for a in aud]
        return True

    def _build_headers(
        self,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
        policy_reference: Optional[str] = None,
        method: str = "POST",
        path: str = "/cmo/workflows",
        body_sha256: str = "",
        json_body: Optional[Any] = None,
    ) -> Dict[str, str]:
        corr_id = trace_id or f"TRC-CMO-{uuid.uuid4().hex[:8].upper()}"
        headers: Dict[str, str] = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Trace-Id": corr_id,
            "X-Correlation-Id": corr_id,
            "X-Request-Id": corr_id,
            "X-BHIV-Source": self.application_id,
        }
        eff_body_sha = body_sha256
        if not eff_body_sha and json_body is not None:
            raw_bytes = json.dumps(json_body, separators=(",", ":"), sort_keys=True, default=str).encode("utf-8")
            eff_body_sha = hashlib.sha256(raw_bytes).hexdigest()
        resolved_token = self.resolve_auth_token(
            bearer_token=bearer_token,
            policy_reference=policy_reference,
            trace_id=corr_id,
            method=method,
            path=path,
            body_sha256=eff_body_sha,
        )
        if resolved_token and resolved_token != "AUTH_DISABLED":
            headers["Authorization"] = (
                resolved_token
                if resolved_token.lower().startswith("bearer ")
                else f"Bearer {resolved_token}"
            )
        return headers

    def request_service_token(
        self,
        *,
        actor: Optional[str] = None,
        password: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Request a signed short-lived token from MASTERDB POST /auth/token."""
        if not self.base_url:
            return {"ok": False, "status_code": 503, "detail": "MASTERDB_URL is not configured."}
        target_actor = (actor or api_settings.masterdb_actor or self.application_id).strip()
        target_pw = api_settings.masterdb_password if password is None else password
        payload: Dict[str, Any] = {"actor": target_actor}
        if target_pw is not None:
            payload["password"] = target_pw

        try:
            resp = self._request("POST", "/auth/token", json_body=payload)
            if resp.status_code == 200:
                body = resp.json()
                token = body.get("access_token")
                if token:
                    self._cached_service_token = token
                return {"ok": True, "status_code": 200, "token_response": body}
            detail = resp.text
            try:
                err_json = resp.json()
                detail = err_json.get("detail", detail)
            except Exception:
                pass
            return {"ok": False, "status_code": resp.status_code, "detail": detail}
        except Exception as exc:
            return {"ok": False, "status_code": 503, "detail": f"MASTERDB /auth/token unreachable: {exc}"}

    def resolve_auth_token(
        self,
        bearer_token: Optional[str] = None,
        *,
        policy_reference: Optional[str] = None,
        trace_id: Optional[str] = None,
        method: str = "POST",
        path: str = "/cmo/workflows",
        body_sha256: str = "",
    ) -> Optional[str]:
        """Acquire a fresh Sarathi EdDSA token when configured; never forward CMO-audience tokens or cache static tokens in prod."""
        if self._token_provider.is_configured:
            if not policy_reference:
                raise SarathiTokenError("policy_reference is required when Sarathi token provider is active.")
            return self._token_provider.acquire_token(
                policy_reference=policy_reference,
                trace_id=trace_id,
                method=method,
                path=path,
                body_sha256=body_sha256,
            )

        if is_production_environment() and self._http_client is None:
            raise SarathiTokenError(
                "Production MasterDB authentication requires Sarathi /sarathi/enforce EdDSA token provider."
            )

        # Non-production compatibility (explicit mock/unit-test clients only):
        # Still block cross-audience forwarding (e.g. incoming aud=cmo JWTs).
        candidate = (bearer_token or "").strip()
        if candidate and candidate != "AUTH_DISABLED":
            if self._is_cross_audience_token(candidate):
                candidate = ""
            elif not (api_settings.auth_strict_rs256 and candidate in ("mock-rs256-test-token", "test-token", "cmo-session-dev-token")):
                return candidate

        if self._configured_bearer_token:
            return self._configured_bearer_token
        if api_settings.masterdb_password:
            res = self.request_service_token()
            if res.get("ok") and res.get("token_response", {}).get("access_token"):
                return res["token_response"]["access_token"]
        if not api_settings.auth_strict_rs256 and candidate:
            return candidate
        return None

    def _fallback_status(self) -> str:
        if is_production_environment() and not self.allow_local_fallback:
            return "MASTERDB_UNAVAILABLE"
        return "LOCAL_STORE_FALLBACK"

    def check_connection(self) -> Dict[str, Any]:
        """Probe MASTERDB /health, optional /ready, and /runtime/identity."""
        if not self.base_url:
            return {
                "connected": False,
                "status": self._fallback_status(),
                "base_url": None,
                "reason": "MASTERDB_URL is not configured.",
            }

        if getattr(_probe_guard, "active", False):
            return {
                "connected": False,
                "status": self._fallback_status(),
                "base_url": self.base_url,
                "reason": "Recursive probe suppressed.",
            }

        if self._is_self_loop_url():
            return {
                "connected": False,
                "status": self._fallback_status(),
                "base_url": self.base_url,
                "reason": "MASTERDB_URL points to local/loopback host; self-loop prohibited.",
            }

        t0 = time.perf_counter()
        try:
            _probe_guard.active = True
            resp = self._request("GET", "/health", timeout=min(self.timeout_seconds, 1.5))
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            if resp.status_code != 200:
                return {
                    "connected": False,
                    "status": "MASTERDB_UNAVAILABLE",
                    "base_url": self.base_url,
                    "status_code": resp.status_code,
                    "latency_ms": latency_ms,
                }

            readiness: Optional[Dict[str, Any]] = None
            runtime_identity: Optional[Dict[str, Any]] = None
            try:
                ready_resp = self._request("GET", "/ready", timeout=1.0)
                if ready_resp.status_code in (200, 503):
                    readiness = ready_resp.json()
            except Exception:
                pass
            try:
                id_resp = self._request("GET", "/runtime/identity", timeout=1.0)
                if id_resp.status_code == 200:
                    runtime_identity = id_resp.json()
            except Exception:
                pass

            return {
                "connected": True,
                "status": "MASTERDB_CONNECTED",
                "base_url": self.base_url,
                "capability_id": self.capability_id,
                "latency_ms": latency_ms,
                "details": resp.json(),
                "readiness": readiness,
                "runtime_identity": runtime_identity,
                "last_pravah_sync": self.last_pravah_sync,
            }
        except Exception as exc:
            logger.debug("MASTERDB not reachable at %s: %s.", self.base_url, exc)
            return {
                "connected": False,
                "status": self._fallback_status(),
                "base_url": self.base_url,
                "reason": str(exc),
                "last_pravah_sync": self.last_pravah_sync,
            }
        finally:
            _probe_guard.active = False

    def get_capability_contract(
        self,
        *,
        capability_id: Optional[str] = None,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Fetch machine-readable capability metadata and contract from MASTERDB."""
        cap_id = capability_id or self.capability_id
        if not self.base_url or self._is_self_loop_url():
            return {"connected": False, "status": "MASTERDB_UNCONNECTED", "capability_id": cap_id}

        try:
            cap_resp = self._request(
                "GET",
                f"/tantra/capabilities/{cap_id}",
                header_factory=lambda: self._build_headers(
                    bearer_token=bearer_token,
                    trace_id=trace_id,
                    policy_reference="masterdb.read@v1",
                    method="GET",
                    path=f"/tantra/capabilities/{cap_id}",
                ),
            )
            if cap_resp.status_code != 200:
                return {
                    "connected": True,
                    "status": f"HTTP_{cap_resp.status_code}",
                    "capability_id": cap_id,
                    "detail": cap_resp.text,
                }
            contract_data = None
            contract_resp = self._request(
                "GET",
                f"/tantra/capabilities/{cap_id}/contract",
                header_factory=lambda: self._build_headers(
                    bearer_token=bearer_token,
                    trace_id=trace_id,
                    policy_reference="masterdb.read@v1",
                    method="GET",
                    path=f"/tantra/capabilities/{cap_id}/contract",
                ),
            )
            if contract_resp.status_code == 200:
                contract_data = contract_resp.json()
            return {
                "connected": True,
                "status": "OK",
                "capability_id": cap_id,
                "capability": cap_resp.json(),
                "contract": contract_data,
            }
        except SarathiTokenError as exc:
            return {
                "connected": False,
                "status": "SARATHI_AUTH_FAILED",
                "capability_id": cap_id,
                "reason": str(exc),
            }
        except Exception as exc:
            return {
                "connected": False,
                "status": "MASTERDB_UNCONNECTED",
                "capability_id": cap_id,
                "reason": str(exc),
            }

    @staticmethod
    def _verify_content_digest(payload_data: Any, expected_digest: Optional[str]) -> Optional[bool]:
        if not expected_digest:
            return None
        serialized = json.dumps(payload_data, sort_keys=True, default=str).encode("utf-8")
        actual = hashlib.sha256(serialized).hexdigest()
        if actual == expected_digest:
            return True
        if isinstance(payload_data, dict) and "records" in payload_data:
            rec_digest = hashlib.sha256(
                json.dumps(payload_data["records"], sort_keys=True, default=str).encode("utf-8")
            ).hexdigest()
            return rec_digest == expected_digest
        return False

    def fetch_marketing_intelligence(
        self,
        query_params: Optional[Dict[str, Any]] = None,
        bearer_token: Optional[str] = None,
        *,
        trace_id: Optional[str] = None,
        purpose: str = "marketing_intelligence",
    ) -> Dict[str, Any]:
        """Execute governed retrieval against cap-cmo-marketing-intelligence.

        Canonical flow:
        1. POST /access/request -> AccessContract
        2. POST /capabilities/{capability_id}/retrieve -> CapabilityRetrieveResponse
        3. Verify SHA-256 digest & preserve provenance + trace_id
        """
        effective_trace = trace_id or f"TRC-MDB-{uuid.uuid4().hex[:8].upper()}"
        if not self.base_url or self._is_self_loop_url():
            return {
                "status": "OFFLINE_FALLBACK",
                "capability_id": self.capability_id,
                "trace_id": effective_trace,
                "provenance": None,
                "data": None,
                "reason": "MASTERDB_URL is offline or points to local fallback.",
            }

        try:
            access_payload = {
                "application_id": self.application_id,
                "capability_id": self.capability_id,
                "purpose": purpose,
                "request_id": effective_trace,
            }
            grant_resp = self._request(
                "POST",
                "/tantra/access/request",
                json_body=access_payload,
                header_factory=lambda: self._build_headers(
                    bearer_token=bearer_token,
                    trace_id=effective_trace,
                    policy_reference="masterdb.tantra.access.request@v1",
                    method="POST",
                    path="/tantra/access/request",
                    json_body=access_payload,
                ),
            )
            if grant_resp.status_code != 200:
                logger.warning("MASTERDB access grant request failed (%s): %s", grant_resp.status_code, grant_resp.text)
                return {
                    "status": "ACCESS_DENIED",
                    "http_status": grant_resp.status_code,
                    "capability_id": self.capability_id,
                    "trace_id": effective_trace,
                    "details": grant_resp.text,
                }

            grant_data = grant_resp.json()
            if not grant_data.get("authorized", True):
                return {
                    "status": "ACCESS_DENIED",
                    "capability_id": self.capability_id,
                    "trace_id": effective_trace,
                    "details": grant_data.get("reason", "Capability access grant rejected."),
                }

            grant_token = grant_data.get("access_token")
            request_id = grant_data.get("request_id")

            retrieve_payload = {
                "application_id": self.application_id,
                "access_token": grant_token,
                "request_id": request_id,
                "query_params": query_params or {},
                "trace_id": effective_trace,
                "execution_id": effective_trace,
            }
            retrieve_resp = self._request(
                "POST",
                f"/tantra/capabilities/{self.capability_id}/retrieve",
                json_body=retrieve_payload,
                header_factory=lambda: self._build_headers(
                    bearer_token=bearer_token,
                    trace_id=effective_trace,
                    policy_reference="masterdb.tantra.retrieve@v1",
                    method="POST",
                    path=f"/tantra/capabilities/{self.capability_id}/retrieve",
                    json_body=retrieve_payload,
                ),
            )
            if retrieve_resp.status_code != 200:
                return {
                    "status": "RETRIEVAL_ERROR",
                    "http_status": retrieve_resp.status_code,
                    "capability_id": self.capability_id,
                    "trace_id": effective_trace,
                    "details": retrieve_resp.text,
                }

            body = retrieve_resp.json()
            expected_digest = body.get("content_digest_sha256")
            digest_ok = self._verify_content_digest(body.get("data"), expected_digest)
            if digest_ok is False:
                return {
                    "status": "DIGEST_MISMATCH",
                    "capability_id": self.capability_id,
                    "trace_id": effective_trace,
                    "content_digest_sha256": expected_digest,
                    "details": "Retrieved payload SHA-256 digest does not match content_digest_sha256.",
                }

            return {
                "status": "RETRIEVED",
                "capability_id": self.capability_id,
                "trace_id": body.get("trace_id") or effective_trace,
                "request_id": body.get("request_id") or request_id,
                "contract_version": body.get("contract_version"),
                "capability": body.get("capability"),
                "provenance": body.get("provenance"),
                "access_metadata": body.get("access_metadata"),
                "content_digest_sha256": expected_digest,
                "digest_verified": digest_ok,
                "data": body.get("data"),
            }
        except httpx.TimeoutException as exc:
            logger.warning("MASTERDB retrieval timed out (%s).", exc)
            return {
                "status": "TIMEOUT",
                "capability_id": self.capability_id,
                "trace_id": effective_trace,
                "data": None,
                "reason": f"MASTERDB request timed out: {exc}",
            }
        except Exception as exc:
            logger.info("MASTERDB governed retrieval failed (%s); returning OFFLINE_FALLBACK.", exc)
            return {
                "status": "OFFLINE_FALLBACK",
                "capability_id": self.capability_id,
                "trace_id": effective_trace,
                "provenance": None,
                "data": None,
                "reason": str(exc),
            }

    def build_pravah_event(
        self,
        *,
        event_type: str,
        entity_id: str,
        trace_id: str,
        payload: Dict[str, Any],
        entity_type: str = "task",
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Build a strict PravahEvent payload conforming to MASTERDB models_pravah.py."""
        return {
            "event_id": f"evt-{uuid.uuid4().hex[:12]}",
            "topic": "pravah.cmo.events",
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "producer": self.application_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "target_status": None,
            "payload": payload,
            "correlation_id": trace_id,
            "idempotency_key": idempotency_key or f"{entity_id}:{trace_id}:{event_type}",
        }

    def emit_pravah_event(
        self,
        event_payload: Dict[str, Any],
        *,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Emit an immutable governance event to MASTERDB POST /pravah/events with duplicate-write protection."""
        idem_key = str(event_payload.get("idempotency_key") or "").strip()
        if idem_key:
            with self._idempotency_lock:
                existing = self._committed_idempotency_keys.get(idem_key)
                if existing is not None:
                    return {**existing, "deduplicated": True}

        if not self.base_url or self._is_self_loop_url():
            sync_rec = {
                "synced": False,
                "status": "OFFLINE_FALLBACK" if self.allow_local_fallback or not is_production_environment() else "MASTERDB_UNAVAILABLE",
                "event_id": event_payload.get("event_id"),
                "entity_id": event_payload.get("entity_id"),
                "trace_id": trace_id or event_payload.get("correlation_id"),
                "reason": "MASTERDB_URL unavailable or self-loop detected.",
            }
            self.last_pravah_sync = sync_rec
            self.pravah_sync_log.append(sync_rec)
            return sync_rec

        eff_trace = trace_id or event_payload.get("correlation_id")
        try:
            resp = self._request(
                "POST",
                "/pravah/events",
                json_body=event_payload,
                header_factory=lambda: self._build_headers(
                    bearer_token=bearer_token,
                    trace_id=eff_trace,
                    policy_reference="masterdb.pravah.events.write@v1",
                    method="POST",
                    path="/pravah/events",
                    json_body=event_payload,
                ),
                timeout=1.5,
                idempotent=bool(idem_key),
            )
            if resp.status_code in (200, 201):
                sync_rec = {
                    "synced": True,
                    "status": "COMMITTED",
                    "http_status": resp.status_code,
                    "event_id": event_payload.get("event_id"),
                    "entity_id": event_payload.get("entity_id"),
                    "trace_id": trace_id or event_payload.get("correlation_id"),
                    "pravah_response": resp.json(),
                }
                if idem_key:
                    with self._idempotency_lock:
                        self._committed_idempotency_keys[idem_key] = sync_rec
            else:
                sync_rec = {
                    "synced": False,
                    "status": f"HTTP_{resp.status_code}",
                    "http_status": resp.status_code,
                    "event_id": event_payload.get("event_id"),
                    "entity_id": event_payload.get("entity_id"),
                    "trace_id": trace_id or event_payload.get("correlation_id"),
                    "reason": resp.text,
                }
        except Exception as exc:
            sync_rec = {
                "synced": False,
                "status": "UNREACHABLE",
                "event_id": event_payload.get("event_id"),
                "entity_id": event_payload.get("entity_id"),
                "trace_id": trace_id or event_payload.get("correlation_id"),
                "reason": str(exc),
            }

        self.last_pravah_sync = sync_rec
        self.pravah_sync_log.append(sync_rec)
        return sync_rec

    def get_pravah_ledger(
        self,
        *,
        entity_id: Optional[str] = None,
        limit: int = 50,
        bearer_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Read Pravah replay ledger entries from MASTERDB GET /pravah/ledger."""
        if not self.base_url or self._is_self_loop_url():
            return {
                "connected": False,
                "status": "LOCAL_STORE_FALLBACK",
                "entries": [],
                "local_sync_log": list(self.pravah_sync_log[-limit:]),
            }
        params: Dict[str, Any] = {"limit": limit}
        if entity_id:
            params["entity_id"] = entity_id
        try:
            resp = self._request(
                "GET",
                "/pravah/ledger",
                params=params,
                header_factory=lambda: self._build_headers(
                    bearer_token=bearer_token,
                    policy_reference="masterdb.pravah.ledger.read@v1",
                    method="GET",
                    path="/pravah/ledger",
                ),
            )
            if resp.status_code == 200:
                return {
                    "connected": True,
                    "status": "MASTERDB_CONNECTED",
                    "entries": resp.json(),
                    "local_sync_log": list(self.pravah_sync_log[-limit:]),
                }
            return {
                "connected": True,
                "status": f"HTTP_{resp.status_code}",
                "entries": [],
                "reason": resp.text,
                "local_sync_log": list(self.pravah_sync_log[-limit:]),
            }
        except Exception as exc:
            return {
                "connected": False,
                "status": "MASTERDB_UNCONNECTED",
                "entries": [],
                "reason": str(exc),
                "local_sync_log": list(self.pravah_sync_log[-limit:]),
            }

    def _workflow_headers(
        self,
        *,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        if_match: Optional[int] = None,
        tenant_id: Optional[str] = None,
        policy_reference: str = "masterdb.cmo.workflows.read@v1",
        method: str = "POST",
        path: str = "/cmo/workflows",
        json_body: Optional[Any] = None,
    ) -> Dict[str, str]:
        headers = self._build_headers(
            bearer_token=bearer_token,
            trace_id=trace_id,
            policy_reference=policy_reference,
            method=method,
            path=path,
            json_body=json_body,
        )
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        if if_match is not None:
            headers["If-Match"] = f'"{if_match}"'
        eff_tenant = (tenant_id if tenant_id is not None else api_settings.masterdb_tenant_id).strip()
        if eff_tenant:
            headers["X-Tenant-Id"] = eff_tenant
        return headers

    def create_remote_workflow(
        self,
        record: WorkflowRecord,
        *,
        bearer_token: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Persist a new WorkflowRecord remotely via POST /cmo/workflows."""
        if not self.base_url or self._is_self_loop_url():
            return {"synced": False, "status": self._fallback_status(), "reason": "MASTERDB_URL unavailable or self-loop."}
        idem = idempotency_key or f"create:{record.request_id}:{record.created_at}"
        create_body = {"record": record.model_dump(mode="json")}
        try:
            resp = self._request(
                "POST",
                "/cmo/workflows",
                json_body=create_body,
                header_factory=lambda: self._workflow_headers(
                    bearer_token=bearer_token,
                    trace_id=record.trace_id,
                    idempotency_key=idem,
                    tenant_id=tenant_id,
                    policy_reference="masterdb.cmo.workflows.write@v1",
                    method="POST",
                    path="/cmo/workflows",
                    json_body=create_body,
                ),
                idempotent=True,
            )
            if resp.status_code in (200, 201):
                body = resp.json()
                ver = int(body.get("version", 1))
                self._remote_versions[record.request_id] = ver
                res = {"synced": True, "status": "COMMITTED", "http_status": resp.status_code, "version": ver, "envelope": body}
                self.last_remote_workflow_sync = res
                return res
            res = {"synced": False, "status": f"HTTP_{resp.status_code}", "http_status": resp.status_code, "reason": resp.text}
            self.last_remote_workflow_sync = res
            return res
        except Exception as exc:
            res = {"synced": False, "status": "UNREACHABLE", "reason": str(exc)}
            self.last_remote_workflow_sync = res
            return res

    def get_remote_workflow(
        self,
        request_id: str,
        *,
        bearer_token: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Retrieve a WorkflowRecord remotely via GET /cmo/workflows/{request_id}."""
        if not self.base_url or self._is_self_loop_url():
            return {"connected": False, "status": self._fallback_status(), "record": None}
        try:
            resp = self._request(
                "GET",
                f"/cmo/workflows/{request_id}",
                header_factory=lambda: self._workflow_headers(
                    bearer_token=bearer_token,
                    tenant_id=tenant_id,
                    policy_reference="masterdb.cmo.workflows.read@v1",
                    method="GET",
                    path=f"/cmo/workflows/{request_id}",
                ),
            )
            if resp.status_code == 200:
                body = resp.json()
                ver = int(body.get("version", 1))
                self._remote_versions[request_id] = ver
                return {"connected": True, "status": "OK", "version": ver, "envelope": body, "record": WorkflowRecord(**body["record"])}
            return {"connected": True, "status": f"HTTP_{resp.status_code}", "http_status": resp.status_code, "record": None, "reason": resp.text}
        except Exception as exc:
            return {"connected": False, "status": "UNREACHABLE", "record": None, "reason": str(exc)}

    def list_remote_workflows(
        self,
        *,
        status_filter: Optional[str] = None,
        department: Optional[str] = None,
        limit: int = 50,
        cursor: Optional[str] = None,
        bearer_token: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List tenant-scoped WorkflowRecords via GET /cmo/workflows."""
        if not self.base_url or self._is_self_loop_url():
            return {"connected": False, "status": self._fallback_status(), "items": [], "count": 0}
        params: Dict[str, Any] = {"limit": limit}
        if status_filter:
            params["status"] = status_filter
        if department:
            params["department"] = department
        if cursor:
            params["cursor"] = cursor
        try:
            resp = self._request(
                "GET",
                "/cmo/workflows",
                params=params,
                header_factory=lambda: self._workflow_headers(
                    bearer_token=bearer_token,
                    tenant_id=tenant_id,
                    policy_reference="masterdb.cmo.workflows.read@v1",
                    method="GET",
                    path="/cmo/workflows",
                ),
            )
            if resp.status_code == 200:
                body = resp.json()
                return {"connected": True, "status": "OK", **body}
            return {"connected": True, "status": f"HTTP_{resp.status_code}", "items": [], "count": 0, "reason": resp.text}
        except Exception as exc:
            return {"connected": False, "status": "UNREACHABLE", "items": [], "count": 0, "reason": str(exc)}

    def update_remote_workflow(
        self,
        record: WorkflowRecord,
        *,
        expected_version: Optional[int] = None,
        bearer_token: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a remote WorkflowRecord via PATCH /cmo/workflows/{request_id} with If-Match."""
        if not self.base_url or self._is_self_loop_url():
            return {"synced": False, "status": self._fallback_status(), "reason": "MASTERDB_URL unavailable or self-loop."}
        ver = expected_version if expected_version is not None else self._remote_versions.get(record.request_id, 1)
        idem = idempotency_key or f"update:{record.request_id}:{record.status.value}:{len(record.history)}"
        patch_body: Dict[str, Any] = {
            "status": record.status.value,
            "approval": record.approval.model_dump(mode="json") if record.approval else None,
            "history": record.history,
            "updated_at": record.updated_at,
        }
        try:
            resp = self._request(
                "PATCH",
                f"/cmo/workflows/{record.request_id}",
                json_body=patch_body,
                header_factory=lambda: self._workflow_headers(
                    bearer_token=bearer_token,
                    trace_id=record.trace_id,
                    idempotency_key=idem,
                    if_match=ver,
                    tenant_id=tenant_id,
                    policy_reference="masterdb.cmo.workflows.write@v1",
                    method="PATCH",
                    path=f"/cmo/workflows/{record.request_id}",
                    json_body=patch_body,
                ),
                idempotent=True,
            )
            if resp.status_code == 200:
                body = resp.json()
                new_ver = int(body.get("version", ver + 1))
                self._remote_versions[record.request_id] = new_ver
                res = {"synced": True, "status": "COMMITTED", "http_status": 200, "version": new_ver, "envelope": body}
                self.last_remote_workflow_sync = res
                return res
            res = {"synced": False, "status": f"HTTP_{resp.status_code}", "http_status": resp.status_code, "reason": resp.text}
            self.last_remote_workflow_sync = res
            return res
        except Exception as exc:
            res = {"synced": False, "status": "UNREACHABLE", "reason": str(exc)}
            self.last_remote_workflow_sync = res
            return res

    def save_record(self, record: WorkflowRecord) -> WorkflowRecord:
        """Persist workflow record remotely (/cmo/workflows + /pravah/events); fail closed in prod."""
        wf_sync = (
            self.update_remote_workflow(record)
            if record.request_id in self._remote_versions
            else self.create_remote_workflow(record)
        )
        sync_rec = self._sync_audit_event(record)
        if is_production_environment() and not self.allow_local_fallback:
            if not wf_sync.get("synced"):
                raise MasterDBPersistenceError(
                    f"Production MasterDB persistence failed (WorkflowRecord {wf_sync.get('status')}): "
                    f"{wf_sync.get('reason', 'remote /cmo/workflows sync required')}"
                )
            if not sync_rec.get("synced"):
                raise MasterDBPersistenceError(
                    f"Production MasterDB persistence failed ({sync_rec.get('status')}): {sync_rec.get('reason', 'remote sync required')}"
                )
        saved = super().save_record(record)
        return saved

    def _sync_audit_event(self, record: WorkflowRecord) -> Dict[str, Any]:
        """Synchronize high-watermark governance events to MASTERDB Pravah event bus."""
        pravah_event_type = _WORKFLOW_TO_PRAVAH_EVENT.get(record.status, "STATUS_CHANGED")
        event_payload = self.build_pravah_event(
            event_type=pravah_event_type,
            entity_id=record.request_id,
            trace_id=record.trace_id,
            idempotency_key=f"{record.request_id}:{record.status.value}:{len(record.history)}",
            payload={
                "request_id": record.request_id,
                "trace_id": record.trace_id,
                "workflow_status": record.status.value,
                "department": record.request.department,
                "title": record.request.title,
                "requested_budget": record.request.requested_budget,
                "finalized": record.status in (WorkflowStatus.APPROVED, WorkflowStatus.REJECTED),
            },
        )
        return self.emit_pravah_event(event_payload, trace_id=record.trace_id)

    def get_record(self, request_id: str) -> Optional[WorkflowRecord]:
        return super().get_record(request_id)

    def list_records(self) -> List[WorkflowRecord]:
        return super().list_records()

    def record_decision(
        self,
        request_id: str,
        decision: ApprovalDecision,
    ) -> Optional[WorkflowRecord]:
        """Record human manager approval or rejection and sync /cmo/workflows + Pravah event."""
        updated = super().record_decision(request_id, decision)
        if updated:
            wf_sync = (
                self.update_remote_workflow(updated)
                if updated.request_id in self._remote_versions
                else self.create_remote_workflow(updated)
            )
            sync_rec = self._sync_audit_event(updated)
            if is_production_environment() and not self.allow_local_fallback:
                if not wf_sync.get("synced"):
                    raise MasterDBPersistenceError(
                        f"Production MasterDB decision workflow sync failed ({wf_sync.get('status')}): "
                        f"{wf_sync.get('reason', 'remote /cmo/workflows sync required')}"
                    )
                if not sync_rec.get("synced"):
                    raise MasterDBPersistenceError(
                        f"Production MasterDB decision sync failed ({sync_rec.get('status')}): {sync_rec.get('reason', 'remote sync required')}"
                    )
        return updated
