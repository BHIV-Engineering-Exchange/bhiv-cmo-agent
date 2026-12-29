"""Cryptographic JWT verification and TANTRA/MASTERDB identity resolution.

Aligned with BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service auth/service.py:
- Verifies EdDSA (Ed25519) and RS256 JWTs against AUTH_JWT_PUBLIC_KEY / AUTH_JWT_PUBLIC_KEY_PATH or JWKS.
- Validates exp, nbf, iat future skew (<=300s), sub, iss, aud, and roles claims.
- Rejects placeholder/mock tokens and HS256 symmetric tokens in AUTH_STRICT_RS256=true mode.
- Preserves non-strict dev bearer token compatibility only when AUTH_STRICT_RS256=false.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import threading
import time
from typing import Any, Dict, List, Optional, Set, Tuple, Union
import unicodedata
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa
from cryptography.hazmat.primitives.serialization import load_pem_public_key
import httpx
import jwt
from pydantic import BaseModel, Field

from evidence_rag.api.config import api_settings, is_production_environment
from evidence_rag.decision_replay import DecisionReplayError, DecisionReplayStore
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.security")

REVOKED_DEV_TOKENS = frozenset({"cmo-session-dev-token"})
MOCK_PLACEHOLDER_TOKENS = frozenset({"mock-rs256-test-token", "test-token"})
_JWKS_CACHE: Dict[str, Dict[str, Any]] = {}

TRUSTED_ROLE_PERMISSIONS: Dict[str, Tuple[str, ...]] = {
    "viewer": ("cmo:read",),
    "ecosystem-reader": ("cmo:read", "cmo:query", "cmo:masterdb:retrieve"),
    "operator": ("cmo:read", "cmo:query", "cmo:propose", "cmo:masterdb:retrieve"),
    "reviewer": ("cmo:read", "cmo:query", "cmo:approve"),
    "tantra-evaluator": ("cmo:read", "tantra:evaluate"),
    "biqos-reader": ("cmo:read", "biqos:read"),
    "admin": ("cmo:read", "cmo:query", "cmo:propose", "cmo:approve", "cmo:masterdb:retrieve", "cmo:masterdb:audit"),
    "bhiv-admin": ("cmo:read", "cmo:query", "cmo:propose", "cmo:approve", "cmo:masterdb:retrieve", "cmo:masterdb:audit"),
}

_ALLOWED_VERDICTS = frozenset({"ALLOW", "PASS", "CERTIFIED", "APPROVED"})
_DENIED_VERDICTS = frozenset({"DENY", "FAIL", "REJECT", "REJECTED", "BLOCK", "BLOCKED"})

SARATHI_POLICY_PERMISSIONS: Dict[str, Tuple[str, ...]] = {
    "cmo.intelligence.read@v1": ("cmo:read", "cmo:query", "cmo:masterdb:retrieve"),
    "cmo.artha.read@v1": ("cmo:read",),
    "cmo.artha.write@v1": ("cmo:read", "cmo:approve"),
    "cmo.ops.plan@v1": ("cmo:read", "cmo:propose"),
    "cmo.proposal.evaluate@v1": ("cmo:read", "cmo:propose"),
    "cmo.gate.approve@v1": ("cmo:read", "cmo:approve"),
    "cmo.execution.handoff@v1": ("cmo:read", "cmo:approve"),
    "cmo.auth.token@v1": ("cmo:read", "cmo:propose"),
}


class JWTAuthError(ValueError):
    """Raised when JWT validation or claim verification fails."""


class JWTReplayError(JWTAuthError):
    """Raised when a JWT jti has already been consumed (replay attempt)."""


class ReplayStoreUnavailableError(JWTAuthError):
    """Raised when the JTI replay store is unavailable (fail closed)."""


class ReviewerIdentityMismatchError(PermissionError):
    """Raised when submitted reviewer/signer identity disagrees with verified JWT sub or violates identity separation."""


class TantraIdentity(BaseModel):
    """Verified actor identity extracted from a Bearer token."""

    actor: str
    roles: List[str] = Field(default_factory=list)
    permissions: List[str] = Field(default_factory=list)
    auth_method: str
    issuer: Optional[str] = None
    actor_type: str = "human"
    jti: Optional[str] = None
    evaluator_id: Optional[str] = None
    policy_reference: Optional[str] = None
    verdict: Optional[str] = None
    trace_id: Optional[str] = None
    execution_id: Optional[str] = None
    is_tantra_verified: bool = False
    raw_token: str = Field(default="", exclude=True)


def _sanitize_sarathi_text(value: Any, max_len: int = 128) -> Optional[str]:
    """Bound and sanitize untrusted Sarathi header/claim text before logging."""
    if not isinstance(value, str):
        return None
    cleaned = re.sub(r"[^A-Za-z0-9._:/\-]", "_", value.strip())
    return cleaned[:max_len] if cleaned else None


def _load_sarathi_pinned_keys(
    override: Optional[Dict[str, str]] = None,
    *,
    raise_on_invalid: bool = False,
) -> Dict[str, str]:
    """Return pinned Sarathi kid -> base64url Ed25519 public key `x` mapping."""
    if override is not None:
        return {str(k).strip(): str(v).strip() for k, v in override.items() if str(k).strip() and str(v).strip()}
    raw = (api_settings.sarathi_pinned_keys_json or "").strip()
    if not raw:
        if raise_on_invalid:
            raise JWTAuthError("SARATHI_PINNED_KEYS_JSON cannot be empty.")
        return {}
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict) or not parsed:
            raise ValueError("SARATHI_PINNED_KEYS_JSON must be a non-empty JSON object.")
        cleaned = {str(k).strip(): str(v).strip() for k, v in parsed.items() if str(k).strip() and str(v).strip()}
        if not cleaned:
            raise ValueError("SARATHI_PINNED_KEYS_JSON contains no valid kid -> x entries.")
        for kid_key, x_val in cleaned.items():
            validate_ed25519_public_key(x_val)
        return cleaned
    except Exception as exc:
        logger.warning("Failed to parse SARATHI_PINNED_KEYS_JSON: %s", exc)
        if raise_on_invalid:
            raise JWTAuthError(f"Invalid SARATHI_PINNED_KEYS_JSON: {exc}") from exc
    return {}


def _load_sarathi_caller_entitlements(
    override: Optional[Dict[str, Set[str]]] = None,
) -> Dict[str, Set[str]]:
    """Return Sarathi evaluator_id -> allowed policy_reference set."""
    if override is not None:
        return {str(k).strip(): {str(p).strip() for p in v if str(p).strip()} for k, v in override.items()}
    raw = (api_settings.sarathi_caller_entitlements_json or "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return {
                str(k).strip(): {str(p).strip() for p in v if str(p).strip()}
                for k, v in parsed.items()
                if str(k).strip() and isinstance(v, (list, set, tuple))
            }
    except Exception as exc:
        logger.warning("Failed to parse SARATHI_CALLER_ENTITLEMENTS_JSON: %s", exc)
    return {}


def _resolve_pinned_ed25519_key(
    kid: Optional[str],
    pinned_keys: Dict[str, str],
) -> ed25519.Ed25519PublicKey:
    """Resolve an Ed25519 public key strictly from pinned kid -> base64url x."""
    if not kid or not isinstance(kid, str) or not kid.strip():
        raise JWTAuthError("Sarathi EdDSA token is missing required 'kid' header.")
    x_val = pinned_keys.get(kid.strip())
    if not x_val:
        raise JWTAuthError(f"Signing key kid '{kid}' is not in CMO's pinned Sarathi key list.")
    return validate_ed25519_public_key(x_val)


def log_security_audit(
    outcome: str,
    reason_code: str,
    *,
    actor: Optional[str] = None,
    actor_type: Optional[str] = None,
    auth_method: Optional[str] = None,
    issuer: Optional[str] = None,
    jti: Optional[str] = None,
    policy_ref: Optional[str] = None,
    trace_id: Optional[str] = None,
    execution_id: Optional[str] = None,
    evaluator_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Emit sanitized structured security audit log without secrets or raw tokens."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "outcome": outcome,
        "reason_code": reason_code,
        "actor": actor or "anonymous",
        "actor_type": actor_type or "unknown",
        "auth_method": auth_method or "unknown",
        "issuer": issuer or "unknown",
        "jti_sha256": hashlib.sha256(jti.encode("utf-8")).hexdigest()[:16] if jti else None,
        "policy_ref": policy_ref,
        "trace_id": _sanitize_sarathi_text(trace_id),
        "execution_id": _sanitize_sarathi_text(execution_id),
        "evaluator_id": _sanitize_sarathi_text(evaluator_id),
    }
    msg = json.dumps(record, sort_keys=True)
    if outcome == "DENY":
        logger.warning("SECURITY_AUDIT %s", msg)
    else:
        logger.info("SECURITY_AUDIT %s", msg)
    return record


class JtiReplayStore:
    """Atomic, concurrency-safe SQLite JTI replay protection store across workers."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, timeout=5.0, isolation_level=None)
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    def _init_schema(self) -> None:
        try:
            with self._lock:
                conn = self._connect()
                try:
                    if self.db_path != ":memory:":
                        conn.execute("PRAGMA journal_mode=WAL")
                    conn.execute(
                        "CREATE TABLE IF NOT EXISTS jti_replay ("
                        "jti TEXT PRIMARY KEY, "
                        "exp INTEGER NOT NULL, "
                        "recorded_at INTEGER NOT NULL)"
                    )
                finally:
                    conn.close()
        except sqlite3.Error as exc:
            raise ReplayStoreUnavailableError(f"Failed to initialize JTI replay store: {exc}") from exc

    def consume_jti(self, jti: str, exp_ts: int) -> None:
        """Atomically record a JTI; raises JWTReplayError on replay or ReplayStoreUnavailableError on DB failure."""
        if not jti or not jti.strip():
            raise JWTAuthError("JWT token is missing required 'jti' claim.")
        now_ts = int(time.time())
        try:
            with self._lock:
                conn = self._connect()
                try:
                    conn.execute("BEGIN IMMEDIATE")
                    conn.execute("DELETE FROM jti_replay WHERE exp < ?", (now_ts,))
                    conn.execute(
                        "INSERT INTO jti_replay (jti, exp, recorded_at) VALUES (?, ?, ?)",
                        (jti.strip(), int(exp_ts), now_ts),
                    )
                    conn.execute("COMMIT")
                except sqlite3.IntegrityError as exc:
                    conn.execute("ROLLBACK")
                    raise JWTReplayError("Token replay detected: 'jti' has already been consumed.") from exc
                except sqlite3.Error as exc:
                    try:
                        conn.execute("ROLLBACK")
                    except sqlite3.Error:
                        pass
                    raise ReplayStoreUnavailableError(f"JTI replay store failure: {exc}") from exc
                finally:
                    conn.close()
        except (JWTReplayError, ReplayStoreUnavailableError):
            raise
        except sqlite3.Error as exc:
            raise ReplayStoreUnavailableError(f"JTI replay store unavailable: {exc}") from exc


