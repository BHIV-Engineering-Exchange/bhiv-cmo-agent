"""Dedicated Sarathi /sarathi/enforce per-request EdDSA token provider (Contract v1.5)."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
import os
import re
from typing import Any, Callable, Dict, Optional
import uuid

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import httpx
import jwt

from evidence_rag.api.config import api_settings, is_production_environment
from evidence_rag.api.security import JWTAuthError, _load_sarathi_pinned_keys
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.sarathi_token_provider")

SARATHI_APPROVED_ISSUER = "https://sarathi.bhiv.internal/authority"
SARATHI_MASTERDB_AUDIENCE = "masterdb"
SARATHI_MAX_LIFETIME_SECONDS = 60
_SAFE_TRACE_RE = re.compile(r"^[A-Za-z0-9._:/-]{1,128}$")


class SarathiTokenError(RuntimeError):
    """Raised when Sarathi fails closed, denies authorization, or returns an invalid EdDSA token."""


def _load_secret_value(direct_value: str, file_path: str) -> str:
    if direct_value and direct_value.strip():
        return direct_value.strip()
    if file_path and file_path.strip():
        if not os.path.exists(file_path.strip()):
            raise SarathiTokenError(f"Configured Sarathi secret path does not exist: {file_path}")
        with open(file_path.strip(), "r", encoding="utf-8") as fh:
            return fh.read().strip()
    return ""


def _b64u_nopad(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _load_ed25519_priv(raw_secret: str, label: str) -> Optional[Ed25519PrivateKey]:
    raw = (raw_secret or "").strip()
    if not raw:
        return None
    try:
        if len(raw) == 64 and all(c in "0123456789abcdefABCDEF" for c in raw):
            return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(raw))
        padded = raw + ("=" * (-len(raw) % 4))
        decoded = base64.urlsafe_b64decode(padded.encode("ascii"))
        if len(decoded) == 32:
            return Ed25519PrivateKey.from_private_bytes(decoded)
    except Exception as exc:
        raise SarathiTokenError(f"Invalid Sarathi Ed25519 {label} key: {exc}") from exc
    raise SarathiTokenError(f"Sarathi Ed25519 {label} key must be 32 raw bytes (64-hex or base64url).")


def compute_input_hash(*, method: str, path: str, body_sha256: str, call_id: str) -> str:
    input_obj = {
        "method": method.upper(),
        "path": path,
        "body_sha256": body_sha256 or hashlib.sha256(b"").hexdigest(),
        "call_id": call_id,
    }
    return hashlib.sha256(
        json.dumps(input_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def compute_decision_hash(
    *,
    trace_id: str,
    input_hash: str,
    policy_reference: str,
    evaluator_id: str,
    verdict: str = "ALLOW",
) -> str:
    dh_obj = {
        "schema_version": "tantra.decision.v1",
        "trace_id": trace_id,
        "input_hash": input_hash,
        "verdict": verdict,
        "policy_reference": policy_reference,
        "evaluator_id": evaluator_id,
    }
    return hashlib.sha256(
        json.dumps(dh_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()


def compute_decision_id(*, trace_id: str, input_hash: str, evaluator_id: str) -> str:
    did_obj = {
        "trace_id": trace_id,
        "input_hash": input_hash,
        "evaluator_id": evaluator_id,
    }
    h32 = hashlib.sha256(
        json.dumps(did_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:32]
    return f"{h32[:8]}-{h32[8:12]}-{h32[12:16]}-{h32[16:20]}-{h32[20:32]}"


def build_decision_signing_bytes(
    *,
    trace_id: str,
    input_hash: str,
    decision_id: str,
    decision_hash: str,
    policy_reference: str,
    evaluator_id: str,
    enforcement_binding: str,
    timestamp_rfc3339: str,
    verdict: str = "ALLOW",
) -> tuple[Dict[str, Any], bytes]:
    first_ten = {
        "schema_version": "tantra.decision.v1",
        "trace_id": trace_id,
        "input_hash": input_hash,
        "decision_id": decision_id,
        "decision_hash": decision_hash,
        "verdict": verdict,
        "policy_reference": policy_reference,
        "evaluator_id": evaluator_id,
        "enforcement_binding": enforcement_binding,
        "timestamp": timestamp_rfc3339,
    }
    return first_ten, json.dumps(first_ten, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def build_canonical_body_bytes(decision_body: Dict[str, Any]) -> bytes:
    return json.dumps(
        decision_body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def sign_enforce_request(
    *,
    canonical_body_bytes: bytes,
    nonce: str,
    timestamp_rfc3339: str,
    issuer_id: str,
    request_private_key: Ed25519PrivateKey,
) -> str:
    msg = (
        canonical_body_bytes
        + b"\x1e"
        + nonce.encode("utf-8")
        + b"\x1e"
        + timestamp_rfc3339.encode("utf-8")
        + b"\x1e"
        + issuer_id.encode("utf-8")
    )
    return base64.b64encode(request_private_key.sign(msg)).decode("ascii")


def build_signed_enforce_request(
    *,
    evaluator_id: str,
    issuer_id: str,
    policy_reference: str,
    trace_id: str,
    method: str,
    path: str,
    body_sha256: str = "",
    input_hash: Optional[str] = None,
    decision_private_key: Optional[Ed25519PrivateKey] = None,
    decision_key_id: Optional[str] = None,
    request_private_key: Optional[Ed25519PrivateKey] = None,
    audience: str = SARATHI_MASTERDB_AUDIENCE,
    enforcement_binding: str = "cmo.masterdb.outbound",
    timestamp_rfc3339: Optional[str] = None,
    nonce: Optional[str] = None,
    call_id: Optional[str] = None,
    execution_id: Optional[str] = None,
) -> tuple[bytes, Dict[str, str], Dict[str, str]]:
    """Build exact 11-field Contract v1.5 tantra.decision.v1 body and signed request headers."""
    if not _SAFE_TRACE_RE.fullmatch(trace_id):
        raise SarathiTokenError(f"Invalid trace_id for Sarathi Contract v1.5: {trace_id!r}")
    if decision_private_key is None:
        raise SarathiTokenError("Sarathi decision_private_key is required; unsigned requests are prohibited.")

    eff_call_id = call_id or str(uuid.uuid4())
    eff_nonce = nonce or str(uuid.uuid4())
    eff_exec_id = execution_id or str(uuid.uuid4())
    eff_ts = timestamp_rfc3339 or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    eff_input_hash = input_hash or compute_input_hash(
        method=method, path=path, body_sha256=body_sha256, call_id=eff_call_id
    )
    decision_hash = compute_decision_hash(
        trace_id=trace_id,
        input_hash=eff_input_hash,
        policy_reference=policy_reference,
        evaluator_id=evaluator_id,
    )
    decision_id = compute_decision_id(
        trace_id=trace_id,
        input_hash=eff_input_hash,
        evaluator_id=evaluator_id,
    )

    first_ten, first_ten_bytes = build_decision_signing_bytes(
        trace_id=trace_id,
        input_hash=eff_input_hash,
        decision_id=decision_id,
        decision_hash=decision_hash,
        policy_reference=policy_reference,
        evaluator_id=evaluator_id,
        enforcement_binding=enforcement_binding,
        timestamp_rfc3339=eff_ts,
    )
    dec_sig_val = _b64u_nopad(decision_private_key.sign(first_ten_bytes))

    decision_body = {
        **first_ten,
        "signature": {
            "alg": "Ed25519",
            "key_id": decision_key_id or f"{evaluator_id}#k1",
            "encoding": "base64url_no_pad",
            "value": dec_sig_val,
        },
    }
    canonical_body_bytes = build_canonical_body_bytes(decision_body)

    headers: Dict[str, str] = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Sarathi-Issuer-Id": issuer_id,
        "X-Sarathi-Request-Nonce": eff_nonce,
        "X-Sarathi-Timestamp": eff_ts,
        "X-Sarathi-Sig-Algorithm": "ed25519",
        "X-Sarathi-Execution-ID": eff_exec_id,
        "X-Sarathi-Token-Audience": audience,
        "X-Sarathi-Trace-ID": trace_id,
    }
    if request_private_key is not None:
        headers["X-Sarathi-Body-Signature"] = sign_enforce_request(
            canonical_body_bytes=canonical_body_bytes,
            nonce=eff_nonce,
            timestamp_rfc3339=eff_ts,
            issuer_id=issuer_id,
            request_private_key=request_private_key,
        )

    meta = {
        "trace_id": trace_id,
        "execution_id": eff_exec_id,
        "decision_id": decision_id,
        "decision_hash": decision_hash,
        "nonce": eff_nonce,
        "timestamp": eff_ts,
    }
    return canonical_body_bytes, headers, meta


class SarathiTokenProvider:
    """Acquires fresh single-use EdDSA (Ed25519) tokens from Sarathi /sarathi/enforce."""

    def __init__(
        self,
        *,
        enforce_url: Optional[str] = None,
        evaluator_id: Optional[str] = None,
        issuer_id: Optional[str] = None,
        api_key: Optional[str] = None,
        decision_key_id: Optional[str] = None,
        decision_private_key: Optional[str] = None,
        signing_private_key_hex_or_b64: Optional[str] = None,
        issuer: str = SARATHI_APPROVED_ISSUER,
        audience: str = SARATHI_MASTERDB_AUDIENCE,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
        token_fetcher: Optional[Callable[[str, str, Optional[str]], str]] = None,
        verify_pinned_signature: bool = False,
    ) -> None:
        raw_url = (enforce_url if enforce_url is not None else (api_settings.sarathi_enforce_url or "")).strip().rstrip("/")
        if not raw_url and getattr(api_settings, "sarathi_url", ""):
            base = api_settings.sarathi_url.strip().rstrip("/")
            raw_url = base if base.endswith("/sarathi/enforce") else f"{base}/sarathi/enforce"
        self.enforce_url = raw_url
        self.evaluator_id = (
            evaluator_id if evaluator_id is not None else getattr(api_settings, "sarathi_evaluator_id", "bhiv.cmo.agent.prod.v1")
        ).strip()
        self.issuer_id = (
            issuer_id if issuer_id is not None else getattr(api_settings, "sarathi_issuer_id", self.evaluator_id)
        ).strip()
        self._api_key = (
            api_key
            if api_key is not None
            else _load_secret_value(
                getattr(api_settings, "sarathi_api_key", ""),
                getattr(api_settings, "sarathi_api_key_path", ""),
            )
        )
        self._decision_key_id = (
            decision_key_id
            if decision_key_id is not None
            else getattr(api_settings, "sarathi_decision_key_id", "")
        ).strip() or f"{self.evaluator_id}#k1"
        self._decision_key_raw = (
            decision_private_key
            if decision_private_key is not None
            else _load_secret_value(
                getattr(api_settings, "sarathi_decision_private_key", ""),
                getattr(api_settings, "sarathi_decision_private_key_path", ""),
            )
        )
        self._signing_key_raw = (
            signing_private_key_hex_or_b64
            if signing_private_key_hex_or_b64 is not None
            else _load_secret_value(
                getattr(api_settings, "sarathi_signing_private_key", ""),
                getattr(api_settings, "sarathi_signing_private_key_path", ""),
            )
        )
        self.issuer = (issuer or SARATHI_APPROVED_ISSUER).strip()
        self.audience = (audience or SARATHI_MASTERDB_AUDIENCE).strip()
        self.timeout_seconds = float(timeout_seconds or api_settings.masterdb_timeout_seconds or 3.0)
        self._http_client = http_client
        self._token_fetcher = token_fetcher
        self._verify_pinned_signature = verify_pinned_signature

    @property
    def is_configured(self) -> bool:
        return bool(self._token_fetcher is not None or self.enforce_url)

    def _validate_issued_token(
        self,
        token: str,
        expected_policy: str,
        expected_trace_id: Optional[str] = None,
        expected_execution_id: Optional[str] = None,
    ) -> str:
        if not isinstance(token, str) or not token.strip():
            raise SarathiTokenError("Sarathi /sarathi/enforce returned an empty capability_token_jwt.")
        tok = token.strip()
        try:
            hdr = jwt.get_unverified_header(tok)
            if self._verify_pinned_signature:
                from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
                pinned = _load_sarathi_pinned_keys(raise_on_invalid=True)
                kid = str(hdr.get("kid") or "").strip()
                if kid not in pinned:
                    raise SarathiTokenError(f"Returned capability_token_jwt has unknown kid: {kid!r}")
                x_raw = pinned[kid] + ("=" * (-len(pinned[kid]) % 4))
                pub = Ed25519PublicKey.from_public_bytes(base64.urlsafe_b64decode(x_raw.encode("ascii")))
                claims = jwt.decode(
                    tok,
                    pub,
                    algorithms=["EdDSA"],
                    issuer=self.issuer,
                    audience=self.audience,
                    options={"require": ["exp", "nbf", "iat", "iss", "aud", "jti", "sub"]},
                )
            else:
                claims = jwt.decode(tok, options={"verify_signature": False})
        except (jwt.InvalidTokenError, JWTAuthError) as exc:
            raise SarathiTokenError(f"Sarathi returned invalid JWT: {exc}") from exc

        if hdr.get("alg") != "EdDSA":
            raise SarathiTokenError(f"Sarathi token alg must be EdDSA, got {hdr.get('alg')!r}.")
        if claims.get("iss") != self.issuer:
            raise SarathiTokenError(f"Sarathi token iss mismatch: {claims.get('iss')!r}.")
        if claims.get("aud") != self.audience:
            raise SarathiTokenError(f"Sarathi token aud mismatch: {claims.get('aud')!r}.")
        if claims.get("sarathi:verdict") != "ALLOW":
            raise SarathiTokenError(f"Sarathi denied token issuance (verdict={claims.get('sarathi:verdict')!r}).")
        if claims.get("sarathi:policy_reference") != expected_policy:
            raise SarathiTokenError(
                f"Sarathi token policy_reference mismatch: expected {expected_policy!r}, got {claims.get('sarathi:policy_reference')!r}."
            )
        if expected_trace_id and claims.get("sarathi:trace_id") != expected_trace_id:
            raise SarathiTokenError("Sarathi token sarathi:trace_id mismatch.")
        if expected_execution_id and claims.get("sarathi:execution_id") != expected_execution_id:
            raise SarathiTokenError("Sarathi token sarathi:execution_id mismatch.")
        if not claims.get("jti") or not claims.get("sub"):
            raise SarathiTokenError("Sarathi token missing required jti or sub claim.")
        try:
            iat = float(claims["iat"])
            nbf = float(claims["nbf"])
            exp = float(claims["exp"])
        except (KeyError, TypeError, ValueError) as exc:
            raise SarathiTokenError("Sarathi token missing valid iat/nbf/exp timestamps.") from exc
        if nbf != iat:
            raise SarathiTokenError("Sarathi token nbf must equal iat.")
        if exp <= iat or (exp - iat) > SARATHI_MAX_LIFETIME_SECONDS:
            raise SarathiTokenError("Sarathi token lifetime exceeds 60s or is non-positive.")
        return tok

    def acquire_token(
        self,
        *,
        policy_reference: str,
        trace_id: Optional[str] = None,
        method: str = "POST",
        path: str = "/cmo/workflows",
        body_sha256: str = "",
    ) -> str:
        """Acquire a fresh, single-use EdDSA token for one MasterDB HTTP call."""
        policy = (policy_reference or "").strip()
        if not policy:
            raise SarathiTokenError("policy_reference is required to acquire a Sarathi token.")

        if self._token_fetcher is not None:
            tok = self._token_fetcher(policy, self.audience, trace_id)
            return self._validate_issued_token(tok, policy)

        if not self.enforce_url:
            raise SarathiTokenError("SARATHI_ENFORCE_URL / SARATHI_URL is not configured.")
        if is_production_environment() and not self.enforce_url.lower().startswith("https://"):
            raise SarathiTokenError("SARATHI_ENFORCE_URL / SARATHI_URL must use https:// in production.")
        if not self._decision_key_raw or not self._signing_key_raw or not self._api_key:
            raise SarathiTokenError(
                "Sarathi credentials incomplete: decision key, request signing key, and API key are required."
            )

        eff_trace = trace_id or f"trc-cmo-{uuid.uuid4().hex[:12]}"
        dec_key = _load_ed25519_priv(self._decision_key_raw, "decision")
        req_key = _load_ed25519_priv(self._signing_key_raw, "request")
        body_bytes, headers, meta = build_signed_enforce_request(
            evaluator_id=self.evaluator_id,
            issuer_id=self.issuer_id,
            policy_reference=policy,
            trace_id=eff_trace,
            method=method,
            path=path,
            body_sha256=body_sha256,
            decision_private_key=dec_key,
            decision_key_id=self._decision_key_id,
            request_private_key=req_key,
            audience=self.audience,
        )
        headers["X-API-Key"] = self._api_key

        try:
            if self._http_client is not None:
                resp = self._http_client.post(self.enforce_url, content=body_bytes, headers=headers, timeout=self.timeout_seconds)
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.post(self.enforce_url, content=body_bytes, headers=headers)
        except Exception as exc:
            raise SarathiTokenError(f"Sarathi /sarathi/enforce unreachable: {exc}") from exc

        if resp.status_code != 200:
            err_code = None
            try:
                err_body = resp.json()
                err_code = err_body.get("error") or err_body.get("error_code") or err_body.get("code") or err_body.get("detail")
            except Exception:
                err_code = None
            logger.warning(
                "Sarathi /sarathi/enforce refusal: status=%s error_code=%s trace_id=%s execution_id=%s nonce=%s utc=%s",
                resp.status_code,
                err_code,
                meta["trace_id"],
                meta["execution_id"],
                meta["nonce"],
                meta["timestamp"],
            )
            raise SarathiTokenError(f"Sarathi /sarathi/enforce denied request (HTTP {resp.status_code}).")

        try:
            data = resp.json()
        except Exception as exc:
            raise SarathiTokenError("Sarathi /sarathi/enforce returned invalid JSON.") from exc

        tok = data.get("capability_token_jwt")
        if not tok:
            raise SarathiTokenError("Sarathi /sarathi/enforce 200 response missing capability_token_jwt (not authorized).")
        return self._validate_issued_token(
            tok,
            policy,
            expected_trace_id=eff_trace,
            expected_execution_id=meta["execution_id"],
        )
