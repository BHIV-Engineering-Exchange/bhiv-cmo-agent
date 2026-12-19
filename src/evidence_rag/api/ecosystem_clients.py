"""Contract-aligned CMO adapters for Bucket, InsightFlow, VAJRA, and Niyantran (Workflow Executor).

All adapters reuse shared HTTP dispatch and fail closed (BLOCKED / NOT_CONFIGURED / UNREACHABLE)
when credentials or endpoints are absent. Zero synthetic live responses are ever returned.
"""
from datetime import datetime, timezone
import json
import re
from typing import Any, Dict, List, Optional
import uuid
import httpx

from evidence_rag.api.config import api_settings
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.ecosystem_clients")

BUCKET_MAX_PAYLOAD_BYTES = 16 * 1024 * 1024  # 16MB UTF-8 JSON limit per Artifact Envelope v1.0.0


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class _HttpAdapterBase:
    """Shared synchronous HTTP client base with fail-closed status tracking."""

    service_name: str = "ECOSYSTEM"

    def __init__(
        self,
        *,
        base_url: str,
        credential: str,
        timeout_seconds: float,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self.base_url = (base_url or "").strip().rstrip("/")
        self.credential = (credential or "").strip()
        self.timeout_seconds = timeout_seconds
        self._http_client = http_client
        self.last_call: Optional[Dict[str, Any]] = None
        self.call_history: List[Dict[str, Any]] = []

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.credential)

    def _record(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        self.last_call = entry
        self.call_history.append(entry)
        return entry

    def status_snapshot(self) -> Dict[str, Any]:
        return {
            "service": self.service_name,
            "base_url": self.base_url or None,
            "configured": self.is_configured,
            "status": "CONFIGURED_UNEXERCISED" if (self.is_configured and not self.last_call) else (
                self.last_call.get("status") if self.last_call else "BLOCKED_NOT_CONFIGURED"
            ),
            "last_call": self.last_call,
            "call_count": len(self.call_history),
        }

    def _dispatch(
        self,
        method: str,
        path: str,
        *,
        headers: Dict[str, str],
        json_body: Optional[Dict[str, Any]] = None,
        trace_id: Optional[str] = None,
        target_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        if target_url is None and not self.is_configured:
            reason = (
                f"{self.service_name} URL is not configured."
                if not self.base_url
                else f"{self.service_name} credentials/secret are not configured."
            )
            return self._record({
                "ok": False,
                "status": "BLOCKED_NOT_CONFIGURED",
                "service": self.service_name,
                "method": method,
                "path": path,
                "trace_id": trace_id,
                "reason": reason,
                "timestamp": _utc_now_iso(),
            })

        url = target_url.strip().rstrip("/") if target_url else (
            f"{self.base_url}{path}" if self.base_url.endswith(path) is False else self.base_url
        )
        try:
            if self._http_client is not None:
                resp = self._http_client.request(
                    method,
                    url,
                    headers=headers,
                    json=json_body,
                    timeout=self.timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.request(
                        method,
                        url,
                        headers=headers,
                        json=json_body,
                    )

            body: Any = None
            if resp.content:
                try:
                    body = resp.json()
                except Exception:
                    body = {"raw_text": resp.text}

            if 200 <= resp.status_code < 300:
                return self._record({
                    "ok": True,
                    "status": "VERIFIED_RESPONSE",
                    "service": self.service_name,
                    "method": method,
                    "path": path,
                    "http_status": resp.status_code,
                    "trace_id": trace_id,
                    "data": body,
                    "timestamp": _utc_now_iso(),
                })
            return self._record({
                "ok": False,
                "status": f"HTTP_{resp.status_code}",
                "service": self.service_name,
                "method": method,
                "path": path,
                "http_status": resp.status_code,
                "trace_id": trace_id,
                "data": body,
                "reason": f"{self.service_name} rejected {method} {path} with HTTP {resp.status_code}.",
                "timestamp": _utc_now_iso(),
            })
        except httpx.TimeoutException as exc:
            return self._record({
                "ok": False,
                "status": "TIMEOUT",
                "service": self.service_name,
                "method": method,
                "path": path,
                "trace_id": trace_id,
                "reason": f"{self.service_name} request timed out: {exc}",
                "timestamp": _utc_now_iso(),
            })
        except Exception as exc:
            logger.debug("%s call failed (%s): %s", self.service_name, path, exc)
            return self._record({
                "ok": False,
                "status": "UNREACHABLE",
                "service": self.service_name,
                "method": method,
                "path": path,
                "trace_id": trace_id,
                "reason": str(exc),
                "timestamp": _utc_now_iso(),
            })


class BucketClient(_HttpAdapterBase):
    """Adapter for BHIV Bucket Evidence Artifact Store (Artifact Envelope v1.0.0)."""

    service_name = "BUCKET"

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(
            base_url=api_settings.bucket_url if base_url is None else base_url,
            credential=api_settings.bucket_api_key if api_key is None else api_key,
            timeout_seconds=api_settings.bucket_timeout_seconds if timeout_seconds is None else timeout_seconds,
            http_client=http_client,
        )

    @property
    def is_configured(self) -> bool:
        """Bucket port 8012 accepts requests without X-API-Key while BKT-P1-04 is pending."""
        return bool(self.base_url)

    def _headers(self, trace_id: Optional[str] = None) -> Dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if trace_id:
            headers["X-Trace-Id"] = trace_id
        if self.credential:
            headers["X-API-Key"] = self.credential
        return headers

    def get_latest_hash(self, *, trace_id: Optional[str] = None) -> Dict[str, Any]:
        return self._dispatch("GET", "/bucket/latest-hash", headers=self._headers(trace_id), trace_id=trace_id)

    def get_artifact(self, artifact_id: str, *, trace_id: Optional[str] = None) -> Dict[str, Any]:
        """Read back an artifact from Bucket by artifact_id (GET /bucket/artifact/{artifact_id})."""
        return self._dispatch(
            "GET",
            f"/bucket/artifact/{artifact_id}",
            headers=self._headers(trace_id),
            trace_id=trace_id,
        )

    def _resolve_parent_hash(self, parent_hash: Optional[str], *, trace_id: Optional[str] = None) -> str:
        """Use caller parent_hash when provided; otherwise fetch live last_hash from /bucket/latest-hash."""
        candidate = (parent_hash or "").strip()
        if candidate and candidate != "0" * 64:
            return candidate
        if self.is_configured:
            latest = self.get_latest_hash(trace_id=trace_id)
            data = latest.get("data")
            if latest.get("ok") and isinstance(data, dict):
                resolved = str(data.get("last_hash") or data.get("latest_hash") or data.get("hash") or "").strip()
                if resolved:
                    return resolved
        return candidate or ("0" * 64)

    @staticmethod
    def _extract_expected_parent_hash(res: Dict[str, Any]) -> Optional[str]:
        """Extract server-expected parent_hash from Bucket HTTP 400 Invalid parent_hash errors."""
        data = res.get("data")
        detail = data.get("detail") if isinstance(data, dict) else data
        message = detail.get("message", "") if isinstance(detail, dict) else str(detail or "")
        match = re.search(r"Expected:\s*([0-9a-fA-F]{64})", message)
        return match.group(1) if match else None

    def store_artifact(
        self,
        *,
        artifact_id: str,
        artifact_type: str,
        source_system: str = "cmo-agent-v2",
        trace_id: str,
        parent_hash: Optional[str] = None,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Validate 16MB UTF-8 JSON limit and store an immutable Artifact Envelope v1.0.0.

        Aligned with Bucket /bucket/schema-info:
        - Required: artifact_id, trace_id, timestamp_utc, schema_version, source_module_id, artifact_type
        - Optional: parent_hash (fetched from /bucket/latest-hash when omitted), payload
        - Hash is computed server-side by Bucket; no top-level hash or content_sha256 is sent.
        - Retries up to 3 times on HTTP 400 Invalid parent_hash when parent_hash is auto-resolved,
          re-synchronizing against Bucket's fast-advancing append-only chain head.
        """
        content_bytes = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        if len(content_bytes) > BUCKET_MAX_PAYLOAD_BYTES:
            return self._record({
                "ok": False,
                "status": "PAYLOAD_TOO_LARGE",
                "service": self.service_name,
                "method": "POST",
                "path": "/bucket/artifact",
                "trace_id": trace_id,
                "reason": f"Payload size {len(content_bytes)} bytes exceeds 16MB limit.",
                "timestamp": _utc_now_iso(),
            })

        auto_resolve = not ((parent_hash or "").strip() and (parent_hash or "").strip() != "0" * 64)
        resolved_parent_hash = self._resolve_parent_hash(parent_hash, trace_id=trace_id)
        max_attempts = 4 if auto_resolve else 1

        last_res: Dict[str, Any] = {}
        for attempt in range(max_attempts):
            envelope = {
                "schema_version": "1.0.0",
                "artifact_id": artifact_id,
                "artifact_type": artifact_type,
                "source_module_id": source_system,
                "trace_id": trace_id,
                "timestamp_utc": _utc_now_iso(),
                "parent_hash": resolved_parent_hash,
                "payload": payload,
            }
            last_res = self._dispatch(
                "POST",
                "/bucket/artifact",
                headers=self._headers(trace_id),
                json_body=envelope,
                trace_id=trace_id,
            )
            if last_res.get("ok") or not auto_resolve or last_res.get("http_status") != 400:
                return last_res
            expected_hash = self._extract_expected_parent_hash(last_res)
            if not expected_hash or attempt == max_attempts - 1:
                return last_res
            resolved_parent_hash = expected_hash
        return last_res


class InsightFlowClient(_HttpAdapterBase):
    """Adapter for InsightFlow Runtime Telemetry (POST /telemetry/ingest with X-Insight-Token)."""

    service_name = "INSIGHTFLOW"

    def __init__(
        self,
        ingest_url: Optional[str] = None,
        insight_token: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(
            base_url=api_settings.insightflow_url if ingest_url is None else ingest_url,
            credential=api_settings.insightflow_token if insight_token is None else insight_token,
            timeout_seconds=api_settings.insightflow_timeout_seconds if timeout_seconds is None else timeout_seconds,
            http_client=http_client,
        )

    def ingest_decision_telemetry(
        self,
        *,
        event_type: str,
        decision_id: str,
        decision: str,
        reason: str,
        client_id: str = "cmo-agent-v2",
    ) -> Dict[str, Any]:
        """Emit telemetry strictly conforming to InsightFlow contract (decision_id as correlation ID)."""
        payload = {
            "event_type": event_type,
            "decision_id": decision_id,
            "client_id": client_id,
            "decision": decision,
            "reason": reason,
            "timestamp": _utc_now_iso(),
        }
        headers = {
            "Content-Type": "application/json",
            "X-Insight-Token": self.credential,
        }
        target_path = "" if self.base_url.endswith("/telemetry/ingest") else "/telemetry/ingest"
        return self._dispatch(
            "POST",
            target_path or "/telemetry/ingest",
            headers=headers,
            json_body=payload,
            trace_id=decision_id,
        )


class VajraClient(_HttpAdapterBase):
    """Adapter for BHIV VAJRA Security, Canonical Digest, and Permission Services."""

    service_name = "VAJRA"

    def __init__(
        self,
        base_url: Optional[str] = None,
        secret: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(
            base_url=api_settings.vajra_url if base_url is None else base_url,
            credential=api_settings.vajra_secret if secret is None else secret,
            timeout_seconds=api_settings.vajra_timeout_seconds if timeout_seconds is None else timeout_seconds,
            http_client=http_client,
        )

    def _headers(self, trace_id: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.credential}" if self.credential else "",
        }
        if trace_id:
            headers["X-Trace-Id"] = trace_id
        return {k: v for k, v in headers.items() if v}

    def check_permission(
        self,
        *,
        actor: str,
        action: str,
        resource: str,
        trace_id: str,
    ) -> Dict[str, Any]:
        return self._dispatch(
            "POST",
            "/api/v1/permission/check",
            headers=self._headers(trace_id),
            json_body={"actor": actor, "action": action, "resource": resource, "trace_id": trace_id},
            trace_id=trace_id,
        )

    def record_evidence(self, *, evidence_id: str, digest_sha256: str, trace_id: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        return self._dispatch(
            "POST",
            "/api/vajra/evidence/record",
            headers=self._headers(trace_id),
            json_body={
                "evidence_id": evidence_id,
                "digest_sha256": digest_sha256,
                "trace_id": trace_id,
                "metadata": metadata or {},
            },
            trace_id=trace_id,
        )

    def canonical_digest(self, *, payload: Dict[str, Any], trace_id: str) -> Dict[str, Any]:
        return self._dispatch(
            "POST",
            "/api/governance/canonical-digest",
            headers=self._headers(trace_id),
            json_body={"payload": payload, "trace_id": trace_id},
            trace_id=trace_id,
        )


class NiyantranClient(_HttpAdapterBase):
    """Adapter for BHIV Workflow Executor / Niyantran (POST /api/tantra/execution/participate)."""

    service_name = "WORKFLOW_EXECUTOR_NIYANTRAN"

    def __init__(
        self,
        base_url: Optional[str] = None,
        execution_key: Optional[str] = None,
        tenant_id: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        super().__init__(
            base_url=api_settings.niyantran_url if base_url is None else base_url,
            credential=api_settings.tantra_execution_key if execution_key is None else execution_key,
            timeout_seconds=api_settings.niyantran_timeout_seconds if timeout_seconds is None else timeout_seconds,
            http_client=http_client,
        )
        self.tenant_id = (api_settings.niyantran_tenant_id if tenant_id is None else tenant_id).strip() or "ten-bhiv-core"
        self._execution_envelopes: Dict[str, Dict[str, Any]] = {}

    def participate(
        self,
        *,
        proposal_id: str,
        trace_id: str,
        approved_by: str,
        action: str = "cmo_dry_run",
        contract_id: str = "cmo.execution_dry_run.v1",
        parameters: Optional[Dict[str, Any]] = None,
        execution_id: Optional[str] = None,
        issued_at: Optional[str] = None,
        auth_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Dispatch an already human-APPROVED & contract-authorized action to Niyantran.

        Follows Rudra's Niyantran Execution Contract v1.0 (`ten-bhiv-core`, SETU
        governance envelope, `cmo_dry_run` execution block) and preserves exact
        `execution_id`, `trace_id`, `issued_at`, and JSON payload across retries to
        prevent HTTP 409 `contract_mutation`.
        """
        effective_tenant_id = self.tenant_id or "ten-bhiv-core"
        effective_contract_id = (contract_id or "cmo.execution_dry_run.v1").strip()
        effective_action = (action or "cmo_dry_run").strip()
        exec_id = (execution_id or f"exec-{uuid.uuid4().hex[:12]}").strip()

        base_body_without_ts: Dict[str, Any] = {
            "contract_version": "1.0",
            "execution_id": exec_id,
            "trace_id": trace_id,
            "tenant_id": effective_tenant_id,
            "governance": {
                "authority": "SETU",
                "route": "/api/tantra/execution/participate",
                "method": "POST",
                "policy_id": effective_contract_id,
                "decision": "allow",
            },
            "execution": {
                "action": effective_action,
                "requested_outcome": "completed",
                "payload": {
                    "contract_id": effective_contract_id,
                    "proposal_id": proposal_id,
                    "approved_by": approved_by,
                    "parameters": dict(parameters) if parameters is not None else {},
                },
            },
        }

        base_headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "x-execution-key": self.credential,
            "x-tenant-id": effective_tenant_id,
            "x-execution-id": exec_id,
            "x-trace-id": trace_id,
        }

        cached = self._execution_envelopes.get(exec_id)
        cached_without_ts = (
            {k: v for k, v in cached["body"].items() if k != "issued_at"}
            if cached is not None
            else None
        )
        if (
            cached is not None
            and base_body_without_ts == cached_without_ts
            and (issued_at is None or issued_at == cached["issued_at"])
        ):
            ts = cached["issued_at"]
            body = json.loads(json.dumps(cached["body"]))
            headers = dict(cached["headers"])
        else:
            ts = issued_at or _utc_now_iso()
            body = {
                "contract_version": "1.0",
                "execution_id": exec_id,
                "trace_id": trace_id,
                "tenant_id": effective_tenant_id,
                "issued_at": ts,
                "governance": base_body_without_ts["governance"],
                "execution": base_body_without_ts["execution"],
            }
            headers = dict(base_headers)
            if cached is None:
                self._execution_envelopes[exec_id] = {
                    "issued_at": ts,
                    "body": json.loads(json.dumps(body)),
                    "headers": dict(base_headers),
                }

        if auth_token and auth_token != "AUTH_DISABLED":
            headers["x-auth-token"] = auth_token

        result = self._dispatch(
            "POST",
            "/api/tantra/execution/participate",
            headers=headers,
            json_body=body,
            trace_id=trace_id,
        )
        result["execution_id"] = exec_id
        result["issued_at"] = ts
        return result


class CXOReceiverClient(_HttpAdapterBase):
    """Fail-closed outbound dispatcher for configured CXO counterpart webhook/API endpoints."""

    service_name = "CXO_SUITE"

    def __init__(
        self,
        endpoints: Optional[Dict[str, str]] = None,
        api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        resolved = dict(endpoints) if endpoints is not None else self._load_endpoints_from_settings()
        self.endpoints: Dict[str, str] = {
            str(k).strip().upper(): str(v).strip().rstrip("/")
            for k, v in resolved.items()
            if str(k).strip() and str(v).strip()
        }
        super().__init__(
            base_url="",
            credential=api_settings.cxo_api_key if api_key is None else api_key,
            timeout_seconds=api_settings.cxo_timeout_seconds if timeout_seconds is None else timeout_seconds,
            http_client=http_client,
        )

    @staticmethod
    def _load_endpoints_from_settings() -> Dict[str, str]:
        if not api_settings.cxo_endpoints_json:
            return {}
        try:
            parsed = json.loads(api_settings.cxo_endpoints_json)
            return parsed if isinstance(parsed, dict) else {}
        except Exception as exc:
            logger.warning("Invalid CXO_ENDPOINTS_JSON ignored: %s", exc)
            return {}

    @property
    def is_configured(self) -> bool:
        return bool(self.endpoints)

    def status_summary(self) -> Dict[str, Any]:
        return {
            "service": self.service_name,
            "configured": self.is_configured,
            "configured_destinations": sorted(self.endpoints.keys()),
            "status": (
                self.last_call.get("status")
                if self.last_call
                else ("CONFIGURED_UNEXERCISED" if self.is_configured else "BLOCKED_NOT_CONFIGURED")
            ),
            "call_count": len(self.call_history),
        }

    def dispatch_exchange(
        self,
        *,
        destination: str,
        envelope: Dict[str, Any],
        trace_id: str,
        correlation_id: str,
        idempotency_key: Optional[str] = None,
        bearer_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        dest_key = destination.strip().upper()
        endpoint = self.endpoints.get(dest_key)
        if not endpoint:
            return self._record({
                "ok": False,
                "status": "BLOCKED_NOT_CONFIGURED",
                "service": f"CXO_{dest_key}",
                "method": "POST",
                "path": dest_key,
                "trace_id": trace_id,
                "reason": f"Live {dest_key} upstream endpoint is not connected/configured in this runtime.",
                "timestamp": _utc_now_iso(),
            })

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-Trace-Id": trace_id,
            "X-Correlation-Id": correlation_id,
        }
        if idempotency_key:
            headers["X-Idempotency-Key"] = idempotency_key
        if self.credential:
            headers["x-cxo-api-key"] = self.credential
        if bearer_token and bearer_token != "AUTH_DISABLED":
            headers["Authorization"] = f"Bearer {bearer_token}"

        return self._dispatch(
            "POST",
            f"/cxo/{dest_key.lower()}",
            headers=headers,
            json_body=envelope,
            trace_id=trace_id,
            target_url=endpoint,
        )
