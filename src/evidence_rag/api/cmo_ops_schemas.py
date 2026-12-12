"""Schemas for CMO-side planning, content drafting, channel calendar, internal tasks, and cross-CXO exchanges."""
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# =============================================================================
# A. Campaign Planning
# =============================================================================

class CampaignPlanRequest(BaseModel):
    """Structured campaign plan grounded against existing policy RAG corpus."""

    title: str = Field(..., min_length=3)
    objective: str = Field(..., min_length=5)
    target_icp: Optional[str] = None
    channels: List[str] = Field(..., min_length=1)
    planned_budget: float = Field(..., ge=0.0)
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    kpis: List[str] = Field(default_factory=list)
    proposal_id: Optional[str] = None


class CampaignPlanRecord(BaseModel):
    """Persisted campaign plan (always requires human approval; never auto-published)."""

    plan_id: str
    trace_id: str
    contract_version: str = "v1.1.1"
    title: str
    objective: str
    target_icp: Optional[str] = None
    channels: List[str]
    planned_budget: float
    start_date: str
    end_date: str
    kpis: List[str] = Field(default_factory=list)
    proposal_id: Optional[str] = None
    status: str
    requires_human_approval: bool = True
    external_publishing_enabled: bool = False
    evidence_ids: Dict[str, List[str]] = Field(default_factory=lambda: {"document_ids": [], "chunk_ids": []})
    observed_facts: List[Dict[str, Any]] = Field(default_factory=list)
    inferences: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    unknowns: List[str] = Field(default_factory=list)
    created_by: str
    created_at: str = Field(default_factory=utc_now_iso)


# =============================================================================
# B. Content Briefs & Drafts
# =============================================================================

class ContentFormatType(str, Enum):
    ARTICLE = "article"
    SOCIAL_POST = "social_post"
    EMAIL = "email"
    AD_COPY = "ad_copy"
    LANDING_PAGE = "landing_page"


class ContentBriefRequest(BaseModel):
    """Create a structured content brief / draft grounded in corporate brand/compliance rules."""

    campaign_plan_id: Optional[str] = None
    title: str = Field(..., min_length=3)
    channel: str = Field(..., min_length=2)
    format_type: ContentFormatType = ContentFormatType.SOCIAL_POST
    target_audience: str = Field(..., min_length=3)
    key_message: str = Field(..., min_length=5)
    cta: Optional[str] = None


class ContentBriefRecord(BaseModel):
    """Persisted content draft held strictly at DRAFT_AWAITING_APPROVAL prior to publishing."""

    brief_id: str
    trace_id: str
    campaign_plan_id: Optional[str] = None
    title: str
    channel: str
    format_type: ContentFormatType
    target_audience: str
    key_message: str
    cta: Optional[str] = None
    status: str = "DRAFT_AWAITING_APPROVAL"
    requires_human_approval: bool = True
    requires_legal_review: bool = False
    approval_gate: str = "BRAND_LEGAL_GATE"
    external_publishing_enabled: bool = False
    evidence_ids: Dict[str, List[str]] = Field(default_factory=lambda: {"document_ids": [], "chunk_ids": []})
    observed_facts: List[Dict[str, Any]] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    unknowns: List[str] = Field(default_factory=list)
    created_by: str
    created_at: str = Field(default_factory=utc_now_iso)


# =============================================================================
# C. Channel Calendar
# =============================================================================

class ChannelCalendarEntryRequest(BaseModel):
    """Create a planned channel calendar slot (no auto-scheduling to live ad networks)."""

    campaign_plan_id: Optional[str] = None
    brief_id: Optional[str] = None
    channel: str = Field(..., min_length=2)
    title: str = Field(..., min_length=3)
    scheduled_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    owner: str = Field(..., min_length=2)
    dependencies: List[str] = Field(default_factory=list)


class ChannelCalendarEntry(BaseModel):
    """Persisted channel calendar item gated behind approval."""

    entry_id: str
    trace_id: str
    campaign_plan_id: Optional[str] = None
    brief_id: Optional[str] = None
    channel: str
    title: str
    scheduled_date: str
    owner: str
    status: str = "PLANNED_AWAITING_APPROVAL"
    approval_gate: str = "EXECUTION_GATE"
    external_publishing_enabled: bool = False
    dependencies: List[str] = Field(default_factory=list)
    created_by: str
    created_at: str = Field(default_factory=utc_now_iso)


# =============================================================================
# D. Internal Task Creation & Tracking
# =============================================================================

class TaskPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class InternalTaskStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"


class InternalTaskRequest(BaseModel):
    """Create a traceable internal marketing/GTM execution task with named owner and dependencies."""

    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=5)
    owner: str = Field(..., min_length=2)
    department: str = Field(default="Marketing", min_length=2)
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    dependencies: List[str] = Field(default_factory=list)
    related_plan_id: Optional[str] = None


class InternalTaskStatusUpdateRequest(BaseModel):
    """Update status of an existing internal task with audit note."""

    status: InternalTaskStatus
    notes: str = Field(..., min_length=3)


class InternalTaskRecord(BaseModel):
    """Persisted internal workflow task."""

    task_id: str
    trace_id: str
    title: str
    description: str
    owner: str
    department: str
    priority: TaskPriority
    due_date: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)
    related_plan_id: Optional[str] = None
    status: InternalTaskStatus = InternalTaskStatus.OPEN
    source: str = "CMO_INTERNAL_TASK"
    created_by: str
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)
    history: List[Dict[str, Any]] = Field(default_factory=list)


# =============================================================================
# E. Cross-CXO Request / Response Envelope (CMO-PO-09 Section 1)
# =============================================================================

class CXOCounterpart(str, Enum):
    CEO = "CEO"
    CFO_ARTHA = "CFO_ARTHA"
    CTO = "CTO"
    COO = "COO"
    CHRO_SAMPADA = "CHRO_SAMPADA"
    CISO_VAJRA = "CISO_VAJRA"
    CLO = "CLO"
    PMO_SETU = "PMO_SETU"


class CXOExchangeRequest(BaseModel):
    """Structured cross-CXO coordination request."""

    destination: CXOCounterpart
    subject: str = Field(..., min_length=3)
    purpose: str = Field(..., min_length=3)
    payload: Dict[str, Any] = Field(default_factory=dict)
    evidence_refs: List[str] = Field(default_factory=list)
    correlation_id: Optional[str] = None
    idempotency_key: Optional[str] = None


class CXOExchangeRecord(BaseModel):
    """Auditable CXO request/response record adhering to Convergence Section 4 contract."""

    request_id: str
    trace_id: str
    correlation_id: str
    idempotency_key: Optional[str] = None
    source: str = "CMO_AGENT"
    destination: CXOCounterpart
    caller_actor: str
    permission_context: Dict[str, Any] = Field(default_factory=dict)
    contract_version: str = "cmo.cxo_exchange.v1"
    request_timestamp: str
    response_timestamp: str
    status: str
    evidence_refs: List[str] = Field(default_factory=list)
    request_payload: Dict[str, Any] = Field(default_factory=dict)
    response_payload: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None
    audit_record: Dict[str, Any] = Field(default_factory=dict)