_REPLAY_STORE_LOCK = threading.Lock()
_REPLAY_STORES: Dict[str, JtiReplayStore] = {}


def get_jti_replay_store(db_path: Optional[str] = None) -> JtiReplayStore:
    """Return process-wide JtiReplayStore for the configured db_path."""
    path = (db_path or api_settings.auth_replay_db_path or "").strip()
    if not path:
        raise ReplayStoreUnavailableError("AUTH_REPLAY_DB_PATH is not configured.")
    with _REPLAY_STORE_LOCK:
        store = _REPLAY_STORES.get(path)
        if store is None:
            store = JtiReplayStore(path)
            _REPLAY_STORES[path] = store
        return store


def reset_jti_replay_store(db_path: Optional[str] = None) -> None:
    """Clear cached JtiReplayStore instances (for tests)."""
    with _REPLAY_STORE_LOCK:
        if db_path is None:
            _REPLAY_STORES.clear()
        else:
            _REPLAY_STORES.pop(db_path, None)


def resolve_permissions_from_records(
    roles: List[str],
    trusted_records: Optional[Dict[str, Tuple[str, ...]]] = None,
) -> List[str]:
    """Resolve permissions strictly from trusted server-side role-permission records."""
    mapping = trusted_records or TRUSTED_ROLE_PERMISSIONS
    perms: Set[str] = set()
    for role in roles:
        role_perms = mapping.get(role.strip().lower())
        if role_perms:
            perms.update(role_perms)
    return sorted(perms)


