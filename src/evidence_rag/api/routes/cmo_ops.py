"""CMO-side planning, content drafting, channel calendar, internal task, and CXO exchange routes.

Reuses the existing DecisionWorkflow/RAGPipeline, ArthaClient, TANTRA/JWT identity,
local JSON RecordStore directory, and PRANA transition telemetry — zero new DB,
RAG engine, or model gateway.
"""
from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from evidence_rag.api.artha_client import ArthaClient
from evidence_rag.api.artha_schemas import ArthaConnectionStatus
from evidence_rag.api.cmo_ops_schemas import (
    CXOCounterpart,
    CXOExchangeRecord,
    CXOExchangeRequest,
    CampaignPlanRecord,
    CampaignPlanRequest,
    ChannelCalendarEntry,
    ChannelCalendarEntryRequest,
    ContentBriefRecord,
    ContentBriefRequest,
    InternalTaskRecord,
    InternalTaskRequest,
    InternalTaskStatus,
    InternalTaskStatusUpdateRequest,
    utc_now_iso,
)
from evidence_rag.api.cmo_ops_store import CMOOpsStore
from evidence_rag.api.dependencies import (
    get_artha_client,
    get_cxo_client,
    get_ops_store,
    get_prana_client,
    get_workflow,
    require_tantra_identity,
    require_tantra_token,
)
from evidence_rag.api.security import TantraIdentity
from evidence_rag.api.ecosystem_clients import CXOReceiverClient
from evidence_rag.schemas import ResponseStatus
from evidence_rag.workflow import DecisionWorkflow

router = APIRouter(tags=["CMO Operations & Cross-CXO Exchange"])

_LEGAL_TRIGGER_RE = re.compile(
    r"\b(guarantee|best|#1|number\s*one|compare|competitor|privacy|gdpr|hipaa|compliance|claim|cure|certified)\b",
    re.IGNORECASE,
)


def _new_trace(prefix: str) -> str:
    return f"{prefix}-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"


def _ground_with_existing_kernel(workflow: DecisionWorkflow, prompt_text: str) -> Dict[str, Any]:
    """Reuse existing DecisionWorkflow RAGPipeline without creating any parallel RAG/gateway."""
    rag_resp = workflow.ask_policy_question(prompt_text)
    evidence_ids = {
        "document_ids": list(dict.fromkeys(rc.chunk.document_id for rc in rag_resp.evidence)),
        "chunk_ids": [rc.chunk.chunk_id for rc in rag_resp.evidence],
    }
    observed_facts = [
        {
            "statement": c.quote or c.chunk_id,
            "source_document_id": c.document_id,
            "source_chunk_id": c.chunk_id,
            "char_offset": c.char_offset.model_dump() if c.char_offset else None,
            "is_valid": c.is_valid,
        }
        for c in rag_resp.citations
        if c.is_valid
    ]
    return {
        "rag_status": rag_resp.status.value,
        "evidence_ids": evidence_ids,
        "observed_facts": observed_facts,
        "limitations": list(rag_resp.limitations or []),
    }


# =============================================================================
# A. Campaign Planning
# =============================================================================

