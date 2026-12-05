"""Cryptographic JWT verification and TANTRA/MASTERDB identity resolution.

Aligned with BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service auth/service.py:
- Verifies RS256 JWTs against AUTH_JWT_PUBLIC_KEY / AUTH_JWT_PUBLIC_KEY_PATH (>=2048-bit RSA).
- Validates exp, nbf, iat future skew (<=300s), sub, iss, aud, and roles claims.
- Rejects placeholder/mock tokens and HS256 symmetric tokens in AUTH_STRICT_RS256=true mode.
- Preserves non-strict dev bearer token compatibility only when AUTH_STRICT_RS256=false.
"""
from datetime import datetime, timezone
from pathlib import Path
import time
from typing import List, Optional, Set
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import load_pem_public_key
import jwt
from pydantic import BaseModel, Field

from evidence_rag.api.config import api_settings

MOCK_PLACEHOLDER_TOKENS = frozenset({"mock-rs256-test-token", "test-token", "cmo-session-dev-token"})


class JWTAuthError(ValueError):
    """Raised when JWT validation or claim verification fails."""


class TantraIdentity(BaseModel):
    """Verified actor identity extracted from a Bearer token."""

    actor: str
    roles: List[str] = Field(default_factory=list)
    auth_method: str
    issuer: Optional[str] = None
    is_tantra_verified: bool = False
    raw_token: str = Field(default="", exclude=True)


def load_rsa_public_key_pem(
    public_key_pem: Optional[str] = None,
    public_key_path: Optional[str] = None,
) -> Optional[str]:
    """Load PEM string directly or from configured file path."""
    raw = (public_key_pem or "").replace("\\n", "\n").strip()
    if raw:
        return raw
    path_str = (public_key_path or "").strip()
    if path_str:
        path = Path(path_str)
        if path.exists():
            return path.read_text(encoding="utf-8").strip()
    return None


def validate_rsa_public_key(pem_str: str) -> rsa.RSAPublicKey:
    """Ensure RSA public key is syntactically valid and >= 2048 bits."""
    if not pem_str or not pem_str.strip():
        raise JWTAuthError("Authoritative RS256 public key is missing.")
    try:
        key = load_pem_public_key(pem_str.encode("utf-8"))
    except Exception as exc:
        raise JWTAuthError(f"Authoritative RS256 public key is malformed: {exc}") from exc
    if not isinstance(key, rsa.RSAPublicKey):
        raise JWTAuthError("Authoritative RS256 key must be an RSA public key.")
    if key.key_size < 2048:
        raise JWTAuthError("Authoritative RS256 public key must be at least 2048 bits.")
    return key


def _parse_csv_set(raw: Optional[str], fallback: Set[str]) -> Set[str]:
    items = {part.strip() for part in (raw or "").split(",") if part.strip()}
    return items or set(fallback)


def _decode_verified_jwt(
    token: str,
    *,
    strict_rs256: bool,
    public_key_pem: Optional[str],
    hs256_secret: Optional[str],
    allowed_issuers: Set[str],
    allowed_audiences: Set[str],
) -> TantraIdentity:
    """Decode and validate an RS256 (or dev HS256) JWT matching MASTERDB auth semantics."""
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")
    except Exception as exc:
        raise JWTAuthError("Bearer token is malformed or has an unreadable JWT header.") from exc

    if alg == "RS256":
        if not public_key_pem:
            raise JWTAuthError("RS256 token supplied but AUTH_JWT_PUBLIC_KEY is not configured.")
        rsa_key = validate_rsa_public_key(public_key_pem)
        try:
            payload = jwt.decode(
                token,
                rsa_key,
                algorithms=["RS256"],
                options={"verify_aud": False, "verify_nbf": True, "verify_exp": True},
            )
        except jwt.ExpiredSignatureError as exc:
            raise JWTAuthError("JWT token has expired.") from exc
        except jwt.ImmatureSignatureError as exc:
            raise JWTAuthError(f"JWT token is not yet valid: {exc}") from exc
        except jwt.InvalidTokenError as exc:
            raise JWTAuthError(f"JWT RS256 signature or claims invalid: {exc}") from exc

        iat = payload.get("iat")
        if iat is not None:
            iat_ts = iat.timestamp() if isinstance(iat, datetime) else float(iat)
            if iat_ts > time.time() + 300:
                raise JWTAuthError("JWT iat timestamp is too far in the future.")

        sub = payload.get("sub")
        if not sub or not isinstance(sub, str) or not sub.strip():
            raise JWTAuthError("JWT token is missing required 'sub' (actor) claim.")

        iss = payload.get("iss")
        if not isinstance(iss, str) or not iss.strip():
            raise JWTAuthError("JWT token is missing required 'iss' claim.")
        if strict_rs256 and iss == "masterdb-test-fixture":
            raise JWTAuthError("Test issuer 'masterdb-test-fixture' is prohibited under strict RS256 mode.")
        if iss not in allowed_issuers:
            raise JWTAuthError(f"Untrusted JWT issuer '{iss}'.")

        aud = payload.get("aud")
        if not aud:
            raise JWTAuthError("JWT token is missing required 'aud' claim.")
        aud_list = [aud] if isinstance(aud, str) else list(aud) if isinstance(aud, list) else []
        if not aud_list or not any(a in allowed_audiences for a in aud_list):
            raise JWTAuthError(f"Untrusted JWT audience claim '{aud}'.")

        roles = payload.get("roles")
        if not isinstance(roles, list):
            raise JWTAuthError("JWT token is missing required 'roles' list claim.")
        valid_roles = [r.strip() for r in roles if isinstance(r, str) and r.strip()]
        if not valid_roles:
            raise JWTAuthError("JWT token contains no valid roles.")

        is_tantra = iss in ("tantra-sarathi", "masterdb", "masterdb-production", "masterdb-test-fixture")
        return TantraIdentity(
            actor=sub.strip(),
            roles=valid_roles,
            auth_method="RS256",
            issuer=iss,
            is_tantra_verified=is_tantra,
            raw_token=token,
        )

    if alg == "HS256":
        if strict_rs256:
            raise JWTAuthError("HS256 symmetric tokens are rejected under strict RS256 production governance.")
        if not hs256_secret:
            raise JWTAuthError("HS256 JWT supplied but AUTH_JWT_SECRET is not configured.")
        try:
            payload = jwt.decode(
                token,
                hs256_secret,
                algorithms=["HS256"],
                options={"verify_aud": False, "verify_exp": True},
            )
        except jwt.ExpiredSignatureError as exc:
            raise JWTAuthError("JWT token has expired.") from exc
        except jwt.InvalidTokenError as exc:
            raise JWTAuthError(f"JWT HS256 signature invalid: {exc}") from exc

        sub = payload.get("sub")
        if not sub or not isinstance(sub, str) or not sub.strip():
            raise JWTAuthError("JWT token is missing required 'sub' (actor) claim.")
        roles = [r.strip() for r in payload.get("roles", []) if isinstance(r, str) and r.strip()]
        return TantraIdentity(
            actor=sub.strip(),
            roles=roles or ["viewer"],
            auth_method="HS256",
            issuer=payload.get("iss", "masterdb-local"),
            is_tantra_verified=False,
            raw_token=token,
        )

    raise JWTAuthError(f"Unsupported JWT signing algorithm '{alg}'.")