def _classify_actor_type(actor: str, iss: Optional[str], payload: Dict[str, Any]) -> str:
    actor_low = actor.strip().lower()
    biqos_actors = {a.strip().lower() for a in api_settings.auth_biqos_actors.split(",") if a.strip()}
    machine_actors = {a.strip().lower() for a in api_settings.auth_machine_actors.split(",") if a.strip()}
    if actor_low in biqos_actors or (iss and iss.strip().lower() == "biqos"):
        return "biqos"
    if actor_low in machine_actors or str(payload.get("actor_type", "")).strip().lower() == "machine":
        return "machine"
    return "human"


def authorize_biqos_identity(identity: TantraIdentity) -> TantraIdentity:
    """Isolate BIQOS service authorization from TANTRA machine and human reviewer paths."""
    if identity.actor_type != "biqos" or "biqos:read" not in identity.permissions:
        log_security_audit(
            "DENY",
            "DENY:BIQOS_AUTHORIZATION_REQUIRED",
            actor=identity.actor,
            actor_type=identity.actor_type,
            auth_method=identity.auth_method,
            issuer=identity.issuer,
            jti=identity.jti,
        )
        raise ReviewerIdentityMismatchError("Caller is not an authorized BIQOS identity.")
    return identity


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
    """Ensure Ed25519 public key (PEM SPKI, base64 DER, raw 32-byte base64url/hex, or JWK) is valid."""
    if not pem_str or not pem_str.strip():
        raise JWTAuthError("Authoritative EdDSA public key is missing.")
    cleaned = pem_str.replace("\\n", "\n").strip()
    if cleaned.startswith("{"):
        try:
            jwk_dict = json.loads(cleaned)
            if jwk_dict.get("kty") != "OKP" or jwk_dict.get("crv") != "Ed25519":
                raise JWTAuthError("Ed25519 JWK must have kty='OKP' and crv='Ed25519'.")
            key = jwt.PyJWK.from_dict(jwk_dict).key
            if not isinstance(key, ed25519.Ed25519PublicKey):
                raise JWTAuthError("Authoritative EdDSA key must be an Ed25519 public key.")
            return key
        except JWTAuthError:
            raise
        except Exception as exc:
            raise JWTAuthError(f"Authoritative EdDSA JWK is malformed: {exc}") from exc
    try:
        key = load_pem_public_key(cleaned.encode("utf-8"))
    except Exception as exc:
        import base64
        compact = re.sub(r"\s+", "", cleaned)
        try:
            padded = compact + "=" * (-len(compact) % 4)
            raw = base64.urlsafe_b64decode(padded.encode("ascii"))
            if len(raw) == 32:
                return ed25519.Ed25519PublicKey.from_public_bytes(raw)
        except Exception:
            pass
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
    tantra_eddsa_only: bool = False,
    require_jti: bool = False,
    replay_store: Optional[JtiReplayStore] = None,
    require_evaluator_claims: bool = False,
    pinned_keys: Optional[Dict[str, str]] = None,
    caller_entitlements: Optional[Dict[str, Set[str]]] = None,
    required_policy: Optional[str] = None,
) -> TantraIdentity:
    """Decode and validate an EdDSA / RS256 (or dev HS256) JWT with fail-closed replay and claim checks."""
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")
        kid = header.get("kid")
    except Exception as exc:
        log_security_audit("DENY", "DENY:MALFORMED_JWT_HEADER")
        raise JWTAuthError("Bearer token is malformed or has an unreadable JWT header.") from exc

    if tantra_eddsa_only and alg != "EdDSA":
        log_security_audit("DENY", "DENY:DISALLOWED_ALGORITHM", auth_method=str(alg))
        raise JWTAuthError(f"TANTRA authentication requires EdDSA; algorithm '{alg}' is rejected.")

    if alg in ("RS256", "EdDSA"):
        try:
            unverified_iss = jwt.decode(token, options={"verify_signature": False}).get("iss")
        except Exception:
            unverified_iss = None
        is_sarathi_authority = unverified_iss == api_settings.sarathi_issuer

        active_pinned_keys = _load_sarathi_pinned_keys(
            pinned_keys,
            raise_on_invalid=is_sarathi_authority and pinned_keys is None,
        )
        asymmetric_key: Union[rsa.RSAPublicKey, ed25519.Ed25519PublicKey]
        if is_sarathi_authority:
            if alg != "EdDSA":
                log_security_audit("DENY", "DENY:SARATHI_REQUIRES_EDDSA", auth_method=str(alg), issuer=str(unverified_iss))
                raise JWTAuthError(f"Sarathi authority tokens require EdDSA; '{alg}' is rejected.")
            if not active_pinned_keys:
                log_security_audit("DENY", "DENY:MISSING_VERIFICATION_KEY", auth_method=alg, issuer=str(unverified_iss))
                raise JWTAuthError("Sarathi pinned Ed25519 keys are not configured.")
            # Sarathi v1.5 contract (N1): always verify Sarathi-issuer tokens strictly against pinned keys
            asymmetric_key = _resolve_pinned_ed25519_key(kid, active_pinned_keys)
            leeway = min(api_settings.sarathi_clock_skew_seconds, 5)
        else:
            if alg == "EdDSA" and not public_key_pem and jwks_payload is None and kid and kid in active_pinned_keys:
                asymmetric_key = _resolve_pinned_ed25519_key(kid, active_pinned_keys)
            elif public_key_pem:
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
            elif alg == "EdDSA" and active_pinned_keys:
                asymmetric_key = _resolve_pinned_ed25519_key(kid, active_pinned_keys)
            else:
                log_security_audit("DENY", "DENY:MISSING_VERIFICATION_KEY", auth_method=alg)
                raise JWTAuthError(
                    f"{alg} token supplied but neither AUTH_JWT_PUBLIC_KEY nor AUTH_JWKS_URL is configured."
                )
            leeway = api_settings.auth_clock_skew_seconds if tantra_eddsa_only else 300
        try:
            payload = jwt.decode(
                token,
                asymmetric_key,
                algorithms=[alg],
                leeway=leeway,
                options={"verify_aud": False, "verify_nbf": True, "verify_exp": True},
            )
        except jwt.ExpiredSignatureError as exc:
            log_security_audit("DENY", "DENY:TOKEN_EXPIRED", auth_method=alg)
            raise JWTAuthError("JWT token has expired.") from exc
        except jwt.ImmatureSignatureError as exc:
            log_security_audit("DENY", "DENY:TOKEN_NOT_YET_VALID", auth_method=alg)
            raise JWTAuthError(f"JWT token is not yet valid: {exc}") from exc
        except jwt.InvalidTokenError as exc:
            log_security_audit("DENY", "DENY:INVALID_SIGNATURE_OR_CLAIMS", auth_method=alg)
            raise JWTAuthError(f"JWT {alg} signature or claims invalid: {exc}") from exc

        now_ts = time.time()
        enforce_full_claims = tantra_eddsa_only or require_jti or is_sarathi_authority

        iat = payload.get("iat")
        nbf = payload.get("nbf")
        exp = payload.get("exp")
        if enforce_full_claims and (iat is None or nbf is None or exp is None):
            log_security_audit("DENY", "DENY:MISSING_TEMPORAL_CLAIMS", auth_method=alg)
            raise JWTAuthError("JWT token is missing mandatory 'exp', 'iat', or 'nbf' claim.")

        if iat is not None:
            iat_ts = iat.timestamp() if isinstance(iat, datetime) else float(iat)
            if iat_ts > now_ts + leeway:
                log_security_audit("DENY", "DENY:IAT_FUTURE_SKEW", auth_method=alg)
                raise JWTAuthError("JWT iat timestamp is too far in the future.")
            if is_sarathi_authority and nbf is not None:
                nbf_ts = nbf.timestamp() if isinstance(nbf, datetime) else float(nbf)
                if int(nbf_ts) != int(iat_ts):
                    log_security_audit("DENY", "DENY:SARATHI_NBF_IAT_MISMATCH", auth_method=alg)
                    raise JWTAuthError("Sarathi JWT 'nbf' must equal 'iat'.")
            if exp is not None:
                exp_ts = exp.timestamp() if isinstance(exp, datetime) else float(exp)
                max_life = (
                    min(api_settings.sarathi_max_token_lifetime_seconds, 60)
                    if is_sarathi_authority
                    else api_settings.auth_max_token_lifetime_seconds
                )
                if (exp_ts - iat_ts) > max_life:
                    log_security_audit("DENY", "DENY:EXCESSIVE_TOKEN_LIFETIME", auth_method=alg)
                    raise JWTAuthError("JWT token lifetime exceeds maximum allowed duration.")

        sub = payload.get("sub")
        if not sub or not isinstance(sub, str) or not sub.strip():
            log_security_audit("DENY", "DENY:MISSING_SUB", auth_method=alg)
            raise JWTAuthError("JWT token is missing required 'sub' (actor) claim.")

        iss = payload.get("iss")
        if not isinstance(iss, str) or not iss.strip():
            log_security_audit("DENY", "DENY:MISSING_ISS", actor=sub.strip(), auth_method=alg)
            raise JWTAuthError("JWT token is missing required 'iss' claim.")
        if strict_rs256 and iss == "masterdb-test-fixture":
            log_security_audit("DENY", "DENY:PROHIBITED_TEST_ISSUER", actor=sub.strip(), auth_method=alg, issuer=iss)
            raise JWTAuthError("Test issuer 'masterdb-test-fixture' is prohibited under strict RS256 mode.")
        if iss not in allowed_issuers:
            raise JWTAuthError(f"Untrusted JWT issuer '{iss}'.")

        aud = payload.get("aud")
        if not aud:
            raise JWTAuthError("JWT token is missing required 'aud' claim.")
        aud_list = [aud] if isinstance(aud, str) else list(aud) if isinstance(aud, list) else []
        if not aud_list or not any(a in allowed_audiences for a in aud_list):
            raise JWTAuthError(f"Untrusted JWT audience claim '{aud}'.")
        if is_sarathi_authority and set(aud_list) != {"cmo"}:
            log_security_audit(
                "DENY",
                "DENY:SARATHI_AUDIENCE_MISMATCH",
                actor=str(payload.get("sub", "")).strip() or None,
                auth_method=alg,
                issuer=iss,
            )
            raise JWTAuthError(
                f"Sarathi authority tokens for CMO must target audience 'cmo'; '{aud}' is rejected."
            )

        if is_sarathi_authority:
            valid_roles = []
        else:
            roles = payload.get("roles")
            if not isinstance(roles, list):
                raise JWTAuthError("JWT token is missing required 'roles' list claim.")
            valid_roles = [r.strip() for r in roles if isinstance(r, str) and r.strip()]
            if not valid_roles:
                raise JWTAuthError("JWT token contains no valid roles.")

        # Validate sarathi:-prefixed claims (v1.5) or legacy evaluator claims
        sarathi_trace_id = _sanitize_sarathi_text(payload.get("sarathi:trace_id"))
        sarathi_execution_id = _sanitize_sarathi_text(payload.get("sarathi:execution_id"))
        if is_sarathi_authority:
            policy_ref = payload.get("sarathi:policy_reference")
            verdict = payload.get("sarathi:verdict")
            evaluator_id = payload.get("sarathi:evaluator_id")
            if verdict != "ALLOW":
                log_security_audit(
                    "DENY",
                    "DENY:SARATHI_VERDICT_NOT_ALLOW",
                    actor=sub.strip(),
                    auth_method=alg,
                    issuer=iss,
                    policy_ref=str(policy_ref) if policy_ref else None,
                    trace_id=sarathi_trace_id,
                    execution_id=sarathi_execution_id,
                    evaluator_id=str(evaluator_id) if evaluator_id else None,
                )
                raise JWTAuthError(f"Sarathi token verdict must be exact 'ALLOW'; got '{verdict}'.")
            entitlements = _load_sarathi_caller_entitlements(caller_entitlements)
            eval_str = str(evaluator_id).strip() if isinstance(evaluator_id, str) else ""
            policy_str = str(policy_ref).strip() if isinstance(policy_ref, str) else ""
            if not eval_str or eval_str not in entitlements:
                log_security_audit(
                    "DENY",
                    "DENY:SARATHI_CALLER_NOT_ENTITLED",
                    actor=sub.strip(),
                    auth_method=alg,
                    issuer=iss,
                    policy_ref=policy_str or None,
                    trace_id=sarathi_trace_id,
                    execution_id=sarathi_execution_id,
                    evaluator_id=eval_str or None,
                )
                raise JWTAuthError(f"Sarathi caller '{eval_str}' is not in CMO's entitled caller table.")
            if not policy_str or policy_str not in entitlements[eval_str]:
                log_security_audit(
                    "DENY",
                    "DENY:SARATHI_POLICY_NOT_ENTITLED",
                    actor=sub.strip(),
                    auth_method=alg,
                    issuer=iss,
                    policy_ref=policy_str or None,
                    trace_id=sarathi_trace_id,
                    execution_id=sarathi_execution_id,
                    evaluator_id=eval_str,
                )
                raise JWTAuthError(
                    f"Sarathi caller '{eval_str}' is not entitled to policy_reference '{policy_str}'."
                )
            if required_policy and policy_str != required_policy:
                log_security_audit(
                    "DENY",
                    "DENY:SARATHI_ROUTE_POLICY_MISMATCH",
                    actor=sub.strip(),
                    auth_method=alg,
                    issuer=iss,
                    policy_ref=policy_str,
                    trace_id=sarathi_trace_id,
                    execution_id=sarathi_execution_id,
                    evaluator_id=eval_str,
                )
                raise JWTAuthError(
                    f"Route requires policy_reference '{required_policy}', got '{policy_str}'."
                )
        else:
            policy_ref = payload.get("sarathi:policy_reference") or payload.get("policy_ref") or payload.get("policy_reference")
            verdict = payload.get("sarathi:verdict") or payload.get("verdict")
            evaluator_id = payload.get("sarathi:evaluator_id") or payload.get("evaluator_id")
            if required_policy and policy_ref and str(policy_ref).strip() != required_policy:
                log_security_audit(
                    "DENY",
                    "DENY:ROUTE_POLICY_MISMATCH",
                    actor=sub.strip(),
                    auth_method=alg,
                    issuer=iss,
                    policy_ref=str(policy_ref).strip(),
                )
                raise JWTAuthError(
                    f"Route requires policy_reference '{required_policy}', got '{str(policy_ref).strip()}'."
                )
            if require_evaluator_claims and (not evaluator_id or not policy_ref or not verdict):
                log_security_audit(
                    "DENY",
                    "DENY:MISSING_EVALUATOR_CLAIMS",
                    actor=sub.strip(),
                    auth_method=alg,
                    issuer=iss,
                )
                raise JWTAuthError("JWT token is missing required evaluator_id, policy_ref, or verdict claim.")
            if verdict is not None:
                v_upper = str(verdict).strip().upper()
                if v_upper in _DENIED_VERDICTS or v_upper not in _ALLOWED_VERDICTS:
                    log_security_audit(
                        "DENY",
                        "DENY:EVALUATOR_VERDICT_REJECTED",
                        actor=sub.strip(),
                        auth_method=alg,
                        issuer=iss,
                        policy_ref=str(policy_ref) if policy_ref else None,
                    )
                    raise JWTAuthError(f"JWT evaluator verdict '{verdict}' is not authorized.")

        # Atomic JTI replay protection (mandatory under tantra_eddsa_only / require_jti)
        jti_raw = payload.get("jti")
        jti_val = jti_raw.strip() if isinstance(jti_raw, str) and jti_raw.strip() else None
        if enforce_full_claims and not jti_val:
            log_security_audit("DENY", "DENY:MISSING_JTI", actor=sub.strip(), auth_method=alg, issuer=iss)
            raise JWTAuthError("JWT token is missing required 'jti' claim.")

        if jti_val and (enforce_full_claims or replay_store is not None):
            base_exp = int(exp.timestamp() if isinstance(exp, datetime) else float(exp)) if exp is not None else int(time.time() + 300)
            exp_val = base_exp + max(0, int(leeway))
            active_store = replay_store or get_jti_replay_store()
            active_store.consume_jti(jti_val, exp_val)

        actor_type = "machine" if is_sarathi_authority else _classify_actor_type(sub.strip(), iss, payload)
        if is_sarathi_authority:
            resolved_perms = sorted(SARATHI_POLICY_PERMISSIONS.get(str(policy_ref).strip(), ()))
        else:
            resolved_perms = resolve_permissions_from_records(valid_roles)
        is_tantra = iss in (
            "https://sarathi.bhiv.internal/authority",
            "tantra-sarathi",
            "masterdb",
            "masterdb-production",
            "masterdb-test-fixture",
        )
        log_security_audit(
            "ALLOW",
            "ALLOW:TOKEN_VERIFIED",
            actor=sub.strip(),
            actor_type=actor_type,
            auth_method=alg,
            issuer=iss,
            jti=jti_val,
            policy_ref=str(policy_ref) if policy_ref else None,
            trace_id=sarathi_trace_id,
            execution_id=sarathi_execution_id,
            evaluator_id=str(evaluator_id) if evaluator_id else None,
        )
        return TantraIdentity(
            actor=sub.strip(),
            roles=valid_roles,
            permissions=resolved_perms,
            auth_method=alg,
            issuer=iss,
            actor_type=actor_type,
            jti=jti_val,
            evaluator_id=str(evaluator_id) if evaluator_id else None,
            policy_reference=str(policy_ref) if policy_ref else None,
            verdict=str(verdict) if verdict else None,
            trace_id=sarathi_trace_id,
            execution_id=sarathi_execution_id,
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
    tantra_eddsa_only: Optional[bool] = None,
    require_jti: bool = False,
    replay_store: Optional[JtiReplayStore] = None,
    require_evaluator_claims: bool = False,
    pinned_keys: Optional[Dict[str, str]] = None,
    caller_entitlements: Optional[Dict[str, Set[str]]] = None,
    required_policy: Optional[str] = None,
) -> TantraIdentity:
    """Verify Bearer token and resolve a TantraIdentity.

    - When tantra_eddsa_only=True: enforces EdDSA-only, mandatory exp/iat/nbf/iss/aud/sub/jti,
      max token lifetime, and atomic JTI replay protection.
    - When strict_rs256=True: rejects mock placeholder strings and requires a cryptographically
      verified asymmetric JWT with valid claims.
    - In non-strict development/test mode: validates any supplied 3-segment JWT cleanly,
      or allows non-JWT development bearer tokens while marking is_tantra_verified=False.
    """
    clean_token = (token or "").strip()
    if not clean_token:
        raise JWTAuthError("Bearer token cannot be empty.")
    if clean_token in REVOKED_DEV_TOKENS:
        log_security_audit("DENY", "DENY:REVOKED_DEV_TOKEN")
        raise JWTAuthError("Development session token has been revoked.")
    if is_production_environment() and clean_token in MOCK_PLACEHOLDER_TOKENS:
        log_security_audit("DENY", "DENY:MOCK_TOKEN_IN_PRODUCTION")
        raise JWTAuthError("Mock tokens are rejected in production environment.")

    eddsa_only = api_settings.auth_tantra_eddsa_only if tantra_eddsa_only is None else tantra_eddsa_only
    strict = (api_settings.auth_strict_rs256 if strict_rs256 is None else strict_rs256) or eddsa_only
    resolved_pem = load_rsa_public_key_pem(
        public_key_pem if public_key_pem is not None else api_settings.auth_jwt_public_key,
        public_key_path if public_key_path is not None else api_settings.auth_jwt_public_key_path,
    )
    resolved_jwks_url = (api_settings.auth_jwks_url if jwks_url is None else jwks_url).strip()
    resolved_secret = hs256_secret if hs256_secret is not None else api_settings.auth_jwt_secret
    allowed_issuers = _parse_csv_set(
        api_settings.auth_jwt_issuers,
        {
            "https://sarathi.bhiv.internal/authority",
            "tantra-sarathi",
            "masterdb",
            "masterdb-production",
            "masterdb-local",
        },
    )
    if not strict:
        allowed_issuers.add("masterdb-test-fixture")
    allowed_audiences = _parse_csv_set(
        api_settings.auth_jwt_audiences,
        {"cmo", "masterdb", "tantra-bridge", "masterdb-production", "cmo-agent"},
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
            tantra_eddsa_only=eddsa_only,
            require_jti=require_jti or eddsa_only,
            replay_store=replay_store,
            require_evaluator_claims=require_evaluator_claims,
            pinned_keys=pinned_keys,
            caller_entitlements=caller_entitlements,
            required_policy=required_policy,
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
            replay_store=replay_store,
            require_evaluator_claims=require_evaluator_claims,
            pinned_keys=pinned_keys,
            caller_entitlements=caller_entitlements,
            required_policy=required_policy,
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
    """Enforce reviewer identity separation (BLK-001) and CMO-P1-14 identity binding.

    - Machine tokens (actor_type == 'machine'): human reviewer identity MUST be distinct
      from the machine JWT `sub` (removes direct human reviewer binding to machine `sub`).
    - BIQOS tokens (actor_type == 'biqos'): prohibited from performing human reviewer sign-off.
    - Human tokens (actor_type == 'human'): bound to verified JWT `sub` under CMO-P1-14.
    """
    claimed_clean = (claimed_identity or "").strip()
    if identity.actor_type == "biqos":
        raise ReviewerIdentityMismatchError(
            "BIQOS service identity cannot perform human reviewer sign-off (BLK-001)."
        )

    actor_norm = _normalize_identity_text(identity.actor)
    claimed_norm = _normalize_identity_text(claimed_clean)

    if identity.actor_type == "machine":
        if not claimed_norm or claimed_norm == actor_norm:
            raise ReviewerIdentityMismatchError(
                f"Human reviewer identity cannot be bound to machine JWT subject '{identity.actor}' (BLK-001)."
            )
        return claimed_clean, {
            "identity_bound": False,
            "identity_separation": "MACHINE_HUMAN_SEPARATED",
            "machine_actor": identity.actor,
            "human_reviewer": claimed_clean,
            "token_subject": identity.actor,
            "token_auth_method": identity.auth_method,
            "token_verified": identity.is_tantra_verified,
            "token_issuer": identity.issuer,
        }

    enforce = api_settings.auth_strict_rs256 if strict is None else strict
    requires_binding = enforce or identity.auth_method in ("RS256", "EdDSA", "HS256")

    if not requires_binding:
        return claimed_clean, {
            "identity_bound": False,
            "token_subject": identity.actor,
            "token_auth_method": identity.auth_method,
            "token_verified": identity.is_tantra_verified,
        }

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
