"""Versioned Intelligence Contract (cmo.intelligence_output.v1.1.1) & Execution Safety routes."""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from evidence_rag.api.config import api_settings
from evidence_rag.api.contract_validator import (
    load_intelligence_contract_schema,
    validate_intelligence_output,
)
from evidence_rag.api.dependencies import (
    get_niyantran_client,
    get_prana_client,
    get_workflow,
    require_tantra_token,
)
from evidence_rag.api.ecosystem_clients import NiyantranClient
from evidence_rag.api.security import DecisionReplayError, DecisionReplayStore
from evidence_rag.workflow import DecisionWorkflow
from evidence_rag.workflow_schemas import WorkflowStatus

router = APIRouter(tags=["Intelligence Contracts & Execution Guardrails"])


class ExecutionAttemptRequest(BaseModel):
    """Payload attempting campaign publishing or external financial execution."""

    proposal_id: str = Field(..., min_length=1)
    action: str = Field(default="cmo_dry_run", min_length=1)
    contract_id: Optional[str] = Field(default=None)
    execution_id: Optional[str] = Field(default=None)
    issued_at: Optional[str] = Field(default=None)
    dispatch_to_niyantran: bool = Field(default=False)
    parameters: Dict[str, Any] = Field(default_factory=dict)


@router.get("/contracts/intelligence-output")
def get_intelligence_output_contract(token: str = Depends(require_tantra_token("cmo.intelligence.read@v1"))) -> Dict[str, Any]:
    """Inspect active versioned intelligence output contract schema (cmo.intelligence_output.v1.1.1)."""
    try:
        schema = load_intelligence_contract_schema()
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_code": "CONTRACT_SCHEMA_UNAVAILABLE",
                "detail": str(exc),
            },
        ) from exc
    return {
        "contract_id": schema.get("$id", "cmo.intelligence_output.v1.1.1"),
        "title": schema.get("title"),
        "supported_schema_versions": schema.get("properties", {}).get("schema_version", {}).get("enum", []),
        "required_fields": schema.get("required", []),
        "schema": schema,
    }


@router.post("/contracts/intelligence-output/validate")
def validate_intelligence_output_payload(
    payload: Dict[str, Any],
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1", "cmo:query")),
) -> Dict[str, Any]:
    """Validate a payload against Rupam's cmo.intelligence_output.v1.1.1 JSON Schema & semantic rules."""
    try:
        return validate_intelligence_output(payload)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_code": "CONTRACT_SCHEMA_UNAVAILABLE",
                "detail": str(exc),
            },
        ) from exc


@router.get("/prana/status")
def get_prana_telemetry_status(token: str = Depends(require_tantra_token("cmo.intelligence.read@v1"))) -> Dict[str, Any]:
    """Report PRANA state-transition ingest configuration and recent delivery status."""
    return get_prana_client().status_snapshot()


