"""Shared BHIV ecosystem adapter routes (Bucket, InsightFlow, VAJRA, Niyantran status & bridges)."""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import uuid
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from evidence_rag.api.artha_client import ArthaClient
from evidence_rag.api.config import api_settings
from evidence_rag.api.dependencies import (
    get_artha_client,
    get_bucket_client,
    get_cxo_client,
    get_insightflow_client,
    get_niyantran_client,
    get_persistence_adapter,
    get_prana_client,
    get_vajra_client,
    require_tantra_token,
)
from evidence_rag.api.ecosystem_clients import (
    BucketClient,
    CXOReceiverClient,
    InsightFlowClient,
    NiyantranClient,
    VajraClient,
)
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter
from evidence_rag.api.prana_client import PranaClient

router = APIRouter(tags=["BHIV Ecosystem Integrations"])


class BucketArtifactBody(BaseModel):
    artifact_id: Optional[str] = None
    artifact_type: str = Field(default="cmo_evidence_packet", min_length=2)
    trace_id: Optional[str] = None
    parent_hash: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)


class InsightFlowTelemetryBody(BaseModel):
    event_type: str = Field(..., min_length=2)
    decision_id: str = Field(..., min_length=2)
    decision: str = Field(..., min_length=2)
    reason: str = Field(..., min_length=2)
    client_id: str = Field(default="cmo-agent-v2", min_length=2)


class VajraPermissionCheckBody(BaseModel):
    actor: str = Field(..., min_length=1)
    action: str = Field(..., min_length=1)
    resource: str = Field(..., min_length=1)
    trace_id: Optional[str] = None


class VajraCanonicalDigestBody(BaseModel):
    payload: Dict[str, Any] = Field(default_factory=dict)
    trace_id: Optional[str] = None


@router.get("/integrations/status")
def get_all_integrations_status(
    adapter: MasterDBPersistenceAdapter = Depends(get_persistence_adapter),
    artha: ArthaClient = Depends(get_artha_client),
    prana: PranaClient = Depends(get_prana_client),
    bucket: BucketClient = Depends(get_bucket_client),
    insightflow: InsightFlowClient = Depends(get_insightflow_client),
    vajra: VajraClient = Depends(get_vajra_client),
    niyantran: NiyantranClient = Depends(get_niyantran_client),
    cxo: CXOReceiverClient = Depends(get_cxo_client),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1")),
) -> Dict[str, Any]:
    """Return honest configuration & connection posture across all shared BHIV integrations."""
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "tantra": {
            "strict_rs256": api_settings.auth_strict_rs256,
            "jwks_url": api_settings.auth_jwks_url or None,
            "public_key_configured": bool(api_settings.auth_jwt_public_key or api_settings.auth_jwt_public_key_path),
        },
        "masterdb": adapter.check_connection(),
        "artha": artha.get_status(bearer_token=token).model_dump(),
        "prana": prana.status_snapshot(),
        "bucket": bucket.status_snapshot(),
        "insightflow": insightflow.status_snapshot(),
        "vajra": vajra.status_snapshot(),
        "cxo_suite": cxo.status_summary(),
        "workflow_executor_niyantran": {
            **niyantran.status_snapshot(),
            "execution_enabled": bool(
                api_settings.cmo_execution_enabled and api_settings.cmo_execution_approved_contract_id
            ),
        },
    }


@router.post("/integrations/bucket/artifact")
def push_bucket_artifact(
    body: BucketArtifactBody,
    response: Response,
    bucket: BucketClient = Depends(get_bucket_client),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1", "cmo:propose")),
) -> Dict[str, Any]:
    """Store an immutable Artifact Envelope v1.0.0 packet in Bucket (fail-closed if unconfigured)."""
    trace_id = body.trace_id or f"TRC-BKT-{uuid.uuid4().hex[:8].upper()}"
    artifact_id = body.artifact_id or f"ART-{uuid.uuid4().hex[:8].upper()}"
    res = bucket.store_artifact(
        artifact_id=artifact_id,
        artifact_type=body.artifact_type,
        trace_id=trace_id,
        parent_hash=body.parent_hash,
        payload=body.payload,
    )
    response.headers["X-Trace-Id"] = trace_id
    return res


@router.post("/integrations/insightflow/telemetry")
def push_insightflow_telemetry(
    body: InsightFlowTelemetryBody,
    response: Response,
    insightflow: InsightFlowClient = Depends(get_insightflow_client),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1", "cmo:propose")),
) -> Dict[str, Any]:
    """Forward operational decision telemetry to InsightFlow (X-Insight-Token)."""
    res = insightflow.ingest_decision_telemetry(
        event_type=body.event_type,
        decision_id=body.decision_id,
        decision=body.decision,
        reason=body.reason,
        client_id=body.client_id,
    )
    response.headers["X-Trace-Id"] = body.decision_id
    return res


@router.post("/integrations/vajra/permission-check")
def check_vajra_permission(
    body: VajraPermissionCheckBody,
    response: Response,
    vajra: VajraClient = Depends(get_vajra_client),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1", "cmo:read")),
) -> Dict[str, Any]:
    """Verify actor permission against VAJRA without bypassing authority checks."""
    trace_id = body.trace_id or f"TRC-VJR-{uuid.uuid4().hex[:8].upper()}"
    res = vajra.check_permission(
        actor=body.actor,
        action=body.action,
        resource=body.resource,
        trace_id=trace_id,
    )
    response.headers["X-Trace-Id"] = trace_id
    return res


@router.post("/integrations/vajra/canonical-digest")
def compute_vajra_canonical_digest(
    body: VajraCanonicalDigestBody,
    response: Response,
    vajra: VajraClient = Depends(get_vajra_client),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1", "cmo:read")),
) -> Dict[str, Any]:
    """Compute canonical SHA-256 governance digest via VAJRA."""
    trace_id = body.trace_id or f"TRC-VJR-{uuid.uuid4().hex[:8].upper()}"
    res = vajra.canonical_digest(payload=body.payload, trace_id=trace_id)
    response.headers["X-Trace-Id"] = trace_id
    return res


@router.get("/integrations/prana/replay/{trace_id}")
def verify_prana_replay(
    trace_id: str,
    response: Response,
    prana: PranaClient = Depends(get_prana_client),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1")),
) -> Dict[str, Any]:
    """Verify whether an emitted PRANA trace_id is persisted in PRANA MongoDB (/replay/{trace_id})."""
    response.headers["X-Trace-Id"] = trace_id
    return prana.verify_replay(trace_id)
