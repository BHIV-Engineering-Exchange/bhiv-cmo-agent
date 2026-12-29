"""FastAPI dependencies for authentication, workflow singleton, and persistence."""
from typing import Optional
from fastapi import Header, HTTPException, status

from evidence_rag.workflow import DecisionWorkflow
from evidence_rag.api.artha_client import ArthaClient
from evidence_rag.api.cmo_ops_store import CMOOpsStore
from evidence_rag.api.ecosystem_clients import (
    BucketClient,
    CXOReceiverClient,
    InsightFlowClient,
    NiyantranClient,
    VajraClient,
)
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter
from evidence_rag.api.prana_client import PranaClient
from evidence_rag.api.config import api_settings
from evidence_rag.api.security import JWTAuthError, TantraIdentity, verify_bearer_token
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.dependencies")

_workflow_instance: Optional[DecisionWorkflow] = None
_persistence_adapter: Optional[MasterDBPersistenceAdapter] = None
_artha_client: Optional[ArthaClient] = None
_prana_client: Optional[PranaClient] = None
_ops_store: Optional[CMOOpsStore] = None
_bucket_client: Optional[BucketClient] = None
_insightflow_client: Optional[InsightFlowClient] = None
_vajra_client: Optional[VajraClient] = None
_niyantran_client: Optional[NiyantranClient] = None
_cxo_client: Optional[CXOReceiverClient] = None


def get_persistence_adapter() -> MasterDBPersistenceAdapter:
    """Return singleton MasterDBPersistenceAdapter."""
    global _persistence_adapter
    if _persistence_adapter is None:
        _persistence_adapter = MasterDBPersistenceAdapter()
    return _persistence_adapter


def get_artha_client() -> ArthaClient:
    """Return singleton read-only-by-default ArthaClient."""
    global _artha_client
    if _artha_client is None:
        _artha_client = ArthaClient()
    return _artha_client


def get_prana_client() -> PranaClient:
    """Return singleton PRANA state-transition telemetry client."""
    global _prana_client
    if _prana_client is None:
        _prana_client = PranaClient()
    return _prana_client


def get_ops_store() -> CMOOpsStore:
    """Return singleton CMOOpsStore for planning, briefs, calendar, tasks, and CXO logs."""
    global _ops_store
    if _ops_store is None:
        _ops_store = CMOOpsStore()
    return _ops_store


def get_bucket_client() -> BucketClient:
    """Return singleton BucketClient."""
    global _bucket_client
    if _bucket_client is None:
        _bucket_client = BucketClient()
    return _bucket_client


def get_insightflow_client() -> InsightFlowClient:
    """Return singleton InsightFlowClient."""
    global _insightflow_client
    if _insightflow_client is None:
        _insightflow_client = InsightFlowClient()
    return _insightflow_client


def get_vajra_client() -> VajraClient:
    """Return singleton VajraClient."""
    global _vajra_client
    if _vajra_client is None:
        _vajra_client = VajraClient()
    return _vajra_client


def get_niyantran_client() -> NiyantranClient:
    """Return singleton NiyantranClient (Workflow Executor)."""
    global _niyantran_client
    if _niyantran_client is None:
        _niyantran_client = NiyantranClient()
    return _niyantran_client


def get_cxo_client() -> CXOReceiverClient:
    """Return singleton CXOReceiverClient for configured cross-CXO endpoints."""
    global _cxo_client
    if _cxo_client is None:
        _cxo_client = CXOReceiverClient()
    return _cxo_client


def get_workflow() -> DecisionWorkflow:
    """Return initialized singleton DecisionWorkflow with local persistence adapter."""
    global _workflow_instance
    if _workflow_instance is None:
        adapter = get_persistence_adapter()
        _workflow_instance = DecisionWorkflow(
            record_store=adapter
        )
        _workflow_instance.ensure_index()
    return _workflow_instance


def _resolve_identity_with_policy(
    authorization: Optional[str],
    *,
    required_policy: Optional[str] = None,
    required_permission: Optional[str] = None,
    allow_unscoped: bool = False,
) -> TantraIdentity:
    """Resolve and cryptographically validate a TANTRA/MASTERDB Bearer identity, enforcing policy/permission."""
    if not api_settings.auth_enabled:
        return TantraIdentity(
            actor="auth-disabled",
            roles=["viewer"],
            auth_method="AUTH_DISABLED",
            issuer=None,
            is_tantra_verified=False,
            raw_token="AUTH_DISABLED",
        )

    if not allow_unscoped and (not required_policy or not required_policy.strip()):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Route lacks explicit authorization policy (default-deny).",
        )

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

    token = parts[1].strip()
    try:
        identity = verify_bearer_token(token, required_policy=required_policy)
    except JWTAuthError as exc:
        msg = str(exc)
        is_policy_forbidden = (
            "not entitled to policy_reference" in msg
            or "Route requires policy_reference" in msg
            or "not in CMO's entitled caller table" in msg
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN if is_policy_forbidden else status.HTTP_401_UNAUTHORIZED,
            detail=msg,
            headers=None if is_policy_forbidden else {"WWW-Authenticate": "Bearer"},
        ) from exc

    if (
        required_permission
        and identity.auth_method != "DEV_BEARER"
        and required_permission not in identity.permissions
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Caller lacks required permission '{required_permission}'.",
        )
    return identity


def resolve_tantra_identity(authorization: Optional[str] = Header(None)) -> TantraIdentity:
    """Resolve and cryptographically validate a TANTRA/MASTERDB Bearer identity (read-only unscoped routes only)."""
    return _resolve_identity_with_policy(authorization, required_policy=None, allow_unscoped=True)


def require_tantra_identity(
    required_policy: Optional[str] = None,
    required_permission: Optional[str] = None,
):
    """Dependency factory enforcing Sarathi route-level policy_reference and role permission."""
    def _dep(authorization: Optional[str] = Header(None)) -> TantraIdentity:
        return _resolve_identity_with_policy(
            authorization,
            required_policy=required_policy,
            required_permission=required_permission,
        )
    return _dep


def require_tantra_token(
    required_policy: Optional[str] = None,
    required_permission: Optional[str] = None,
):
    """Dependency factory enforcing Sarathi route-level policy_reference and role permission, returning raw token."""
    def _dep(authorization: Optional[str] = Header(None)) -> str:
        return _resolve_identity_with_policy(
            authorization,
            required_policy=required_policy,
            required_permission=required_permission,
        ).raw_token
    return _dep


def verify_tantra_token(authorization: Optional[str] = Header(None)) -> str:
    """Enforce TANTRA Bearer token authentication on protected endpoints and return raw token."""
    return resolve_tantra_identity(authorization=authorization).raw_token


def resolve_identity_from_raw_token(token: Optional[str]) -> TantraIdentity:
    """Resolve TantraIdentity from a raw Bearer token already accepted by verify_tantra_token."""
    if not api_settings.auth_enabled or token == "AUTH_DISABLED":
        return TantraIdentity(
            actor="auth-disabled",
            roles=["viewer"],
            auth_method="AUTH_DISABLED",
            issuer=None,
            is_tantra_verified=False,
            raw_token=token or "AUTH_DISABLED",
        )
    return verify_bearer_token(token or "")