@router.post("/planning/campaigns", response_model=CampaignPlanRecord, status_code=status.HTTP_201_CREATED)
def create_campaign_plan(
    req: CampaignPlanRequest,
    response: Response,
    workflow: DecisionWorkflow = Depends(get_workflow),
    ops_store: CMOOpsStore = Depends(get_ops_store),
    caller: TantraIdentity = Depends(require_tantra_identity("cmo.ops.plan@v1", "cmo:propose")),
) -> CampaignPlanRecord:
    """Create a structured campaign plan grounded in approved policy/channel evidence."""
    if req.end_date < req.start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Campaign end_date cannot precede start_date.",
        )

    plan_id = _new_trace("PLN-CMO")
    trace_id = _new_trace("TRC-PLN")

    prana = get_prana_client()
    prana.emit_transition(
        "cmo_execution_started",
        entity_id=plan_id,
        trace_id=trace_id,
        actor=caller.actor,
        payload={"type": "campaign_plan", "title": req.title},
    )

    channels_str = ", ".join(req.channels)
    grounding = _ground_with_existing_kernel(
        workflow,
        f"Approved marketing channels, spend ceiling for ${req.planned_budget:,.2f}, and benchmarks for {channels_str}: {req.objective}",
    )

    unknowns: List[str] = []
    if not req.target_icp:
        unknowns.append("Target ICP not specified; Customer segment evidence requires verification.")
    if grounding["rag_status"] == ResponseStatus.INSUFFICIENT_EVIDENCE.value:
        unknowns.append("Corpus lacks sufficient historical benchmark evidence for one or more requested channels.")
    unknowns.append("Live market/competitor telemetry is blocked pending an approved ecosystem research tool.")

    inferences = [
        f"Planned budget ${req.planned_budget:,.2f} across [{channels_str}] remains draft-only until human approval gate sign-off."
    ]
    assumptions = [
        "Assumes planned spend allocations remain subject to DOC-MKT-002 policy caps and manager approval.",
        "Real-world campaign publishing and financial disbursement remain disabled unless explicitly authorized.",
    ]

    plan_status = (
        grounding["rag_status"]
        if grounding["rag_status"] in (ResponseStatus.CONFLICT_DETECTED.value, ResponseStatus.INSUFFICIENT_EVIDENCE.value)
        else "AWAITING_APPROVAL"
    )

    record = CampaignPlanRecord(
        plan_id=plan_id,
        trace_id=trace_id,
        title=req.title,
        objective=req.objective,
        target_icp=req.target_icp,
        channels=req.channels,
        planned_budget=req.planned_budget,
        start_date=req.start_date,
        end_date=req.end_date,
        kpis=req.kpis,
        proposal_id=req.proposal_id,
        status=plan_status,
        evidence_ids=grounding["evidence_ids"],
        observed_facts=grounding["observed_facts"],
        inferences=inferences,
        assumptions=assumptions,
        unknowns=unknowns,
        created_by=caller.actor,
    )
    ops_store.save_item("campaign_plans", "plan_id", record.model_dump())

    prana.emit_transition(
        "state_changed",
        entity_id=plan_id,
        trace_id=trace_id,
        actor=caller.actor,
        payload={"status": record.status},
    )
    response.headers["X-Trace-Id"] = trace_id
    return record


