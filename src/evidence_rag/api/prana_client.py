"""PRANA State-Transition Telemetry Client.

Emits telemetry ONLY on workflow/approval state transitions (never on /query reads):
- cmo_execution_started
- state_changed
- approval_granted
- approval_rejected
- execution_failed
- completed
"""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid
import httpx

from evidence_rag.api.config import api_settings, is_production_environment
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.prana_client")

_AUTHORIZED_TEST_INDEP_ROLES = frozenset({"admin", "bhiv-admin", "tantra-evaluator"})


def should_skip_prana_telemetry(entity_id: str, identity: Optional[Any] = None) -> bool:
    """Centralized guard: skip PRANA telemetry only for authorized TEST-INDEP-* test items."""
    if not (entity_id or "").strip().upper().startswith("TEST-INDEP-"):
        return False
    if not is_production_environment():
        return True
    if identity is None:
        return False
    if getattr(identity, "evaluator_id", None) == "bhiv.cmo.e2e_client.test.v1":
        return True
    caller_roles = {str(r).strip().lower() for r in (getattr(identity, "roles", None) or [])}
    return bool(caller_roles & _AUTHORIZED_TEST_INDEP_ROLES)


PRANA_TRANSITION_EVENTS = frozenset({
    "cmo_execution_started",
    "completed",
    "approval_granted",
    "approval_rejected",
    "execution_failed",
    "state_changed",
})


