"""MASTERDB capability, governed retrieval, 5-pillar validation, and Pravah ledger routes."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from evidence_rag.api.cmo_validation import CMORecordValidator
from evidence_rag.api.dependencies import _resolve_identity_with_policy, get_persistence_adapter, require_tantra_token
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.routes.masterdb")

router = APIRouter(tags=["MASTERDB Runtime Integration"])


class MasterDBRetrieveBody(BaseModel):
    """Governed retrieval parameters for MASTERDB cap-cmo-marketing-intelligence."""

    query_params: Dict[str, Any] = Field(default_factory=dict)
    purpose: str = Field(default="marketing_intelligence", min_length=1)
    trace_id: Optional[str] = None
    validate_records: bool = Field(default=True, description="Run 5-pillar validation if records are returned.")


class ValidateCampaignRecordsBody(BaseModel):
    """Request payload for 5-pillar CMO campaign data validation."""

    records: List[Dict[str, Any]] = Field(..., description="Campaign telemetry records to validate.")
    entity_id: Optional[str] = Field(default=None, description="Optional package/dataset ID for Pravah audit.")
    emit_pravah_event: bool = Field(default=False, description="Optionally emit VALIDATION_COMPLETED event.")
    trace_id: Optional[str] = None
    max_freshness_hours: int = Field(default=48, ge=1, le=720)


@router.get("/masterdb/status")
def get_masterdb_status(
    response: Response,
    adapter: MasterDBPersistenceAdapter = Depends(get_persistence_adapter),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1")),
) -> Dict[str, Any]:
    """Probe MASTERDB liveness, readiness, runtime identity, and Pravah sync state."""
    probe = adapter.check_connection()
    response.headers["X-MASTERDB-Status"] = str(probe.get("status", "LOCAL_STORE_FALLBACK"))
    return probe


@router.get("/masterdb/capability")
def get_masterdb_capability(
    capability_id: Optional[str] = Query(default=None),
    adapter: MasterDBPersistenceAdapter = Depends(get_persistence_adapter),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1")),
) -> Dict[str, Any]:
    """Fetch capability metadata and contract from MASTERDB."""
    return adapter.get_capability_contract(capability_id=capability_id)


@router.post("/masterdb/retrieve")
def retrieve_from_masterdb(
    body: MasterDBRetrieveBody,
    response: Response,
    adapter: MasterDBPersistenceAdapter = Depends(get_persistence_adapter),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1", "cmo:masterdb:retrieve")),
) -> Dict[str, Any]:
    """Execute access-grant + governed capability retrieval against MASTERDB."""
    trace_id = body.trace_id or f"TRC-MDB-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    result = adapter.fetch_marketing_intelligence(
        query_params=body.query_params,
        trace_id=trace_id,
        purpose=body.purpose,
    )
    if body.validate_records and result.get("status") == "RETRIEVED":
        data_block = result.get("data")
        records = data_block.get("records") if isinstance(data_block, dict) else data_block
        if isinstance(records, list) and records:
            result["validation_report"] = CMORecordValidator().validate_slice(records)

    response.headers["X-Trace-Id"] = result.get("trace_id", trace_id)
    response.headers["X-MASTERDB-Status"] = str(result.get("status", "UNKNOWN"))
    return result


def _require_bearer_header(authorization: Optional[str] = Header(None)) -> str:
    """FastAPI dependency: fail closed with 401 before body validation without consuming jti."""
    if not authorization or not authorization.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header. An authoritative Bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    parts = authorization.strip().split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed Authorization header. Format must be 'Bearer <token>'.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return authorization


@router.post("/masterdb/validate-records")
def validate_cmo_records(
    body: ValidateCampaignRecordsBody,
    response: Response,
    adapter: MasterDBPersistenceAdapter = Depends(get_persistence_adapter),
    authorization: str = Depends(_require_bearer_header),
) -> Dict[str, Any]:
    """Run 5-pillar CMO data validation matching MASTERDB CMODataValidationService."""
    if body.emit_pravah_event:
        _resolve_identity_with_policy(
            authorization,
            required_policy="cmo.proposal.evaluate@v1",
            required_permission="cmo:propose",
        )
    else:
        _resolve_identity_with_policy(
            authorization,
            required_policy="cmo.intelligence.read@v1",
            required_permission="cmo:query",
        )
    trace_id = body.trace_id or f"TRC-VAL-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    validator = CMORecordValidator(max_freshness_hours=body.max_freshness_hours)
    report = validator.validate_slice(body.records)
    report["trace_id"] = trace_id

    if body.emit_pravah_event:
        entity_id = body.entity_id or adapter.capability_id
        event = adapter.build_pravah_event(
            event_type="VALIDATION_COMPLETED",
            entity_id=entity_id,
            trace_id=trace_id,
            entity_type="dataset",
            payload={
                "composite_integrity_score": report["composite_integrity_score"],
                "classification": report["classification"],
                "certification_status": report["certification_status"],
                "risk_flags": report["risk_flags"],
            },
        )
        report["pravah_sync"] = adapter.emit_pravah_event(event, trace_id=trace_id)

    response.headers["X-Trace-Id"] = trace_id
    return report


@router.get("/masterdb/pravah/ledger")
def get_masterdb_pravah_ledger(
    entity_id: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    adapter: MasterDBPersistenceAdapter = Depends(get_persistence_adapter),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1")),
) -> Dict[str, Any]:
    """Query MASTERDB Pravah replay ledger and local sync history."""
    return adapter.get_pravah_ledger(entity_id=entity_id, limit=limit)
