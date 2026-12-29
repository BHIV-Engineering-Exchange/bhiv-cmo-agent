"""ARTHA Financial System integration routes (AGT-PI-04 / cmo.artha_economics.v2).

Read-only by default:
- GET /artha/status (and /api/v1/artha/status)
- GET /artha/economics (and /api/v1/artha/economics)
- GET /artha/resources/{resource} (and /api/v1/artha/resources/{resource})
- POST /artha/write (and /api/v1/artha/write) — fail-closed 403 unless an approved
  contract explicitly permits the target method and path.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from evidence_rag.api.artha_client import ArthaClient, ArthaContractViolationError
from evidence_rag.api.artha_schemas import (
    ArthaEconomicsResponse,
    ArthaReadResponse,
    ArthaStatusResponse,
    ArthaWriteRequest,
    ArthaWriteResponse,
)
from evidence_rag.api.dependencies import get_artha_client, require_tantra_token
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.routes.artha")

router = APIRouter(tags=["ARTHA Finance Integration"])


@router.get("/artha/status", response_model=ArthaStatusResponse)
def get_artha_status(
    response: Response,
    artha: ArthaClient = Depends(get_artha_client),
    token: str = Depends(require_tantra_token("cmo.artha.read@v1")),
) -> ArthaStatusResponse:
    """Return ARTHA upstream health and read-only governance posture."""
    status_payload = artha.get_status(bearer_token=token)
    response.headers["X-ARTHA-Connection-Status"] = status_payload.connection_status.value
    response.headers["X-ARTHA-Mode"] = status_payload.mode.value
    return status_payload


@router.get("/artha/economics", response_model=ArthaEconomicsResponse)
def get_artha_economics(
    response: Response,
    artha: ArthaClient = Depends(get_artha_client),
    token: str = Depends(require_tantra_token("cmo.artha.read@v1")),
) -> ArthaEconomicsResponse:
    """Fetch read-only financial context from ARTHA (cmo.artha_economics.v2)."""
    economics = artha.get_economics_summary(bearer_token=token)
    response.headers["X-ARTHA-Connection-Status"] = economics.connection_status.value
    response.headers["X-ARTHA-Mode"] = artha.mode.value
    return economics


@router.get("/artha/resources/{resource}", response_model=ArthaReadResponse)
def read_artha_resource(
    resource: str,
    response: Response,
    category: Optional[str] = Query(default=None, description="Optional ARTHA filter parameter (e.g. marketing)."),
    accountType: Optional[str] = Query(default=None, description="Optional ARTHA accountType filter."),
    startDate: Optional[str] = Query(default=None, description="Optional ISO start date filter (YYYY-MM-DD)."),
    endDate: Optional[str] = Query(default=None, description="Optional ISO end date filter (YYYY-MM-DD)."),
    artha: ArthaClient = Depends(get_artha_client),
    token: str = Depends(require_tantra_token("cmo.artha.read@v1")),
) -> ArthaReadResponse:
    """Read an allowlisted ARTHA GET endpoint by resource key."""
    params = {
        k: v
        for k, v in {
            "category": category,
            "accountType": accountType,
            "startDate": startDate,
            "endDate": endDate,
        }.items()
        if v is not None
    }
    try:
        result = artha.read_resource(resource, params=params or None, bearer_token=token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    response.headers["X-ARTHA-Connection-Status"] = result.connection_status.value
    response.headers["X-ARTHA-Mode"] = artha.mode.value
    return result


@router.post("/artha/write", response_model=ArthaWriteResponse)
def execute_artha_write(
    request: ArthaWriteRequest,
    response: Response,
    artha: ArthaClient = Depends(get_artha_client),
    token: str = Depends(require_tantra_token("cmo.artha.write@v1", "cmo:approve")),
) -> ArthaWriteResponse:
    """Attempt a contract-gated write to ARTHA.

    Blocked with HTTP 403 by default unless an approved contract explicitly
    permits both the target HTTP method and upstream path.
    """
    try:
        write_result = artha.execute_contract_write(
            contract_id=request.contract_id,
            method=request.method,
            upstream_path=request.upstream_path,
            payload=request.payload,
            bearer_token=token,
        )
    except ArthaContractViolationError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error_code": exc.error_code,
                "contract_id": exc.contract_id,
                "method": exc.method,
                "upstream_path": exc.upstream_path,
                "read_only": True,
                "message": str(exc),
            },
        ) from exc

    response.headers["X-ARTHA-Connection-Status"] = write_result.connection_status.value
    response.headers["X-ARTHA-Mode"] = artha.mode.value
    return write_result