@router.get("/execution/status")
def get_execution_guardrail_status(token: str = Depends(require_tantra_token("cmo.intelligence.read@v1"))) -> Dict[str, Any]:
    """Report campaign publishing / external execution safety boundary state."""
    enabled = bool(api_settings.cmo_execution_enabled and api_settings.cmo_execution_approved_contract_id)
    return {
        "execution_enabled": enabled,
        "status": "AUTHORIZED_EXECUTION_ENABLED" if enabled else "EXECUTION_DISABLED",
        "financial_mutations_blocked": True if not api_settings.artha_write_contract_approved else False,
        "campaign_publishing_disabled": not enabled,
        "approved_contract_id": api_settings.cmo_execution_approved_contract_id or None,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/execution/execute")
def attempt_campaign_execution(
    req: ExecutionAttemptRequest,
    workflow: DecisionWorkflow = Depends(get_workflow),
    niyantran: NiyantranClient = Depends(get_niyantran_client),
    token: str = Depends(require_tantra_token("cmo.execution.handoff@v1", "cmo:approve")),
) -> Dict[str, Any]:
    """Fail-closed execution gate.

    Campaign publishing, ad spend allocation, and real-world side-effect execution remain
    strictly blocked (HTTP 403 EXECUTION_DISABLED) unless BOTH runtime execution is enabled
    with a matching approved contract AND the proposal has explicit human managerial APPROVAL.
    """
    if not api_settings.cmo_execution_enabled or not api_settings.cmo_execution_approved_contract_id:
        get_prana_client().emit_transition(
            "execution_failed",
            entity_id=req.proposal_id,
            trace_id=req.proposal_id,
            payload={"reason": "EXECUTION_DISABLED", "action": req.action},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error_code": "EXECUTION_DISABLED",
                "proposal_id": req.proposal_id,
                "action": req.action,
                "message": "Real-world campaign publishing and financial execution are disabled unless explicitly authorized.",
            },
        )

    if req.contract_id != api_settings.cmo_execution_approved_contract_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error_code": "EXECUTION_CONTRACT_NOT_APPROVED",
                "proposal_id": req.proposal_id,
                "contract_id": req.contract_id,
                "message": "Caller contract_id does not match the approved execution contract.",
            },
        )

    record = workflow.get_record(req.proposal_id)
    if not record or record.status != WorkflowStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error_code": "HUMAN_APPROVAL_REQUIRED",
                "proposal_id": req.proposal_id,
                "message": "Execution requires an explicit APPROVED workflow record signed by a human reviewer.",
            },
        )

    if req.dispatch_to_niyantran:
        approved_by = (
            record.approval.reviewer
            if record.approval and record.approval.reviewer
            else "HUMAN_APPROVER"
        )
        replay_store = DecisionReplayStore(str(workflow.record_store.storage_dir / "decision_replay.db"))
        try:
            replay_store.consume_decision("execution_handoff", req.proposal_id, req.action, approved_by)
            if req.execution_id:
                replay_store.consume_decision("execution_id", req.execution_id, req.action, approved_by)
        except DecisionReplayError as exc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error_code": "DECISION_REPLAY_DETECTED",
                    "proposal_id": req.proposal_id,
                    "execution_id": req.execution_id,
                    "message": str(exc),
                },
            ) from exc
        exec_res = niyantran.participate(
            proposal_id=req.proposal_id,
            action=req.action,
            contract_id=req.contract_id,
            trace_id=record.trace_id,
            approved_by=approved_by,
            parameters=req.parameters,
            execution_id=req.execution_id,
            issued_at=req.issued_at,
        )
        if not exec_res.get("ok"):
            if exec_res.get("status") == "BLOCKED_NOT_CONFIGURED":
                replay_store.release_decision("execution_handoff", req.proposal_id)
                if req.execution_id:
                    replay_store.release_decision("execution_id", req.execution_id)
            get_prana_client().emit_transition(
                "execution_failed",
                entity_id=req.proposal_id,
                trace_id=record.trace_id,
                payload={"reason": exec_res.get("status"), "action": req.action},
            )
            return {
                "executed": False,
                "authorized": True,
                "status": "BLOCKED" if exec_res.get("status") == "BLOCKED_NOT_CONFIGURED" else str(exec_res.get("status")),
                "proposal_id": req.proposal_id,
                "trace_id": record.trace_id,
                "contract_id": req.contract_id,
                "niyantran_result": exec_res,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        return {
            "executed": True,
            "authorized": True,
            "status": "EXECUTED_VIA_NIYANTRAN",
            "proposal_id": req.proposal_id,
            "trace_id": record.trace_id,
            "contract_id": req.contract_id,
            "execution_id": exec_res.get("execution_id"),
            "niyantran_result": exec_res,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    return {
        "executed": False,
        "authorized": True,
        "status": "DRY_RUN_AUTHORIZED_ONLY",
        "proposal_id": req.proposal_id,
        "trace_id": record.trace_id,
        "contract_id": req.contract_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
