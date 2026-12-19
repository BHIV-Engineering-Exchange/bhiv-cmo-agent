"""Cryptographic JWT verification and TANTRA/MASTERDB identity resolution.

Aligned with BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service auth/service.py:
- Verifies EdDSA (Ed25519) and RS256 JWTs against AUTH_JWT_PUBLIC_KEY / AUTH_JWT_PUBLIC_KEY_PATH or JWKS.
- Validates exp, nbf, iat future skew (<=300s), sub, iss, aud, and roles claims.
- Rejects placeholder/mock tokens and HS256 symmetric tokens in AUTH_STRICT_RS256=true mode.
- Preserves non-strict dev bearer token compatibility only when AUTH_STRICT_RS256=false.
"""
from datetime import datetime, timezone
from pathlib import Path
import re
import time
from typing import Any, Dict, List, Optional, Set, Tuple, Union
import unicodedata
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa
from cryptography.hazmat.primitives.serialization import load_pem_public_key
import httpx
import jwt
from pydantic import BaseModel, Field

from evidence_rag.api.config import api_settings

MOCK_PLACEHOLDER_TOKENS = frozenset({"mock-rs256-test-token", "test-token", "cmo-session-dev-token"})
_JWKS_CACHE: Dict[str, Dict[str, Any]] = {}


class JWTAuthError(ValueError):
    """Raised when JWT validation or claim verification fails."""


class ReviewerIdentityMismatchError(PermissionError):
    """Raised when submitted reviewer/signer identity disagrees with verified JWT sub (CMO-P1-14)."""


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


def validate_ed25519_public_key(pem_str: str) -> ed25519.Ed25519PublicKey:
    """Ensure Ed25519 public key PEM is syntactically valid."""
    if not pem_str or not pem_str.strip():
        raise JWTAuthError("Authoritative EdDSA public key is missing.")
    try:
        key = load_pem_public_key(pem_str.encode("utf-8"))
    except Exception as exc:
        raise JWTAuthError(f"Authoritative EdDSA public key is malformed: {exc}") from exc
    if not isinstance(key, ed25519.Ed25519PublicKey):
        raise JWTAuthError("Authoritative EdDSA key must be an Ed25519 public key.")
    return key


def _parse_csv_set(raw: Optional[str], fallback: Set[str]) -> Set[str]:
    items = {part.strip() for part in (raw or "").split(",") if part.strip()}
    return items or set(fallback)


def resolve_key_from_jwks(
    jwks_url: str,
    *,
    alg: str = "RS256",
    kid: Optional[str] = None,
    jwks_payload: Optional[Dict[str, Any]] = None,
    timeout_seconds: Optional[float] = None,
) -> Union[rsa.RSAPublicKey, ed25519.Ed25519PublicKey]:
    """Resolve an EdDSA (OKP Ed25519) or RS256 (>=2048-bit RSA) key from /.well-known/jwks.json."""
    url = (jwks_url or "").strip()
    if not url and jwks_payload is None:
        raise JWTAuthError("Neither AUTH_JWT_PUBLIC_KEY nor AUTH_JWKS_URL is configured.")

    data = jwks_payload
    if data is None:
        cached = _JWKS_CACHE.get(url)
        if cached and (kid is None or any(k.get("kid") == kid for k in cached.get("keys", []))):
            data = cached
        else:
            timeout = api_settings.auth_jwks_timeout_seconds if timeout_seconds is None else timeout_seconds
            try:
                with httpx.Client(timeout=timeout) as client:
                    resp = client.get(url)
                if resp.status_code != 200:
                    raise JWTAuthError(f"JWKS endpoint returned HTTP {resp.status_code}.")
                data = resp.json()
                if isinstance(data, dict):
                    _JWKS_CACHE[url] = data
            except JWTAuthError:
                raise
            except Exception as exc:
                raise JWTAuthError(f"Failed to fetch JWKS from '{url}': {exc}") from exc

    keys = data.get("keys") if isinstance(data, dict) else None
    if not isinstance(keys, list) or not keys:
        raise JWTAuthError("JWKS response contains no valid keys.")

    expected_kty = "OKP" if alg == "EdDSA" else "RSA"
    selected = None
    if kid:
        selected = next((k for k in keys if isinstance(k, dict) and k.get("kid") == kid), None)
    elif len(keys) == 1 and isinstance(keys[0], dict):
        selected = keys[0]
    elif alg == "EdDSA":
        selected = next(
            (k for k in keys if isinstance(k, dict) and k.get("kty") == "OKP" and k.get("crv") == "Ed25519"),
            None,
        )
    else:
        selected = next((k for k in keys if isinstance(k, dict) and k.get("kty") == expected_kty), None)

    if not selected:
        raise JWTAuthError(f"No matching {expected_kty} signing key found in JWKS for kid='{kid}'.")

    try:
        jwk_obj = jwt.PyJWK.from_dict(selected)
        key = jwk_obj.key
    except Exception as exc:
        raise JWTAuthError(f"Failed to parse JWK key: {exc}") from exc

    if alg == "EdDSA":
        if not isinstance(key, ed25519.Ed25519PublicKey):
            raise JWTAuthError("JWKS signing key for EdDSA must be an OKP Ed25519 public key.")
        return key

    if not isinstance(key, rsa.RSAPublicKey) or key.key_size < 2048:
        raise JWTAuthError("JWKS signing key must be an RSA key of at least 2048 bits.")
    return key


