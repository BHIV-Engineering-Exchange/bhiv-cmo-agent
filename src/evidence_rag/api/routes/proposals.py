"""Proposal lifecycle routes: intake evaluation, approval, rejection, replay, and audit."""
import uuid
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status

from evidence_rag.api.schemas import (
    ProposalEvaluateRequest,
    ProposalApprovalRequest,
    ProposalRejectionRequest,
)
from evidence_rag.workflow_schemas import WorkflowRequest, WorkflowRecord, WorkflowStatus
from evidence_rag.api.dependencies import (
    get_prana_client,
    get_workflow,
    require_tantra_identity,
    require_tantra_token,
)
from evidence_rag.api.prana_client import should_skip_prana_telemetry
from evidence_rag.api.security import ReviewerIdentityMismatchError, TantraIdentity, bind_identity_to_reviewer
from evidence_rag.workflow import DecisionWorkflow, validate_reviewer_identity
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.routes.proposals")

router = APIRouter(tags=["Proposal Governance"])


@router.post("/proposals/evaluate", response_model=WorkflowRecord)
def evaluate_proposal(
    req: ProposalEvaluateRequest,
    workflow: DecisionWorkflow = Depends(get_workflow),
    identity: TantraIdentity = Depends(require_tantra_identity("cmo.proposal.evaluate@v1", "cmo:propose")),
    token: Optional[str] = None,
) -> WorkflowRecord:
    """Submit a campaign proposal for automated evidence evaluation.

    MANDATORY GOVERNANCE GATE:
    The service stops strictly at AWAITING_APPROVAL (or INSUFFICIENT_EVIDENCE / CONFLICT_DETECTED).
    Proposals awaiting review are returned with approval: null. No autonomous approval or external
    ad spend is ever triggered.
    """
    request_id = req.proposal_id or req.request_id
    if not request_id:
        request_id = f"REQ-MKT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    existing = workflow.get_record(request_id)
    if existing is not None and existing.status in (WorkflowStatus.APPROVED, WorkflowStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"WorkflowRecord '{request_id}' is already finalized ({existing.status.value}) and cannot be overwritten.",
        )

    metadata = dict(req.metadata or {})
    if req.channel:
        metadata["channel"] = req.channel

    wf_req = WorkflowRequest(
        request_id=request_id,
        title=req.title,
        proposal_text=req.proposal_text,
        department=req.department or "Marketing",
        requested_budget=req.requested_budget,
        submitted_by=req.submitted_by or "analyst",
        metadata=metadata
    )

    skip_prana = False
    if request_id.strip().upper().startswith("TEST-INDEP-") and isinstance(identity, TantraIdentity):
        skip_prana = _should_skip_prana_telemetry(request_id, identity)
    prana = get_prana_client()
    if not skip_prana:
        prana.emit_transition(
            "cmo_execution_started",
            entity_id=request_id,
            trace_id=request_id,
            actor=req.submitted_by or "analyst",
            payload={"title": req.title, "department": req.department or "Marketing"},
        )

    record = workflow.evaluate_proposal(wf_req)
    # Verification of hard stop: Must not be auto-approved
    if record.status == WorkflowStatus.APPROVED:
        logger.error(f"CRITICAL SAFETY VIOLATION: Proposal {request_id} was auto-approved!")
        record.status = WorkflowStatus.AWAITING_APPROVAL
        record.approval = None
        record = workflow.record_store.save_record(record)

    transition_event = (
        "execution_failed"
        if record.status in (WorkflowStatus.INVALID_REQUEST, WorkflowStatus.INDEX_UNAVAILABLE)
        else "state_changed"
    )
    if not skip_prana:
        prana.emit_transition(
            transition_event,
            entity_id=record.request_id,
            trace_id=record.trace_id,
            actor=req.submitted_by or "analyst",
            payload={"workflow_status": record.status.value},
        )

    return record


def _should_skip_prana_telemetry(proposal_id: str, identity: TantraIdentity) -> bool:
    """Delegate TEST-INDEP-* telemetry skip guard to centralized prana_client helper."""
    return should_skip_prana_telemetry(proposal_id, identity)


def _apply_bound_decision(
    *,
    proposal_id: str,
    decision: str,
    reviewer_identity: str,
    decision_notes: str,
    workflow: DecisionWorkflow,
    caller_identity: TantraIdentity,
) -> WorkflowRecord:
    """Validate reviewer identity, bind to JWT claims (CMO-P1-14), record decision, and emit PRANA events."""
    try:
        clean_reviewer = validate_reviewer_identity(reviewer_identity)
        clean_reviewer, binding_meta = bind_identity_to_reviewer(clean_reviewer, caller_identity)
    except ReviewerIdentityMismatchError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    try:
        updated = workflow.submit_approval(
            request_id=proposal_id,
            decision=decision,
            reviewer=clean_reviewer,
            notes=decision_notes,
        )
        # Preserve HUMAN_APPROVED / HUMAN_REJECTED as latest history[-1] while recording identity binding
        identity_event = {
            "action": "IDENTITY_BOUND",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **binding_meta,
        }
        if updated.history:
            updated.history[-1].update(binding_meta)
            updated.history.insert(-1, identity_event)
        else:
            updated.history.append(identity_event)
        updated = workflow.record_store.save_record(updated)
        if not _should_skip_prana_telemetry(proposal_id, caller_identity):
            prana = get_prana_client()
            prana.emit_transition(
                "approval_granted" if decision == "APPROVED" else "approval_rejected",
                entity_id=proposal_id,
                trace_id=updated.trace_id,
                actor=clean_reviewer,
                payload={"decision": decision, **binding_meta},
            )
            prana.emit_transition(
                "completed",
                entity_id=proposal_id,
                trace_id=updated.trace_id,
                actor=clean_reviewer,
                payload={"status": updated.status.value},
            )
        return updated
    except ValueError as e:
        if "already finalized" in str(e).lower():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/proposals/{proposal_id}/approve", response_model=WorkflowRecord)