@router.get("/planning/campaigns", response_model=List[CampaignPlanRecord])
def list_campaign_plans(
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> List[CampaignPlanRecord]:
    """List persisted CMO campaign plans."""
    return [CampaignPlanRecord(**item) for item in ops_store.list_items("campaign_plans")]


@router.get("/planning/campaigns/{plan_id}", response_model=CampaignPlanRecord)
def get_campaign_plan(
    plan_id: str,
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> CampaignPlanRecord:
    """Retrieve a single persisted campaign plan by ID."""
    found = ops_store.get_item("campaign_plans", "plan_id", plan_id)
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Campaign plan '{plan_id}' not found.")
    return CampaignPlanRecord(**found)


# =============================================================================
# B. Content Briefs & Drafts
# =============================================================================

@router.post("/content/briefs", response_model=ContentBriefRecord, status_code=status.HTTP_201_CREATED)
def create_content_brief(
    req: ContentBriefRequest,
    response: Response,
    workflow: DecisionWorkflow = Depends(get_workflow),
    ops_store: CMOOpsStore = Depends(get_ops_store),
    caller: TantraIdentity = Depends(require_tantra_identity("cmo.ops.plan@v1", "cmo:propose")),
) -> ContentBriefRecord:
    """Create a grounded content brief/draft held at DRAFT_AWAITING_APPROVAL (no external publishing)."""
    if req.campaign_plan_id:
        plan = ops_store.get_item("campaign_plans", "plan_id", req.campaign_plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Referenced campaign_plan_id '{req.campaign_plan_id}' not found.",
            )

    brief_id = _new_trace("BRF-CMO")
    trace_id = _new_trace("TRC-BRF")

    grounding = _ground_with_existing_kernel(
        workflow,
        f"What opt-in consent, privacy disclosure, and brand compliance rules apply to {req.channel} {req.format_type.value} content?",
    )
    requires_legal = bool(_LEGAL_TRIGGER_RE.search(f"{req.title} {req.key_message} {req.cta or ''}"))

    unknowns = ["Customer/Product proof points require approved product/CLO review prior to external publishing."]
    if not grounding["observed_facts"]:
        unknowns.append("No direct brand compliance citation matched; manual BRAND_LEGAL_GATE review required.")

    record = ContentBriefRecord(
        brief_id=brief_id,
        trace_id=trace_id,
        campaign_plan_id=req.campaign_plan_id,
        title=req.title,
        channel=req.channel,
        format_type=req.format_type,
        target_audience=req.target_audience,
        key_message=req.key_message,
        cta=req.cta,
        requires_legal_review=requires_legal,
        evidence_ids=grounding["evidence_ids"],
        observed_facts=grounding["observed_facts"],
        assumptions=["Draft asset only — zero external posts or ad publications occur prior to human sign-off."],
        unknowns=unknowns,
        created_by=caller.actor,
    )
    ops_store.save_item("content_briefs", "brief_id", record.model_dump())

    get_prana_client().emit_transition(
        "state_changed",
        entity_id=brief_id,
        trace_id=trace_id,
        actor=caller.actor,
        payload={"type": "content_brief", "status": record.status, "requires_legal_review": requires_legal},
    )
    response.headers["X-Trace-Id"] = trace_id
    return record


@router.get("/content/briefs", response_model=List[ContentBriefRecord])
def list_content_briefs(
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> List[ContentBriefRecord]:
    """List persisted content briefs/drafts."""
    return [ContentBriefRecord(**item) for item in ops_store.list_items("content_briefs")]


@router.get("/content/briefs/{brief_id}", response_model=ContentBriefRecord)
def get_content_brief(
    brief_id: str,
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> ContentBriefRecord:
    """Retrieve a single content brief by ID."""
    found = ops_store.get_item("content_briefs", "brief_id", brief_id)
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Content brief '{brief_id}' not found.")
    return ContentBriefRecord(**found)


# =============================================================================
# C. Channel Calendar
# =============================================================================

@router.post("/calendar/entries", response_model=ChannelCalendarEntry, status_code=status.HTTP_201_CREATED)
def create_calendar_entry(
    req: ChannelCalendarEntryRequest,
    response: Response,
    ops_store: CMOOpsStore = Depends(get_ops_store),
    caller: TantraIdentity = Depends(require_tantra_identity("cmo.ops.plan@v1", "cmo:propose")),
) -> ChannelCalendarEntry:
    """Schedule a planned channel calendar slot held at PLANNED_AWAITING_APPROVAL."""
    if req.campaign_plan_id and not ops_store.get_item("campaign_plans", "plan_id", req.campaign_plan_id):
        raise HTTPException(status_code=404, detail=f"Campaign plan '{req.campaign_plan_id}' not found.")
    if req.brief_id and not ops_store.get_item("content_briefs", "brief_id", req.brief_id):
        raise HTTPException(status_code=404, detail=f"Content brief '{req.brief_id}' not found.")

    entry_id = _new_trace("CAL-CMO")
    trace_id = _new_trace("TRC-CAL")

    entry = ChannelCalendarEntry(
        entry_id=entry_id,
        trace_id=trace_id,
        campaign_plan_id=req.campaign_plan_id,
        brief_id=req.brief_id,
        channel=req.channel,
        title=req.title,
        scheduled_date=req.scheduled_date,
        owner=req.owner,
        dependencies=req.dependencies,
        created_by=caller.actor,
    )
    ops_store.save_item("calendar_entries", "entry_id", entry.model_dump())

    get_prana_client().emit_transition(
        "state_changed",
        entity_id=entry_id,
        trace_id=trace_id,
        actor=caller.actor,
        payload={"type": "calendar_entry", "status": entry.status, "scheduled_date": entry.scheduled_date},
    )
    response.headers["X-Trace-Id"] = trace_id
    return entry


@router.get("/calendar/entries", response_model=List[ChannelCalendarEntry])
def list_calendar_entries(
    channel: Optional[str] = Query(default=None),
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> List[ChannelCalendarEntry]:
    """List planned channel calendar entries sorted by scheduled_date."""
    items = [ChannelCalendarEntry(**item) for item in ops_store.list_items("calendar_entries")]
    if channel:
        items = [i for i in items if i.channel.lower() == channel.strip().lower()]
    items.sort(key=lambda x: x.scheduled_date)
    return items


# =============================================================================
# D. Internal Task Creation & Tracking
# =============================================================================

@router.post("/tasks", response_model=InternalTaskRecord, status_code=status.HTTP_201_CREATED)
def create_internal_task(
    req: InternalTaskRequest,
    response: Response,
    ops_store: CMOOpsStore = Depends(get_ops_store),
    caller: TantraIdentity = Depends(require_tantra_identity("cmo.ops.plan@v1", "cmo:propose")),
) -> InternalTaskRecord:
    """Create a traceable internal marketing/GTM task with owner and dependencies."""
    if req.related_plan_id and not ops_store.get_item("campaign_plans", "plan_id", req.related_plan_id):
        raise HTTPException(status_code=404, detail=f"Related campaign plan '{req.related_plan_id}' not found.")

    task_id = _new_trace("TSK-CMO")
    trace_id = _new_trace("TRC-TSK")
    now_iso = utc_now_iso()

    record = InternalTaskRecord(
        task_id=task_id,
        trace_id=trace_id,
        title=req.title,
        description=req.description,
        owner=req.owner,
        department=req.department,
        priority=req.priority,
        due_date=req.due_date,
        dependencies=req.dependencies,
        related_plan_id=req.related_plan_id,
        created_by=caller.actor,
        created_at=now_iso,
        updated_at=now_iso,
        history=[{
            "action": "TASK_CREATED",
            "status": InternalTaskStatus.OPEN.value,
            "actor": caller.actor,
            "timestamp": now_iso,
        }],
    )
    ops_store.save_item("internal_tasks", "task_id", record.model_dump())

    get_prana_client().emit_transition(
        "state_changed",
        entity_id=task_id,
        trace_id=trace_id,
        actor=caller.actor,
        payload={"type": "internal_task", "status": record.status.value, "owner": record.owner},
    )
    response.headers["X-Trace-Id"] = trace_id
    return record


@router.get("/tasks", response_model=List[InternalTaskRecord])
def list_internal_tasks(
    status_filter: Optional[InternalTaskStatus] = Query(default=None, alias="status"),
    owner: Optional[str] = Query(default=None),
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> List[InternalTaskRecord]:
    """List internal CMO tasks with optional status and owner filters."""
    items = [InternalTaskRecord(**item) for item in ops_store.list_items("internal_tasks")]
    if status_filter is not None:
        items = [i for i in items if i.status == status_filter]
    if owner:
        items = [i for i in items if owner.strip().lower() in i.owner.lower()]
    return items


@router.get("/tasks/{task_id}", response_model=InternalTaskRecord)
def get_internal_task(
    task_id: str,
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> InternalTaskRecord:
    """Retrieve a single internal task by ID."""
    found = ops_store.get_item("internal_tasks", "task_id", task_id)
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task '{task_id}' not found.")
    return InternalTaskRecord(**found)


@router.patch("/tasks/{task_id}/status", response_model=InternalTaskRecord)
def update_internal_task_status(
    task_id: str,
    req: InternalTaskStatusUpdateRequest,
    response: Response,
    ops_store: CMOOpsStore = Depends(get_ops_store),
    caller: TantraIdentity = Depends(require_tantra_identity("cmo.ops.plan@v1", "cmo:propose")),
) -> InternalTaskRecord:
    """Transition an internal task status cleanly and append an audit history entry."""
    found = ops_store.get_item("internal_tasks", "task_id", task_id)
    if not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task '{task_id}' not found.")

    now_iso = utc_now_iso()
    record = InternalTaskRecord(**found)
    prior_status = record.status.value
    record.status = req.status
    record.updated_at = now_iso
    record.history.append({
        "action": "STATUS_UPDATED",
        "from_status": prior_status,
        "to_status": req.status.value,
        "notes": req.notes,
        "actor": caller.actor,
        "timestamp": now_iso,
    })
    ops_store.save_item("internal_tasks", "task_id", record.model_dump())

    prana_event = "completed" if req.status == InternalTaskStatus.COMPLETED else "state_changed"
    get_prana_client().emit_transition(
        prana_event,
        entity_id=task_id,
        trace_id=record.trace_id,
        actor=caller.actor,
        payload={"from_status": prior_status, "to_status": req.status.value},
    )
    response.headers["X-Trace-Id"] = record.trace_id
    return record


# =============================================================================
# E. Cross-CXO Request / Response Exchange (CMO-PO-09 Section 1)
# =============================================================================

@router.post("/cxo/exchange", response_model=CXOExchangeRecord)
def execute_cxo_exchange(
    req: CXOExchangeRequest,
    response: Response,
    artha: ArthaClient = Depends(get_artha_client),
    cxo_client: CXOReceiverClient = Depends(get_cxo_client),
    ops_store: CMOOpsStore = Depends(get_ops_store),
    caller: TantraIdentity = Depends(require_tantra_identity("cmo.ops.plan@v1", "cmo:propose")),
) -> CXOExchangeRecord:
    """Create an auditable cross-CXO exchange envelope without simulating unverified services.

    - Routes CFO_ARTHA exchanges strictly read-only through ArthaClient when live;
      otherwise records explicit BLOCKED / UNKNOWN posture with zero fabricated figures.
    - Marks external unconfigured CXO endpoints (CEO, CTO, COO, CHRO_SAMPADA, CISO_VAJRA,
      CLO, PMO_SETU) explicitly BLOCKED with audit trail and idempotency support.
    """
    if req.idempotency_key:
        existing = ops_store.find_by_idempotency_key("cxo_exchanges", req.idempotency_key)
        if existing:
            rec = CXOExchangeRecord(**existing)
            response.headers["X-Trace-Id"] = rec.trace_id
            response.headers["X-Idempotent-Replay"] = "true"
            return rec

    request_id = _new_trace("CXO-REQ")
    trace_id = _new_trace("TRC-CXO")
    corr_id = req.correlation_id or trace_id
    req_ts = utc_now_iso()

    permission_ctx = {
        "actor": caller.actor,
        "roles": caller.roles,
        "auth_method": caller.auth_method,
        "tantra_verified": caller.is_tantra_verified,
        "read_only": True,
    }

    exch_status = "BLOCKED"
    resp_payload: Optional[Dict[str, Any]] = None
    err_obj: Optional[Dict[str, Any]] = None

    if req.destination == CXOCounterpart.CFO_ARTHA:
        econ = artha.get_economics_summary(trace_id=trace_id)
        resp_payload = {
            "contract": econ.contract_name,
            "connection_status": econ.connection_status.value,
            "live_balance_status": econ.live_balance_status,
            "read_only": True,
            "ledger_summary": econ.ledger_summary,
            "marketing_expenses_count": len(econ.marketing_expenses),
            "policy_cap_reference": econ.policy_cap_reference,
        }
        if econ.connection_status == ArthaConnectionStatus.CONNECTED:
            exch_status = "ROUTED_READ_ONLY"
        else:
            exch_status = "BLOCKED"
            err_obj = {
                "error_code": "ARTHA_UNCONNECTED",
                "detail": "ARTHA live financial endpoint is offline/unconfigured; live_balance_status=UNKNOWN.",
            }
    else:
        req_payload = {
            "subject": req.subject,
            "purpose": req.purpose,
            **req.payload,
        }
        dispatch_res = cxo_client.dispatch_exchange(
            destination=req.destination.value,
            envelope={
                "contract_version": "cmo.cxo_exchange.v1",
                "request_id": request_id,
                "trace_id": trace_id,
                "correlation_id": corr_id,
                "idempotency_key": req.idempotency_key,
                "source": "CMO_AGENT",
                "destination": req.destination.value,
                "caller_actor": caller.actor,
                "permission_context": permission_ctx,
                "request_timestamp": req_ts,
                "evidence_refs": req.evidence_refs,
                "payload": req_payload,
            },
            trace_id=trace_id,
            correlation_id=corr_id,
            idempotency_key=req.idempotency_key,
        )
        if dispatch_res.get("ok"):
            exch_status = "ROUTED"
            resp_payload = {
                "http_status": dispatch_res.get("http_status"),
                "upstream_data": dispatch_res.get("data"),
                "dispatched_at": dispatch_res.get("timestamp"),
            }
        elif dispatch_res.get("status") == "BLOCKED_NOT_CONFIGURED":
            exch_status = "BLOCKED"
            err_obj = {
                "error_code": "CXO_UPSTREAM_NOT_CONNECTED",
                "detail": (
                    f"Live {req.destination.value} upstream endpoint is not connected/configured in this runtime; "
                    "request persisted cleanly without simulating an external CXO response."
                ),
            }
        else:
            exch_status = "TIMEOUT" if dispatch_res.get("status") == "TIMEOUT" else "FAILED"
            err_obj = {
                "error_code": dispatch_res.get("status", "CXO_DISPATCH_FAILED"),
                "detail": dispatch_res.get("reason") or f"CXO dispatch to {req.destination.value} failed.",
            }
            if dispatch_res.get("data") is not None:
                resp_payload = {"upstream_data": dispatch_res.get("data")}

    resp_ts = utc_now_iso()
    record = CXOExchangeRecord(
        request_id=request_id,
        trace_id=trace_id,
        correlation_id=corr_id,
        idempotency_key=req.idempotency_key,
        destination=req.destination,
        caller_actor=caller.actor,
        permission_context=permission_ctx,
        request_timestamp=req_ts,
        response_timestamp=resp_ts,
        status=exch_status,
        evidence_refs=req.evidence_refs,
        request_payload={
            "subject": req.subject,
            "purpose": req.purpose,
            **req.payload,
        },
        response_payload=resp_payload,
        error=err_obj,
        audit_record={
            "recorded_at": resp_ts,
            "source": "CMO_AGENT",
            "destination": req.destination.value,
            "trace_id": trace_id,
            "status": exch_status,
        },
    )
    ops_store.save_item("cxo_exchanges", "request_id", record.model_dump())

    get_prana_client().emit_transition(
        "state_changed",
        entity_id=request_id,
        trace_id=trace_id,
        actor=caller.actor,
        payload={"type": "cxo_exchange", "destination": req.destination.value, "status": exch_status},
    )
    response.headers["X-Trace-Id"] = trace_id
    return record


@router.get("/cxo/exchanges", response_model=List[CXOExchangeRecord])
def list_cxo_exchanges(
    destination: Optional[CXOCounterpart] = Query(default=None),
    ops_store: CMOOpsStore = Depends(get_ops_store),
    token: str = Depends(require_tantra_token("cmo.ops.plan@v1")),
) -> List[CXOExchangeRecord]:
    """List auditable cross-CXO exchange records."""
    items = [CXOExchangeRecord(**item) for item in ops_store.list_items("cxo_exchanges")]
    if destination is not None:
        items = [i for i in items if i.destination == destination]
    return items
