"""Configuration settings for CMO Agent Path B API Service."""
import os
from pathlib import Path
from pydantic import BaseModel, Field

from evidence_rag.config import REPO_ROOT


def _resolve_prana_ingest_url() -> str:
    """Resolve PRANA ingest endpoint from PRANA_INGEST_URL or PRANA_BASE_URL."""
    explicit = os.getenv("PRANA_INGEST_URL", "").strip()
    if explicit:
        return explicit.rstrip("/")
    base = os.getenv("PRANA_BASE_URL", "").strip().rstrip("/")
    if base:
        return base if base.endswith("/prana/ingest") else f"{base}/prana/ingest"
    return "http://163.128.209.18:8103/prana/ingest"


class APISettings(BaseModel):
    """Runtime settings for Path B microservice."""
    api_title: str = "CMO Agent - Evidence Grounded Decision Intelligence (Path B)"
    api_version: str = "2.0.0"
    api_host: str = Field(default_factory=lambda: os.getenv("API_HOST", "0.0.0.0"))
    api_port: int = Field(default_factory=lambda: int(os.getenv("API_PORT", "8001")))
    masterdb_url: str = Field(default_factory=lambda: os.getenv("MASTERDB_URL", "http://127.0.0.1:8000"))
    masterdb_app_id: str = Field(default_factory=lambda: os.getenv("MASTERDB_APP_ID", "CMO_AGENT"))
    masterdb_capability_id: str = Field(
        default_factory=lambda: os.getenv("MASTERDB_CAPABILITY_ID", "cap-cmo-marketing-intelligence")
    )
    masterdb_actor: str = Field(default_factory=lambda: os.getenv("MASTERDB_ACTOR", "CMO_AGENT").strip())
    masterdb_password: str = Field(default_factory=lambda: os.getenv("MASTERDB_PASSWORD", "").strip())
    masterdb_bearer_token: str = Field(default_factory=lambda: os.getenv("MASTERDB_BEARER_TOKEN", "").strip())
    masterdb_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("MASTERDB_TIMEOUT_SECONDS", "3.0"))
    )
    auth_enabled: bool = Field(
        default_factory=lambda: os.getenv("API_AUTH_ENABLED", "true").lower() in ("true", "1", "yes")
    )
    auth_strict_rs256: bool = Field(
        default_factory=lambda: os.getenv("AUTH_STRICT_RS256", "false").lower() in ("true", "1", "yes")
    )
    auth_jwt_public_key: str = Field(
        default_factory=lambda: os.getenv("AUTH_JWT_PUBLIC_KEY", "").replace("\\n", "\n").strip()
    )
    auth_jwt_public_key_path: str = Field(
        default_factory=lambda: os.getenv("AUTH_JWT_PUBLIC_KEY_PATH", "").strip()
    )
    auth_jwks_url: str = Field(default_factory=lambda: os.getenv("AUTH_JWKS_URL", "").strip())
    auth_jwks_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("AUTH_JWKS_TIMEOUT_SECONDS", "3.0"))
    )
    auth_jwt_secret: str = Field(
        default_factory=lambda: (os.getenv("AUTH_JWT_SECRET") or os.getenv("JWT_SECRET") or "").strip()
    )
    auth_jwt_issuers: str = Field(
        default_factory=lambda: os.getenv(
            "AUTH_ISSUER",
            "tantra-sarathi,masterdb,masterdb-production,masterdb-local",
        ).strip()
    )
    auth_jwt_audiences: str = Field(
        default_factory=lambda: os.getenv(
            "AUTH_JWT_AUDIENCE",
            "masterdb,tantra-bridge,masterdb-production,cmo-agent",
        ).strip()
    )
    cmo_execution_enabled: bool = Field(
        default_factory=lambda: os.getenv("CMO_EXECUTION_ENABLED", "false").lower() in ("true", "1", "yes")
    )
    cmo_execution_approved_contract_id: str = Field(
        default_factory=lambda: os.getenv("CMO_EXECUTION_APPROVED_CONTRACT_ID", "").strip()
    )
    artha_url: str = Field(default_factory=lambda: os.getenv("ARTHA_URL", "").strip().rstrip("/"))
    artha_api_token: str = Field(default_factory=lambda: os.getenv("ARTHA_API_TOKEN", "").strip())
    artha_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("ARTHA_TIMEOUT_SECONDS", "3.0"))
    )
    artha_read_only: bool = Field(
        default_factory=lambda: os.getenv("ARTHA_READ_ONLY", "true").lower() in ("true", "1", "yes")
    )
    artha_write_contract_approved: bool = Field(
        default_factory=lambda: os.getenv("ARTHA_WRITE_CONTRACT_APPROVED", "false").lower() in ("true", "1", "yes")
    )
    artha_approved_write_contracts: str = Field(
        default_factory=lambda: os.getenv("ARTHA_APPROVED_WRITE_CONTRACTS", "").strip()
    )
    prana_base_url: str = Field(
        default_factory=lambda: os.getenv("PRANA_BASE_URL", "http://163.128.209.18:8103").strip().rstrip("/")
    )
    prana_ingest_url: str = Field(default_factory=_resolve_prana_ingest_url)
    prana_api_key: str = Field(default_factory=lambda: os.getenv("PRANA_API_KEY", "").strip())
    prana_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("PRANA_TIMEOUT_SECONDS", "2.0"))
    )
    bucket_url: str = Field(
        default_factory=lambda: os.getenv("BUCKET_URL", "http://163.128.209.18:8012").strip().rstrip("/")
    )
    bucket_api_key: str = Field(
        default_factory=lambda: (os.getenv("BUCKET_API_KEY") or os.getenv("BUCKET_AUTH_TOKEN") or "").strip()
    )
    bucket_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("BUCKET_TIMEOUT_SECONDS", "30.0"))
    )
    insightflow_url: str = Field(default_factory=lambda: os.getenv("INSIGHTFLOW_URL", "").strip().rstrip("/"))
    insightflow_token: str = Field(default_factory=lambda: os.getenv("INSIGHTFLOW_TOKEN", "").strip())
    insightflow_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("INSIGHTFLOW_TIMEOUT_SECONDS", "2.0"))
    )
    vajra_url: str = Field(
        default_factory=lambda: os.getenv("VAJRA_URL", "https://vajra.blackholeinfiverse.com").strip().rstrip("/")
    )
    vajra_secret: str = Field(
        default_factory=lambda: (os.getenv("VAJRA_TANTRA_SECRET") or os.getenv("VAJRA_CYBER_SECRET") or "").strip()
    )
    vajra_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("VAJRA_TIMEOUT_SECONDS", "3.0"))
    )
    niyantran_url: str = Field(
        default_factory=lambda: os.getenv("NIYANTRAN_URL", "https://niyantran.blackholeinfiverse.com").strip().rstrip("/")
    )
    tantra_execution_key: str = Field(default_factory=lambda: os.getenv("TANTRA_EXECUTION_KEY", "").strip())
    niyantran_tenant_id: str = Field(default_factory=lambda: os.getenv("NIYANTRAN_TENANT_ID", "ten-bhiv-core").strip())
    niyantran_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("NIYANTRAN_TIMEOUT_SECONDS", "5.0"))
    )
    cxo_endpoints_json: str = Field(default_factory=lambda: os.getenv("CXO_ENDPOINTS_JSON", "").strip())
    cxo_api_key: str = Field(default_factory=lambda: os.getenv("CXO_API_KEY", "").strip())
    cxo_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("CXO_TIMEOUT_SECONDS", "3.0"))
    )
    base_dir: Path = REPO_ROOT


api_settings = APISettings()