def approve_proposal(
    proposal_id: str,
    req: ProposalApprovalRequest,
    token: Optional[str] = None,
    workflow: DecisionWorkflow = Depends(get_workflow),
    identity: TantraIdentity = Depends(require_tantra_identity("cmo.gate.approve@v1", "cmo:approve")),
) -> WorkflowRecord:
    """Submit human managerial approval for a proposal in AWAITING_APPROVAL state.

    Enforces:
    - Reviewer identity validation (QA-001)
    - State transition check (QA-002)
    - Rejection of duplicate decisions with HTTP 409 Conflict (DEFECT-003)
    """
    # 1. Check record existence
    record = workflow.get_record(proposal_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Proposal record '{proposal_id}' not found."
        )

    # 2. Duplicate decision check -> 409 Conflict
    if record.status in (WorkflowStatus.APPROVED, WorkflowStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Proposal '{proposal_id}' has already been finalized with status '{record.status.value}'."
        )

    # 3. State transition validity check
    if record.status not in (WorkflowStatus.AWAITING_APPROVAL, WorkflowStatus.RECOMMENDATION_READY):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Proposal '{proposal_id}' is in state '{record.status.value}' and cannot be approved."
        )

    # 4. Reviewer validation, JWT binding (CMO-P1-14), persistence, and PRANA telemetry
    notes = req.decision_notes or "Managerial approval granted based on documented Q4 strategic alignment."
    return _apply_bound_decision(
        proposal_id=proposal_id,
        decision="APPROVED",
        reviewer_identity=req.reviewer_identity,
        decision_notes=notes,
        workflow=workflow,
        caller_identity=identity,
    )


@router.post("/proposals/{proposal_id}/reject", response_model=WorkflowRecord)
def reject_proposal(
    proposal_id: str,
    req: ProposalRejectionRequest,
    token: Optional[str] = None,
    workflow: DecisionWorkflow = Depends(get_workflow),
    identity: TantraIdentity = Depends(require_tantra_identity("cmo.gate.approve@v1", "cmo:approve")),
) -> WorkflowRecord:
    """Submit human managerial rejection for a proposal with mandatory justification.

    Enforces:
    - Reviewer identity validation (QA-001)
    - Non-empty justification notes
    - Rejection of duplicate decisions with HTTP 409 Conflict (DEFECT-003)
    """
    record = workflow.get_record(proposal_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Proposal record '{proposal_id}' not found."
        )

    if record.status in (WorkflowStatus.APPROVED, WorkflowStatus.REJECTED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Proposal '{proposal_id}' has already been finalized with status '{record.status.value}'."
        )

    # State transition validity check (QA-002 / QA-NEW-002: allow rejecting valid pending or conflicted proposals)
    if record.status not in (
        WorkflowStatus.AWAITING_APPROVAL,
        WorkflowStatus.RECOMMENDATION_READY,
        WorkflowStatus.CONFLICT_DETECTED,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Proposal '{proposal_id}' is in state '{record.status.value}' and cannot be rejected."
        )

    return _apply_bound_decision(
        proposal_id=proposal_id,
        decision="REJECTED",
        reviewer_identity=req.reviewer_identity,
        decision_notes=req.decision_notes,
        workflow=workflow,
        caller_identity=identity,
    )


@router.post("/proposals/{proposal_id}/replay", response_model=WorkflowRecord)
def replay_proposal(
    proposal_id: str,
    workflow: DecisionWorkflow = Depends(get_workflow),
    token: str = Depends(require_tantra_token("cmo.proposal.evaluate@v1", "cmo:propose"))
) -> WorkflowRecord:
    """Replay an existing proposal evaluation deterministically against the knowledge base."""
    record = workflow.get_record(proposal_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Proposal record '{proposal_id}' not found for replay."
        )

    # Store prior decision state before replay re-evaluation (QA-NEW-002)
    prior_status = record.status
    prior_approval = record.approval
    prior_history = list(record.history)

    # Re-evaluate using original request payload without transiently overwriting finalized storage
    is_finalized = prior_status in (WorkflowStatus.APPROVED, WorkflowStatus.REJECTED)
    replayed = workflow.evaluate_proposal(record.request, persist=not is_finalized)

    # If the record had already been finalized (APPROVED or REJECTED), preserve that decision
    if prior_status in (WorkflowStatus.APPROVED, WorkflowStatus.REJECTED):
        replayed.status = prior_status
        replayed.approval = prior_approval
        replayed.history.extend([
            h for h in prior_history if h.get("action") in ("HUMAN_APPROVED", "HUMAN_REJECTED")
        ])
        replayed.history.append({
            "action": "REPLAY_AUDITED",
            "trace_id": replayed.trace_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "notes": f"Deterministic replay re-evaluation executed; preserved prior final decision '{prior_status.value}'."
        })
        replayed = workflow.record_store.save_record(replayed)

    return replayed


@router.get("/proposals/{proposal_id}", response_model=WorkflowRecord)
def get_proposal(
    proposal_id: str,
    workflow: DecisionWorkflow = Depends(get_workflow),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1"))
) -> WorkflowRecord:
    """Retrieve an audit record by proposal ID."""
    record = workflow.get_record(proposal_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Proposal record '{proposal_id}' not found."
        )
    return record


@router.get("/proposals", response_model=List[WorkflowRecord])
def list_proposals(
    workflow: DecisionWorkflow = Depends(get_workflow),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1"))
) -> List[WorkflowRecord]:
    """List all stored proposal audit records."""
    return workflow.list_records()