def verify_bearer_token(
    token: str,
    *,
    strict_rs256: Optional[bool] = None,
    public_key_pem: Optional[str] = None,
    public_key_path: Optional[str] = None,
    hs256_secret: Optional[str] = None,
) -> TantraIdentity:
    """Verify Bearer token and resolve a TantraIdentity.

    - In strict RS256 mode: rejects mock placeholder strings and requires a cryptographically
      verified RS256 JWT with valid sub, iss, aud, roles, nbf, and exp claims.
    - In non-strict development/test mode: validates any supplied 3-segment JWT cleanly,
      or allows non-JWT development bearer tokens while marking is_tantra_verified=False.
    """
    clean_token = (token or "").strip()
    if not clean_token:
        raise JWTAuthError("Bearer token cannot be empty.")

    strict = api_settings.auth_strict_rs256 if strict_rs256 is None else strict_rs256
    resolved_pem = load_rsa_public_key_pem(
        public_key_pem if public_key_pem is not None else api_settings.auth_jwt_public_key,
        public_key_path if public_key_path is not None else api_settings.auth_jwt_public_key_path,
    )
    resolved_secret = hs256_secret if hs256_secret is not None else api_settings.auth_jwt_secret
    allowed_issuers = _parse_csv_set(
        api_settings.auth_jwt_issuers,
        {"tantra-sarathi", "masterdb", "masterdb-production", "masterdb-local"},
    )
    if not strict:
        allowed_issuers.add("masterdb-test-fixture")
    allowed_audiences = _parse_csv_set(
        api_settings.auth_jwt_audiences,
        {"masterdb", "tantra-bridge", "masterdb-production", "cmo-agent"},
    )

    if strict:
        if clean_token in MOCK_PLACEHOLDER_TOKENS:
            raise JWTAuthError("Mock tokens are rejected under strict RS256 production governance.")
        return _decode_verified_jwt(
            clean_token,
            strict_rs256=True,
            public_key_pem=resolved_pem,
            hs256_secret=resolved_secret,
            allowed_issuers=allowed_issuers,
            allowed_audiences=allowed_audiences,
        )

    # Non-strict mode: if caller passed a structured JWT (3 dot-separated parts), verify it cleanly.
    if clean_token.count(".") == 2:
        try:
            header = jwt.get_unverified_header(clean_token)
            alg = header.get("alg")
        except Exception as exc:
            raise JWTAuthError("Bearer JWT token is malformed.") from exc
        if not alg or str(alg).lower() == "none":
            raise JWTAuthError("Unsecured JWT algorithm 'none' is rejected.")
        if alg == "RS256" and resolved_pem:
            return _decode_verified_jwt(
                clean_token,
                strict_rs256=False,
                public_key_pem=resolved_pem,
                hs256_secret=resolved_secret,
                allowed_issuers=allowed_issuers,
                allowed_audiences=allowed_audiences,
            )
        if alg == "HS256" and resolved_secret:
            return _decode_verified_jwt(
                clean_token,
                strict_rs256=False,
                public_key_pem=resolved_pem,
                hs256_secret=resolved_secret,
                allowed_issuers=allowed_issuers,
                allowed_audiences=allowed_audiences,
            )

    return TantraIdentity(
        actor="cmo-dev-caller",
        roles=["operator", "viewer"],
        auth_method="DEV_BEARER",
        issuer="local-dev",
        is_tantra_verified=False,
        raw_token=clean_token,
    )
