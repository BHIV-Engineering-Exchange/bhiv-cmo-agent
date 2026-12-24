"""Authentication and session negotiation routes for CMO Agent Path B."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from evidence_rag.api.config import api_settings
from evidence_rag.api.dependencies import get_persistence_adapter, resolve_tantra_identity
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter
from evidence_rag.api.security import TantraIdentity

router = APIRouter(tags=["Authentication & Session"])


class MasterDBTokenRequest(BaseModel):
    """Credential payload forwarded to MASTERDB POST /auth/token."""

    actor: str = Field(..., min_length=1)
    password: Optional[str] = None


@router.get("/auth/session")
def get_auth_session():
    """Return session authentication status and ephemeral development token when non-strict."""
    if not api_settings.auth_enabled:
        return {
            "auth_enabled": False,
            "token": None,
            "mode": "auth_disabled",
            "message": "Authentication is disabled in API settings.",
        }

    if api_settings.auth_strict_rs256:
        return {
            "auth_enabled": True,
            "token": None,
            "mode": "strict_rs256_required",
            "message": "Strict TANTRA RS256 token verification is active. Token must be supplied manually.",
        }

    return {
        "auth_enabled": True,
        "token": "cmo-session-dev-token",
        "mode": "development_session",
        "message": "Ephemeral local development token provisioned.",
    }


@router.get("/auth/whoami")
def get_verified_identity(identity: TantraIdentity = Depends(resolve_tantra_identity)):
    """Return verified actor claims extracted from the active Bearer token."""
    return identity.model_dump()


@router.post("/auth/token")
def negotiate_masterdb_token(
    req: MasterDBTokenRequest,
    adapter: MasterDBPersistenceAdapter = Depends(get_persistence_adapter),
    identity: TantraIdentity = Depends(resolve_tantra_identity),
):
    """Exchange caller-supplied credentials against MASTERDB POST /auth/token (authenticated callers only)."""
    if not req.password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit password is required; CMO service credentials are not issued to callers.",
        )
    result = adapter.request_service_token(actor=req.actor, password=req.password)
    status_code = result.get("status_code")
    if not result.get("ok"):
        if status_code in (401, 403):
            raise HTTPException(
                status_code=status_code,
                detail=result.get("detail", "MASTERDB rejected credentials."),
            )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.get("detail", "MASTERDB authentication service is unavailable."),
        )
    return result["token_response"]