def resolve_rsa_key_from_jwks(
    jwks_url: str,
    *,
    kid: Optional[str] = None,
    jwks_payload: Optional[Dict[str, Any]] = None,
    timeout_seconds: Optional[float] = None,
) -> rsa.RSAPublicKey:
    """Backward-compatible wrapper returning an RS256 public key from JWKS."""
    key = resolve_key_from_jwks(
        jwks_url,
        alg="RS256",
        kid=kid,
        jwks_payload=jwks_payload,
        timeout_seconds=timeout_seconds,
    )
    assert isinstance(key, rsa.RSAPublicKey)
    return key


def _decode_verified_jwt(
    token: str,
    *,
    strict_rs256: bool,
    public_key_pem: Optional[str],
    jwks_url: Optional[str],
    hs256_secret: Optional[str],
    allowed_issuers: Set[str],
    allowed_audiences: Set[str],
    jwks_payload: Optional[Dict[str, Any]] = None,
) -> TantraIdentity:
    """Decode and validate an RS256 (or dev HS256) JWT matching MASTERDB auth semantics."""
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")
        kid = header.get("kid")
    except Exception as exc:
        raise JWTAuthError("Bearer token is malformed or has an unreadable JWT header.") from exc

    if alg in ("RS256", "EdDSA"):
        asymmetric_key: Union[rsa.RSAPublicKey, ed25519.Ed25519PublicKey]
        if public_key_pem:
            asymmetric_key = (
                validate_ed25519_public_key(public_key_pem)
                if alg == "EdDSA"
                else validate_rsa_public_key(public_key_pem)
            )
        elif jwks_url or jwks_payload is not None:
            asymmetric_key = resolve_key_from_jwks(
                jwks_url or "",
                alg=alg,
                kid=kid,
                jwks_payload=jwks_payload,
            )
        else:
            raise JWTAuthError(
                f"{alg} token supplied but neither AUTH_JWT_PUBLIC_KEY nor AUTH_JWKS_URL is configured."
            )
        try:
            payload = jwt.decode(
                token,
                asymmetric_key,
                algorithms=[alg],
                options={"verify_aud": False, "verify_nbf": True, "verify_exp": True},
            )
        except jwt.ExpiredSignatureError as exc:
            raise JWTAuthError("JWT token has expired.") from exc
        except jwt.ImmatureSignatureError as exc:
            raise JWTAuthError(f"JWT token is not yet valid: {exc}") from exc
        except jwt.InvalidTokenError as exc:
            raise JWTAuthError(f"JWT {alg} signature or claims invalid: {exc}") from exc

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
            auth_method=alg,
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
    jwks_url: Optional[str] = None,
    jwks_payload: Optional[Dict[str, Any]] = None,
    hs256_secret: Optional[str] = None,
) -> TantraIdentity:
    """Verify Bearer token and resolve a TantraIdentity.

    - In strict RS256 mode: rejects mock placeholder strings and requires a cryptographically
      verified RS256 JWT with valid sub, iss, aud, roles, nbf, and exp claims (via PEM or JWKS).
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
    resolved_jwks_url = (api_settings.auth_jwks_url if jwks_url is None else jwks_url).strip()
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
            jwks_url=resolved_jwks_url,
            hs256_secret=resolved_secret,
            allowed_issuers=allowed_issuers,
            allowed_audiences=allowed_audiences,
            jwks_payload=jwks_payload,
        )

    # Non-strict mode: structured 3-segment JWTs must STILL pass cryptographic verification (IND-SEC-01),
    # and arbitrary unissued opaque strings are rejected cleanly with 401.
    if clean_token.count(".") == 2:
        try:
            header = jwt.get_unverified_header(clean_token)
            alg = header.get("alg")
        except Exception as exc:
            raise JWTAuthError("Bearer JWT token is malformed.") from exc
        if not alg or str(alg).lower() == "none":
            raise JWTAuthError("Unsecured JWT algorithm 'none' is rejected.")
        return _decode_verified_jwt(
            clean_token,
            strict_rs256=False,
            public_key_pem=resolved_pem,
            jwks_url=resolved_jwks_url,
            hs256_secret=resolved_secret,
            allowed_issuers=allowed_issuers,
            allowed_audiences=allowed_audiences,
            jwks_payload=jwks_payload,
        )

    if clean_token not in MOCK_PLACEHOLDER_TOKENS:
        raise JWTAuthError("Invalid or unissued development Bearer token.")

    return TantraIdentity(
        actor="cmo-dev-caller",
        roles=["operator", "viewer"],
        auth_method="DEV_BEARER",
        issuer="local-dev",
        is_tantra_verified=False,
        raw_token=clean_token,
    )


def _normalize_identity_text(value: str) -> str:
    norm = unicodedata.normalize("NFKC", value or "").casefold().strip()
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Cf").strip()


def bind_identity_to_reviewer(
    claimed_identity: str,
    identity: TantraIdentity,
    *,
    strict: Optional[bool] = None,
) -> Tuple[str, Dict[str, Any]]:
    """Enforce CMO-P1-14: bind approval/sign-off reviewer_identity to verified JWT subject.

    When strict RS256 mode is enabled or a real RS256/HS256 JWT was verified, the submitted
    reviewer/signer identity must match the verified JWT `sub` claim (either exact match
    or all subject identifier tokens present in the submitted display/title string).
    In non-strict DEV_BEARER/AUTH_DISABLED modes, existing reviewer strings are accepted
    while recording token provenance in binding metadata.
    """
    claimed_clean = (claimed_identity or "").strip()
    enforce = api_settings.auth_strict_rs256 if strict is None else strict
    requires_binding = enforce or identity.auth_method in ("RS256", "EdDSA", "HS256")

    if not requires_binding:
        return claimed_clean, {
            "identity_bound": False,
            "token_subject": identity.actor,
            "token_auth_method": identity.auth_method,
            "token_verified": identity.is_tantra_verified,
        }

    actor_norm = _normalize_identity_text(identity.actor)
    claimed_norm = _normalize_identity_text(claimed_clean)
    actor_tokens = [w for w in re.split(r"[\s_.\-@]+", actor_norm) if len(w) >= 2]
    claimed_tokens = set(re.split(r"[\s_.\-@,/]+", claimed_norm))

    matches = bool(actor_norm and claimed_norm) and (
        claimed_norm == actor_norm
        or claimed_norm.startswith(actor_norm + " ")
        or claimed_norm.startswith(actor_norm + "-")
        or (bool(actor_tokens) and all(tok in claimed_tokens for tok in actor_tokens))
    )

    if not matches:
        raise ReviewerIdentityMismatchError(
            f"Verified JWT subject '{identity.actor}' does not match submitted identity '{claimed_clean}' (CMO-P1-14)."
        )

    return claimed_clean, {
        "identity_bound": True,
        "token_subject": identity.actor,
        "token_auth_method": identity.auth_method,
        "token_verified": identity.is_tantra_verified,
        "token_issuer": identity.issuer,
    }