class PranaClient:
    """HTTP client pushing state-transition events to BHIV PRANA ingest endpoint."""

    def __init__(
        self,
        ingest_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
        base_url: Optional[str] = None,
    ) -> None:
        if ingest_url is not None:
            resolved_ingest = ingest_url.strip().rstrip("/")
        elif base_url is not None:
            clean_base = base_url.strip().rstrip("/")
            resolved_ingest = (
                clean_base if (not clean_base or clean_base.endswith("/prana/ingest")) else f"{clean_base}/prana/ingest"
            )
        else:
            resolved_ingest = api_settings.prana_ingest_url.strip().rstrip("/")
        self.ingest_url = resolved_ingest
        self.api_key = (api_settings.prana_api_key if api_key is None else api_key).strip()
        self.timeout_seconds = (
            api_settings.prana_timeout_seconds if timeout_seconds is None else timeout_seconds
        )
        self._http_client = http_client
        self.last_event: Optional[Dict[str, Any]] = None
        self.event_log: List[Dict[str, Any]] = []

    @property
    def is_configured(self) -> bool:
        return bool(self.ingest_url and self.api_key)

    def status_snapshot(self) -> Dict[str, Any]:
        return {
            "ingest_url": self.ingest_url or None,
            "configured": self.is_configured,
            "allowed_events": sorted(PRANA_TRANSITION_EVENTS),
            "last_event": self.last_event,
            "total_recorded_events": len(self.event_log),
        }

    def emit_transition(
        self,
        event_type: str,
        *,
        entity_id: str,
        trace_id: str,
        actor: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Send a single validated PRANA state-transition event cleanly."""
        if event_type not in PRANA_TRANSITION_EVENTS:
            raise ValueError(
                f"Unsupported PRANA event '{event_type}'. Allowed: {sorted(PRANA_TRANSITION_EVENTS)}"
            )

        event_id = f"prana-{uuid.uuid4().hex[:12]}"
        body = {
            "submission_id": event_id,
            "event_id": event_id,
            "event_type": event_type,
            "source_system": "cmo-agent-v2",
            "service": "CMO_AGENT",
            "entity_id": entity_id,
            "trace_id": trace_id,
            "actor": actor or "CMO_AGENT",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": payload or {},
        }

        if not self.is_configured:
            record = {
                "sent": False,
                "status": "PRANA_KEY_MISSING" if not self.api_key else "PRANA_URL_MISSING",
                "event_type": event_type,
                "entity_id": entity_id,
                "trace_id": trace_id,
            }
            self.last_event = record
            self.event_log.append(record)
            return record

        headers = {
            "Content-Type": "application/json",
            "x-prana-api-key": self.api_key,
            "X-Trace-Id": trace_id,
        }
        try:
            if self._http_client is not None:
                resp = self._http_client.post(
                    self.ingest_url,
                    json=body,
                    headers=headers,
                    timeout=self.timeout_seconds,
                )
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.post(self.ingest_url, json=body, headers=headers)

            if resp.status_code in (200, 201, 202):
                resp_json: Dict[str, Any] = {}
                if resp.content:
                    try:
                        parsed = resp.json()
                        if isinstance(parsed, dict):
                            resp_json = parsed
                    except Exception:
                        resp_json = {}

                accepted = resp_json.get("accepted")
                persisted = resp_json.get("persisted")
                propagation_mode = resp_json.get("propagation_mode")
                server_status = resp_json.get("status")
                is_accepted = True if accepted is None else bool(accepted)

                record = {
                    "sent": is_accepted,
                    "status": "INGESTED" if is_accepted else "PRANA_NOT_ACCEPTED",
                    "http_status": resp.status_code,
                    "event_type": event_type,
                    "entity_id": entity_id,
                    "trace_id": trace_id,
                    "accepted": accepted,
                    "persisted": persisted,
                    "propagation_mode": propagation_mode,
                    "server_status": server_status,
                }
                if resp_json.get("event_id"):
                    record["prana_event_id"] = resp_json.get("event_id")
                if resp_json.get("total_elapsed_ms") is not None:
                    record["total_elapsed_ms"] = resp_json.get("total_elapsed_ms")
                if isinstance(resp_json.get("forwarding_status"), dict):
                    record["forwarding_status"] = resp_json.get("forwarding_status")
            else:
                record = {
                    "sent": False,
                    "status": f"HTTP_{resp.status_code}",
                    "http_status": resp.status_code,
                    "event_type": event_type,
                    "entity_id": entity_id,
                    "trace_id": trace_id,
                    "detail": resp.text,
                }
        except httpx.TimeoutException as exc:
            logger.debug("PRANA ingest timed out (%s): %s", self.ingest_url, exc)
            record = {
                "sent": False,
                "status": "TIMEOUT",
                "event_type": event_type,
                "entity_id": entity_id,
                "trace_id": trace_id,
                "reason": str(exc),
            }
        except Exception as exc:
            logger.debug("PRANA ingest unavailable (%s): %s", self.ingest_url, exc)
            record = {
                "sent": False,
                "status": "PRANA_UNREACHABLE",
                "event_type": event_type,
                "entity_id": entity_id,
                "trace_id": trace_id,
                "reason": str(exc),
            }

        self.last_event = record
        self.event_log.append(record)
        return record

    def verify_replay(self, trace_id: str) -> Dict[str, Any]:
        """Verify whether an emitted trace_id was persisted in PRANA MongoDB via GET /replay/{trace_id}."""
        if not self.ingest_url:
            return {"found": False, "status": "PRANA_URL_MISSING", "trace_id": trace_id}
        base_url = self.ingest_url.rsplit("/prana/ingest", 1)[0].rstrip("/")
        url = f"{base_url}/replay/{trace_id}"
        try:
            if self._http_client is not None:
                resp = self._http_client.get(url, timeout=self.timeout_seconds)
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.get(url)
            if resp.status_code == 200:
                return {"found": True, "status": "VERIFIED_IN_PRANA_DB", "trace_id": trace_id, "data": resp.json()}
            return {"found": False, "status": f"HTTP_{resp.status_code}", "trace_id": trace_id, "detail": resp.text}
        except httpx.TimeoutException as exc:
            return {"found": False, "status": "TIMEOUT", "trace_id": trace_id, "reason": str(exc)}
        except Exception as exc:
            return {"found": False, "status": "PRANA_UNREACHABLE", "trace_id": trace_id, "reason": str(exc)}
