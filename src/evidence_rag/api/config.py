"""Configuration settings for CMO Agent Path B API Service."""
import os
from pathlib import Path
from typing import Optional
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
    environment: str = Field(
        default_factory=lambda: (
            os.getenv("ENVIRONMENT") or os.getenv("APP_ENV") or "development"
        ).strip().lower()
    )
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
    masterdb_tenant_id: str = Field(default_factory=lambda: os.getenv("MASTERDB_TENANT_ID", "").strip())
    masterdb_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("MASTERDB_TIMEOUT_SECONDS", "3.0"))
    )
    masterdb_max_retries: int = Field(
        default_factory=lambda: int(os.getenv("MASTERDB_MAX_RETRIES", "2"))
    )
    masterdb_allow_local_fallback: bool = Field(
        default_factory=lambda: os.getenv(
            "MASTERDB_ALLOW_LOCAL_FALLBACK",
            "false" if (os.getenv("ENVIRONMENT") or "").strip().lower() in ("production", "prod") else "true",
        ).lower()
        in ("true", "1", "yes")
    )
    auth_enabled: bool = Field(
        default_factory=lambda: os.getenv("API_AUTH_ENABLED", "true").lower() in ("true", "1", "yes")
    )
    auth_strict_rs256: bool = Field(
        default_factory=lambda: os.getenv("AUTH_STRICT_RS256", "false").lower() in ("true", "1", "yes")
    )
    auth_tantra_eddsa_only: bool = Field(
        default_factory=lambda: os.getenv(
            "AUTH_TANTRA_EDDSA_ONLY",
            "true" if (os.getenv("ENVIRONMENT") or "").strip().lower() in ("production", "prod") else "false",
        ).lower()
        in ("true", "1", "yes")
    )
    auth_replay_protection_enabled: bool = Field(
        default_factory=lambda: os.getenv("AUTH_REPLAY_PROTECTION_ENABLED", "true").lower()
        in ("true", "1", "yes")
    )
    auth_replay_db_path: str = Field(
        default_factory=lambda: os.getenv(
            "AUTH_REPLAY_DB_PATH",
            str(REPO_ROOT / "data" / "security" / "jti_replay.db"),
        ).strip()
    )
    auth_max_token_lifetime_seconds: int = Field(
        default_factory=lambda: int(os.getenv("AUTH_MAX_TOKEN_LIFETIME_SECONDS", "3600"))
    )
    auth_clock_skew_seconds: int = Field(
        default_factory=lambda: int(os.getenv("AUTH_CLOCK_SKEW_SECONDS", "60"))
    )
    auth_machine_actors: str = Field(
        default_factory=lambda: os.getenv(
            "AUTH_MACHINE_ACTORS",
            "tantra-sarathi-reader,tantra-evaluator,cmo_agent,cmo-agent,tantra-bridge",
        ).strip()
    )
    auth_biqos_actors: str = Field(
        default_factory=lambda: os.getenv("AUTH_BIQOS_ACTORS", "biqos-service,biqos-reader").strip()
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
            "https://sarathi.bhiv.internal/authority,tantra-sarathi,masterdb,masterdb-production,masterdb-local",
        ).strip()
    )
    auth_jwt_audiences: str = Field(
        default_factory=lambda: os.getenv(
            "AUTH_JWT_AUDIENCE",
            "cmo,masterdb,tantra-bridge,masterdb-production,cmo-agent",
        ).strip()
    )
    sarathi_issuer: str = Field(
        default_factory=lambda: os.getenv(
            "SARATHI_ISSUER",
            "https://sarathi.bhiv.internal/authority",
        ).strip()
    )
    sarathi_url: str = Field(default_factory=lambda: os.getenv("SARATHI_URL", "").strip().rstrip("/"))
    sarathi_enforce_url: str = Field(default_factory=lambda: os.getenv("SARATHI_ENFORCE_URL", "").strip().rstrip("/"))
    sarathi_audience_masterdb: str = Field(
        default_factory=lambda: os.getenv("SARATHI_AUDIENCE_MASTERDB", "masterdb").strip()
    )
    sarathi_evaluator_id: str = Field(
        default_factory=lambda: os.getenv("SARATHI_EVALUATOR_ID", "bhiv.cmo.agent.prod.v1").strip()
    )
    sarathi_issuer_id: str = Field(
        default_factory=lambda: os.getenv("SARATHI_ISSUER_ID", "bhiv.cmo.agent.prod.v1").strip()
    )
    sarathi_decision_key_id: str = Field(
        default_factory=lambda: os.getenv("SARATHI_DECISION_KEY_ID", "").strip()
    )
    sarathi_decision_private_key: str = Field(
        default_factory=lambda: os.getenv("SARATHI_DECISION_PRIVATE_KEY", "").strip()
    )
    sarathi_decision_private_key_path: str = Field(
        default_factory=lambda: os.getenv("SARATHI_DECISION_PRIVATE_KEY_PATH", "").strip()
    )
    sarathi_api_key: str = Field(default_factory=lambda: os.getenv("SARATHI_API_KEY", "").strip())
    sarathi_api_key_path: str = Field(default_factory=lambda: os.getenv("SARATHI_API_KEY_PATH", "").strip())
    sarathi_signing_private_key: str = Field(
        default_factory=lambda: os.getenv("SARATHI_SIGNING_PRIVATE_KEY", "").strip()
    )
    sarathi_signing_private_key_path: str = Field(
        default_factory=lambda: os.getenv("SARATHI_SIGNING_PRIVATE_KEY_PATH", "").strip()
    )
    sarathi_pinned_keys_json: str = Field(
        default_factory=lambda: os.getenv(
            "SARATHI_PINNED_KEYS_JSON",
            '{"34c9360e7c217c451550d82a78a2321fbe219e4e8ca7abedbabd64428ec4b164": "-n20blueFa_FLURCtxozlATby0PqafpgQy7b4cR-V8I"}',
        ).strip()
    )
    sarathi_max_token_lifetime_seconds: int = Field(
        default_factory=lambda: int(os.getenv("SARATHI_MAX_TOKEN_LIFETIME_SECONDS", "60"))
    )
    sarathi_clock_skew_seconds: int = Field(
        default_factory=lambda: int(os.getenv("SARATHI_CLOCK_SKEW_SECONDS", "5"))
    )
    sarathi_caller_entitlements_json: str = Field(
        default_factory=lambda: os.getenv("SARATHI_CALLER_ENTITLEMENTS_JSON", "{}").strip()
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


def is_production_environment(settings: Optional["APISettings"] = None) -> bool:
    """Return True when runtime environment is explicitly production."""
    cfg = settings or api_settings
    return (cfg.environment or "").strip().lower() in ("production", "prod")


def validate_runtime_configuration(settings: Optional["APISettings"] = None) -> list[str]:
    """Return a list of configuration errors for unsafe/missing production settings."""
    from urllib.parse import urlparse

    cfg = settings or api_settings
    errors: list[str] = []
    if not is_production_environment(cfg):
        return errors

    if not cfg.auth_enabled:
        errors.append("API_AUTH_ENABLED must be true in production.")
    if not (cfg.auth_strict_rs256 or cfg.auth_tantra_eddsa_only):
        errors.append("AUTH_STRICT_RS256 or AUTH_TANTRA_EDDSA_ONLY must be true in production.")
    if not cfg.auth_replay_protection_enabled:
        errors.append("AUTH_REPLAY_PROTECTION_ENABLED must be true in production.")
    if not (cfg.auth_jwt_public_key or cfg.auth_jwt_public_key_path or cfg.auth_jwks_url or cfg.sarathi_pinned_keys_json):
        errors.append("One of AUTH_JWT_PUBLIC_KEY, AUTH_JWT_PUBLIC_KEY_PATH, AUTH_JWKS_URL, or SARATHI_PINNED_KEYS_JSON is required in production.")
    if cfg.auth_jwks_url and not cfg.auth_jwks_url.lower().startswith("https://"):
        errors.append("AUTH_JWKS_URL must use https:// in production.")
    sarathi_target = (cfg.sarathi_enforce_url or cfg.sarathi_url or "").strip()
    if sarathi_target:
        if not sarathi_target.lower().startswith("https://"):
            errors.append("SARATHI_ENFORCE_URL / SARATHI_URL must use https:// in production.")
        if not os.getenv("SARATHI_EVALUATOR_ID", "").strip() or not cfg.sarathi_evaluator_id:
            errors.append("SARATHI_EVALUATOR_ID must be explicitly configured in production.")
        if not os.getenv("SARATHI_ISSUER_ID", "").strip() or not cfg.sarathi_issuer_id:
            errors.append("SARATHI_ISSUER_ID must be explicitly configured in production.")
        if not cfg.sarathi_decision_key_id:
            errors.append("SARATHI_DECISION_KEY_ID must be explicitly configured in production.")

    mdb_url = (cfg.masterdb_url or "").strip()
    if not mdb_url:
        errors.append("MASTERDB_URL is required in production.")
    else:
        parsed = urlparse(mdb_url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme not in ("http", "https") or not host:
            errors.append("MASTERDB_URL must be a valid http(s) URL in production.")
        elif host in ("127.0.0.1", "localhost", "0.0.0.0", "::1"):
            errors.append("MASTERDB_URL cannot point to localhost/loopback in production (self-loop prohibited).")
    if cfg.masterdb_allow_local_fallback:
        errors.append("MASTERDB_ALLOW_LOCAL_FALLBACK must be false in production.")
    if cfg.masterdb_app_id != "CMO_AGENT":
        errors.append("MASTERDB_APP_ID must match registered CMO_AGENT.")
    if cfg.masterdb_capability_id != "cap-cmo-marketing-intelligence":
        errors.append("MASTERDB_CAPABILITY_ID must match registered cap-cmo-marketing-intelligence.")

    return errors


api_settings = APISettings()
