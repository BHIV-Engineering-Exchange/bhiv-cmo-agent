"""Read-only ARTHA HTTP adapter and fail-closed write-contract governance gate.

Implements AGT-PI-04 (cmo.artha_economics.v2) targeting BHIV-SYSTEM/bhiv-Ai-Artha:
- Enforces strict HTTP GET read-only access by default.
- Rejects any non-GET mutation unless BOTH runtime write approval is enabled AND
  an approved contract explicitly permits the requested HTTP method and upstream path.
- Degrades cleanly to ARTHA_UNCONNECTED / live_balance_status="UNKNOWN" when ARTHA
  is unconfigured or unreachable, without inventing synthetic ledger numbers.
"""
from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional, Tuple
import uuid
import httpx

from evidence_rag.api.artha_schemas import (
    ArthaConnectionStatus,
    ArthaContractSpec,
    ArthaEconomicsResponse,
    ArthaMode,
    ArthaReadResponse,
    ArthaStatusResponse,
    ArthaWriteResponse,
)
from evidence_rag.api.config import api_settings
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.artha_client")

# Named read-only GET endpoints verified against BHIV-SYSTEM/bhiv-Ai-Artha routes
ARTHA_READ_ENDPOINTS: Dict[str, str] = {
    "health": "/api/health",
    "health_detailed": "/health/detailed",
    "ledger_summary": "/api/v1/ledger/summary",
    "ledger_balances": "/api/v1/ledger/balances",
    "ledger_entries": "/api/v1/ledger/entries",
    "ledger_verify_chain": "/api/v1/ledger/verify-chain",
    "accounts": "/api/v1/accounts",
    "expenses": "/api/v1/expenses",
    "expense_stats": "/api/v1/expenses/stats",
    "reports_dashboard": "/api/v1/reports/dashboard",
    "reports_profit_loss": "/api/v1/reports/profit-loss",
    "reports_balance_sheet": "/api/v1/reports/balance-sheet",
    "reports_cash_flow": "/api/v1/reports/cash-flow",
    "reports_trial_balance": "/api/v1/reports/trial-balance",
    "reports_expense_breakdown": "/api/v1/reports/expense-breakdown",
    "reports_kpis": "/api/v1/reports/kpis",
    "reports_gst_summary": "/api/v1/reports/gst-summary",
    "reports_tds_summary": "/api/v1/reports/tds-summary",
    "gst_summary": "/api/v1/gst/summary",
    "tds_dashboard": "/api/v1/tds/dashboard",
    "governance_status": "/api/v1/governance/status",
    "governance_capabilities": "/api/v1/governance/capabilities",
}

ALLOWED_WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


