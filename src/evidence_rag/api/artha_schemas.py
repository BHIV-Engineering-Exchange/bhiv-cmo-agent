"""Pydantic schemas for ARTHA Financial System integration (AGT-PI-04 / cmo.artha_economics.v2)."""
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ArthaMode(str, Enum):
    """Operational write-governance mode for ARTHA client."""

    READ_ONLY = "READ_ONLY"
    APPROVED_WRITE_ENABLED = "APPROVED_WRITE_ENABLED"


class ArthaConnectionStatus(str, Enum):
    """Explicit connection posture for ARTHA upstream availability."""

    CONNECTED = "ARTHA_CONNECTED"
    UNCONNECTED = "ARTHA_UNCONNECTED"


class ArthaContractSpec(BaseModel):
    """Contract descriptor authorizing specific ARTHA operations."""

    contract_id: str = Field(..., description="Unique approved contract identifier.")
    version: str = Field(default="1.0.0", description="Contract schema/approval version.")
    approved: bool = Field(default=False, description="Whether governance sign-off has approved this contract.")
    allows_write: bool = Field(default=False, description="Whether write/mutating HTTP methods are explicitly permitted.")
    allowed_methods: List[str] = Field(
        default_factory=lambda: ["GET"],
        description="Permitted HTTP methods under this contract.",
    )
    allowed_paths: List[str] = Field(
        default_factory=list,
        description="Exact ARTHA upstream paths permitted for writes under this contract.",
    )
    approved_by: Optional[str] = Field(default=None, description="Approving authority / PO / steward identifier.")
    notes: Optional[str] = Field(default=None, description="Governance notes or scope limits.")


class ArthaStatusResponse(BaseModel):
    """Status and governance posture of the CMO -> ARTHA connector."""

    contract_name: str = "cmo.artha_economics.v2"
    agent_id: str = "AGT-PI-04"
    artha_url: Optional[str] = None
    connection_status: ArthaConnectionStatus
    mode: ArthaMode
    read_only: bool = True
    write_contract_approved: bool = False
    approved_write_contracts: List[ArthaContractSpec] = Field(default_factory=list)
    upstream_health: Optional[Dict[str, Any]] = None
    fallback_reason: Optional[str] = None
    checked_at: str


class ArthaEconomicsResponse(BaseModel):
    """Aggregated read-only financial context from ARTHA (cmo.artha_economics.v2)."""

    contract_name: str = "cmo.artha_economics.v2"
    agent_id: str = "AGT-PI-04"
    connection_status: ArthaConnectionStatus
    read_only: bool = True
    live_balance_status: str = Field(
        default="UNKNOWN",
        description="LIVE when backed by reachable ARTHA ledger/reports; UNKNOWN on ARTHA_UNCONNECTED fallback.",
    )
    ledger_summary: Optional[Dict[str, Any]] = None
    dashboard_summary: Optional[Dict[str, Any]] = None
    marketing_expenses: List[Dict[str, Any]] = Field(default_factory=list)
    chain_integrity: Optional[Dict[str, Any]] = None
    policy_cap_reference: str = Field(
        default="Refer to grounded policy corpus for pre-approved budget caps when ARTHA live balance is UNKNOWN."
    )
    warnings: List[str] = Field(default_factory=list)
    fetched_at: str


class ArthaReadResponse(BaseModel):
    """Structured response for named read-only ARTHA resource lookups."""

    contract_name: str = "cmo.artha_economics.v2"
    connection_status: ArthaConnectionStatus
    read_only: bool = True
    resource: str
    upstream_path: str
    data: Optional[Any] = None
    fallback_reason: Optional[str] = None
    fetched_at: str


class ArthaWriteRequest(BaseModel):
    """Request payload for contract-gated ARTHA write attempts."""

    contract_id: str = Field(..., description="Approved write contract ID authorizing this mutation.")
    method: str = Field(default="POST", description="Mutating HTTP method (POST, PUT, PATCH, DELETE).")
    upstream_path: str = Field(..., description="Target ARTHA API path (e.g. /api/v1/expenses).")
    payload: Dict[str, Any] = Field(default_factory=dict, description="JSON request body forwarded on approval.")


class ArthaWriteResponse(BaseModel):
    """Response for contract-gated ARTHA write execution."""

    contract_id: str
    allowed: bool
    executed: bool
    method: str
    upstream_path: str
    connection_status: ArthaConnectionStatus
    result: Optional[Any] = None
    detail: str
    timestamp: str