class ArthaContractViolationError(PermissionError):
    """Raised when an ARTHA write is attempted without an explicitly approved contract."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "ARTHA_READ_ONLY_CONTRACT_REQUIRED",
        contract_id: Optional[str] = None,
        method: Optional[str] = None,
        upstream_path: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.contract_id = contract_id
        self.method = method
        self.upstream_path = upstream_path


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _normalize_path(path: str) -> str:
    """Normalize an ARTHA upstream path and block traversal segments."""
    raw = (path or "").strip()
    if not raw:
        raise ValueError("ARTHA upstream path cannot be empty.")
    base_path = raw.split("?", 1)[0]
    if ".." in base_path.split("/"):
        raise ArthaContractViolationError(
            f"Path traversal segment rejected in ARTHA path '{path}'.",
            error_code="ARTHA_INVALID_PATH",
            upstream_path=path,
        )
    if not base_path.startswith("/"):
        base_path = "/" + base_path
    return base_path


def parse_approved_write_contracts(raw_value: str) -> List[ArthaContractSpec]:
    """Parse ARTHA_APPROVED_WRITE_CONTRACTS cleanly in fail-closed fashion."""
    text = (raw_value or "").strip()
    if not text:
        return []

    if text.startswith("[") or text.startswith("{"):
        try:
            parsed = json.loads(text)
            items = parsed if isinstance(parsed, list) else [parsed]
            return [ArthaContractSpec(**item) for item in items if isinstance(item, dict)]
        except Exception as exc:
            logger.warning("Failed to parse ARTHA_APPROVED_WRITE_CONTRACTS JSON; defaulting empty: %s", exc)
            return []

    # Plain comma-separated contract IDs do not grant path permissions by themselves.
    specs: List[ArthaContractSpec] = []
    for cid in text.split(","):
        cleaned = cid.strip()
        if not cleaned or any(ch in cleaned for ch in "{}[]\"'"):
            continue
        specs.append(
            ArthaContractSpec(
                contract_id=cleaned,
                approved=True,
                allows_write=False,
                allowed_methods=["GET"],
                allowed_paths=[],
                notes="ID-only config entry; write paths must be explicitly specified via JSON contract spec.",
            )
        )
    return specs


class ArthaClient:
    """HTTP adapter for BHIV ARTHA keeping all writes disabled unless contract-approved."""

    def __init__(
        self,
        artha_url: Optional[str] = None,
        api_token: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        read_only: Optional[bool] = None,
        write_contract_approved: Optional[bool] = None,
        approved_write_contracts: Optional[List[ArthaContractSpec]] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        raw_url = (
            api_settings.artha_url if artha_url is None else artha_url
        ).strip().rstrip("/")
        # Strip UI /dashboard suffix so API calls hit /api/v1/* instead of Vite SPA HTML fallback
        if raw_url.endswith("/dashboard"):
            raw_url = raw_url[:-len("/dashboard")]
        self.artha_url = raw_url
        self.api_token = (
            api_settings.artha_api_token if api_token is None else api_token
        ).strip()
        self.timeout_seconds = (
            api_settings.artha_timeout_seconds if timeout_seconds is None else timeout_seconds
        )
        self.read_only = api_settings.artha_read_only if read_only is None else read_only
        self.write_contract_approved = (
            api_settings.artha_write_contract_approved
            if write_contract_approved is None
            else write_contract_approved
        )
        if approved_write_contracts is not None:
            self.approved_write_contracts = list(approved_write_contracts)
        else:
            self.approved_write_contracts = parse_approved_write_contracts(
                api_settings.artha_approved_write_contracts
            )
        self._http_client = http_client
        self.violation_log: List[Dict[str, Any]] = []

    @property
    def is_configured(self) -> bool:
        return bool(self.artha_url)

    @property
    def mode(self) -> ArthaMode:
        has_active_write_contract = (
            not self.read_only
            and self.write_contract_approved
            and any(c.approved and c.allows_write and c.allowed_paths for c in self.approved_write_contracts)
        )
        return ArthaMode.APPROVED_WRITE_ENABLED if has_active_write_contract else ArthaMode.READ_ONLY

    def _build_headers(
        self,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, str]:
        # Prefer dedicated scoped ARTHA API token when configured over local CMO caller token
        token = (self.api_token or bearer_token or "").strip()
        headers = {
            "Accept": "application/json",
            "X-Trace-Id": trace_id or f"cmo-artha-{uuid.uuid4().hex[:12]}",
            "X-BHIV-Source": "CMO_AGENT",
        }
        if token and token != "AUTH_DISABLED":
            headers["Authorization"] = token if token.lower().startswith("bearer ") else f"Bearer {token}"
        return headers

    def _unwrap_payload(self, body: Any) -> Any:
        if isinstance(body, dict) and "success" in body and "data" in body:
            return body["data"]
        return body

    def _record_violation(self, contract_id: Optional[str], method: str, path: str, reason: str) -> None:
        entry = {
            "timestamp": _utc_now_iso(),
            "contract_id": contract_id,
            "method": method,
            "upstream_path": path,
            "reason": reason,
        }
        self.violation_log.append(entry)
        logger.warning("ARTHA governance blocked %s %s (contract=%s): %s", method, path, contract_id, reason)

    def authorize_write(self, contract_id: str, method: str, upstream_path: str) -> ArthaContractSpec:
        """Verify that an explicitly approved contract authorizes a write operation.

        Raises ArthaContractViolationError if ANY governance gate fails.
        """
        normalized_method = (method or "").strip().upper()
        normalized_path = _normalize_path(upstream_path)

        if normalized_method not in ALLOWED_WRITE_METHODS:
            self._record_violation(
                contract_id,
                normalized_method,
                normalized_path,
                f"Unsupported write HTTP method '{normalized_method}'.",
            )
            raise ArthaContractViolationError(
                f"HTTP method '{normalized_method}' is not an allowed write method.",
                error_code="ARTHA_INVALID_WRITE_METHOD",
                contract_id=contract_id,
                method=normalized_method,
                upstream_path=normalized_path,
            )

        if self.read_only or not self.write_contract_approved:
            reason = (
                "ARTHA integration is strictly read-only; no approved write contract is enabled in runtime policy."
            )
            self._record_violation(contract_id, normalized_method, normalized_path, reason)
            raise ArthaContractViolationError(
                reason,
                error_code="ARTHA_READ_ONLY_CONTRACT_REQUIRED",
                contract_id=contract_id,
                method=normalized_method,
                upstream_path=normalized_path,
            )

        matching = next((c for c in self.approved_write_contracts if c.contract_id == contract_id), None)
        if matching is None or not matching.approved or not matching.allows_write:
            reason = f"Contract '{contract_id}' is not approved for ARTHA write operations."
            self._record_violation(contract_id, normalized_method, normalized_path, reason)
            raise ArthaContractViolationError(
                reason,
                error_code="ARTHA_CONTRACT_NOT_APPROVED",
                contract_id=contract_id,
                method=normalized_method,
                upstream_path=normalized_path,
            )

        permitted_methods = {m.strip().upper() for m in matching.allowed_methods}
        if normalized_method not in permitted_methods:
            reason = f"Approved contract '{contract_id}' does not permit HTTP {normalized_method}."
            self._record_violation(contract_id, normalized_method, normalized_path, reason)
            raise ArthaContractViolationError(
                reason,
                error_code="ARTHA_CONTRACT_METHOD_DENIED",
                contract_id=contract_id,
                method=normalized_method,
                upstream_path=normalized_path,
            )

        normalized_allowed_paths = [_normalize_path(p) for p in matching.allowed_paths]
        if normalized_path not in normalized_allowed_paths:
            reason = f"Approved contract '{contract_id}' does not permit path '{normalized_path}'."
            self._record_violation(contract_id, normalized_method, normalized_path, reason)
            raise ArthaContractViolationError(
                reason,
                error_code="ARTHA_CONTRACT_PATH_DENIED",
                contract_id=contract_id,
                method=normalized_method,
                upstream_path=normalized_path,
            )

        return matching

    def _send_request(
        self,
        method: str,
        url: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        headers: Dict[str, str],
    ) -> httpx.Response:
        if self._http_client is not None:
            return self._http_client.request(
                method,
                url,
                params=params,
                json=json_body,
                headers=headers,
                timeout=self.timeout_seconds,
            )
        with httpx.Client(timeout=self.timeout_seconds) as client:
            return client.request(
                method,
                url,
                params=params,
                json=json_body,
                headers=headers,
            )

    def _get_json(
        self,
        upstream_path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Tuple[ArthaConnectionStatus, Optional[Any], Optional[str]]:
        """Execute a strictly read-only HTTP GET request to ARTHA."""
        clean_path = _normalize_path(upstream_path)
        if not self.is_configured:
            return (
                ArthaConnectionStatus.UNCONNECTED,
                None,
                "ARTHA_URL is not configured; operating in read-only unconnected fallback mode.",
            )

        headers = self._build_headers(bearer_token=bearer_token, trace_id=trace_id)
        url = f"{self.artha_url}{clean_path}"

        try:
            resp = self._send_request("GET", url, params=params, headers=headers)

            content_type = (resp.headers.get("content-type") or "").lower()
            if resp.status_code >= 400:
                detail = f"ARTHA returned HTTP {resp.status_code} for GET {clean_path}."
                if "json" in content_type and resp.content:
                    try:
                        err_json = resp.json()
                        msg = err_json.get("message") or err_json.get("detail")
                        up_trace = err_json.get("trace_id")
                        if msg:
                            detail = f"ARTHA HTTP {resp.status_code} ({msg})"
                        if up_trace:
                            detail += f" [trace_id={up_trace}]"
                    except Exception:
                        pass
                return (
                    ArthaConnectionStatus.UNCONNECTED,
                    None,
                    detail,
                )

            if "html" in content_type or resp.text.lstrip().lower().startswith("<!doctype"):
                return (
                    ArthaConnectionStatus.UNCONNECTED,
                    None,
                    f"ARTHA returned HTML SPA fallback instead of JSON for GET {clean_path}.",
                )

            payload = resp.json()
            return ArthaConnectionStatus.CONNECTED, self._unwrap_payload(payload), None
        except Exception as exc:
            logger.info("ARTHA GET %s unavailable (%s); returning ARTHA_UNCONNECTED.", clean_path, exc)
            return ArthaConnectionStatus.UNCONNECTED, None, f"ARTHA unreachable: {exc}"

    def get_status(self, bearer_token: Optional[str] = None) -> ArthaStatusResponse:
        """Check ARTHA upstream /health and report connector governance posture."""
        conn_status, health_data, reason = self._get_json(
            ARTHA_READ_ENDPOINTS["health"],
            bearer_token=bearer_token,
        )
        return ArthaStatusResponse(
            artha_url=self.artha_url or None,
            connection_status=conn_status,
            mode=self.mode,
            read_only=self.mode == ArthaMode.READ_ONLY,
            write_contract_approved=self.write_contract_approved,
            approved_write_contracts=self.approved_write_contracts,
            upstream_health=health_data if isinstance(health_data, dict) else None,
            fallback_reason=reason,
            checked_at=_utc_now_iso(),
        )

    def read_resource(
        self,
        resource: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> ArthaReadResponse:
        """Fetch an allowlisted read-only ARTHA resource by key."""
        if resource not in ARTHA_READ_ENDPOINTS:
            raise ValueError(
                f"Unknown ARTHA read-only resource '{resource}'. Allowed: {', '.join(sorted(ARTHA_READ_ENDPOINTS))}"
            )
        upstream_path = ARTHA_READ_ENDPOINTS[resource]
        conn_status, data, reason = self._get_json(
            upstream_path,
            params=params,
            bearer_token=bearer_token,
            trace_id=trace_id,
        )
        return ArthaReadResponse(
            connection_status=conn_status,
            read_only=True,
            resource=resource,
            upstream_path=upstream_path,
            data=data,
            fallback_reason=reason,
            fetched_at=_utc_now_iso(),
        )

    def get_economics_summary(
        self,
        *,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> ArthaEconomicsResponse:
        """Aggregate read-only ARTHA ledger, report dashboard, marketing expenses, and chain status."""
        warnings: List[str] = []

        ledger_status, ledger_data, ledger_err = self._get_json(
            ARTHA_READ_ENDPOINTS["ledger_summary"],
            bearer_token=bearer_token,
            trace_id=trace_id,
        )
        if ledger_err:
            warnings.append(ledger_err)

        dash_status, dash_data, dash_err = self._get_json(
            ARTHA_READ_ENDPOINTS["reports_dashboard"],
            bearer_token=bearer_token,
            trace_id=trace_id,
        )
        if dash_err and self.is_configured:
            warnings.append(dash_err)

        exp_status, exp_data, exp_err = self._get_json(
            ARTHA_READ_ENDPOINTS["expenses"],
            params={"category": "marketing"},
            bearer_token=bearer_token,
            trace_id=trace_id,
        )
        if exp_err and self.is_configured:
            warnings.append(exp_err)

        chain_status, chain_data, _ = self._get_json(
            ARTHA_READ_ENDPOINTS["ledger_verify_chain"],
            bearer_token=bearer_token,
            trace_id=trace_id,
        )

        marketing_expenses: List[Dict[str, Any]] = []
        if isinstance(exp_data, list):
            marketing_expenses = [item for item in exp_data if isinstance(item, dict)]
        elif isinstance(exp_data, dict):
            raw_list = exp_data.get("expenses") or exp_data.get("items") or []
            if isinstance(raw_list, list):
                marketing_expenses = [item for item in raw_list if isinstance(item, dict)]

        any_connected = any(
            s == ArthaConnectionStatus.CONNECTED
            for s in (ledger_status, dash_status, exp_status, chain_status)
        )
        conn_status = ArthaConnectionStatus.CONNECTED if any_connected else ArthaConnectionStatus.UNCONNECTED
        live_balance_status = "LIVE" if ledger_status == ArthaConnectionStatus.CONNECTED else "UNKNOWN"

        return ArthaEconomicsResponse(
            connection_status=conn_status,
            read_only=True,
            live_balance_status=live_balance_status,
            ledger_summary=ledger_data if isinstance(ledger_data, dict) else None,
            dashboard_summary=dash_data if isinstance(dash_data, dict) else None,
            marketing_expenses=marketing_expenses,
            chain_integrity=chain_data if isinstance(chain_data, dict) else None,
            warnings=warnings,
            fetched_at=_utc_now_iso(),
        )

    def execute_contract_write(
        self,
        *,
        contract_id: str,
        method: str,
        upstream_path: str,
        payload: Optional[Dict[str, Any]] = None,
        bearer_token: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> ArthaWriteResponse:
        """Execute a mutating call ONLY if an approved contract explicitly permits it."""
        approved_spec = self.authorize_write(contract_id, method, upstream_path)
        normalized_method = method.strip().upper()
        clean_path = _normalize_path(upstream_path)

        if not self.is_configured:
            return ArthaWriteResponse(
                contract_id=approved_spec.contract_id,
                allowed=True,
                executed=False,
                method=normalized_method,
                upstream_path=clean_path,
                connection_status=ArthaConnectionStatus.UNCONNECTED,
                result=None,
                detail="Write contract authorized, but ARTHA_URL is not configured.",
                timestamp=_utc_now_iso(),
            )

        headers = self._build_headers(bearer_token=bearer_token, trace_id=trace_id)
        url = f"{self.artha_url}{clean_path}"

        try:
            resp = self._send_request(
                normalized_method,
                url,
                json_body=payload or {},
                headers=headers,
            )

            body = resp.json() if resp.content else None
            if resp.status_code >= 400:
                return ArthaWriteResponse(
                    contract_id=approved_spec.contract_id,
                    allowed=True,
                    executed=False,
                    method=normalized_method,
                    upstream_path=clean_path,
                    connection_status=ArthaConnectionStatus.CONNECTED,
                    result=body,
                    detail=f"ARTHA rejected authorized write with HTTP {resp.status_code}.",
                    timestamp=_utc_now_iso(),
                )

            return ArthaWriteResponse(
                contract_id=approved_spec.contract_id,
                allowed=True,
                executed=True,
                method=normalized_method,
                upstream_path=clean_path,
                connection_status=ArthaConnectionStatus.CONNECTED,
                result=self._unwrap_payload(body),
                detail=f"Executed write under approved contract '{approved_spec.contract_id}'.",
                timestamp=_utc_now_iso(),
            )
        except Exception as exc:
            return ArthaWriteResponse(
                contract_id=approved_spec.contract_id,
                allowed=True,
                executed=False,
                method=normalized_method,
                upstream_path=clean_path,
                connection_status=ArthaConnectionStatus.UNCONNECTED,
                result=None,
                detail=f"Write contract authorized, but ARTHA request failed: {exc}",
                timestamp=_utc_now_iso(),
            )
