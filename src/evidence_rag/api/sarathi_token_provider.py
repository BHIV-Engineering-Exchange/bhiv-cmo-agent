"""Dedicated Sarathi /sarathi/enforce per-request EdDSA token provider for outbound MasterDB calls."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from typing import Any, Callable, Dict, Optional
import uuid

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import httpx
import jwt

from evidence_rag.api.config import api_settings
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.sarathi_token_provider")

SARATHI_APPROVED_ISSUER = "https://sarathi.bhiv.internal/authority"
SARATHI_MASTERDB_AUDIENCE = "masterdb"
SARATHI_MAX_LIFETIME_SECONDS = 60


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


def _canonical_json_bytes(payload: Dict[str, Any]) -> bytes:
    return json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")


class SarathiTokenProvider:
    """Acquires fresh single-use EdDSA (Ed25519) tokens from Sarathi /sarathi/enforce."""

    def __init__(
        self,
        *,
        enforce_url: Optional[str] = None,
        evaluator_id: Optional[str] = None,
        api_key: Optional[str] = None,
        signing_private_key_hex_or_b64: Optional[str] = None,
        issuer: str = SARATHI_APPROVED_ISSUER,
        audience: str = SARATHI_MASTERDB_AUDIENCE,
        timeout_seconds: Optional[float] = None,
        http_client: Optional[httpx.Client] = None,
        token_fetcher: Optional[Callable[[str, str, Optional[str]], str]] = None,
    ) -> None:
        raw_url = (enforce_url if enforce_url is not None else (api_settings.sarathi_enforce_url or "")).strip().rstrip("/")
        if not raw_url and getattr(api_settings, "sarathi_url", ""):
            base = api_settings.sarathi_url.strip().rstrip("/")
            raw_url = base if base.endswith("/sarathi/enforce") else f"{base}/sarathi/enforce"
        self.enforce_url = raw_url
        self.evaluator_id = (
            evaluator_id if evaluator_id is not None else getattr(api_settings, "sarathi_evaluator_id", "")
        ).strip()
        self._api_key = (
            api_key
            if api_key is not None
            else _load_secret_value(
                getattr(api_settings, "sarathi_api_key", ""),
                getattr(api_settings, "sarathi_api_key_path", ""),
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

    @property
    def is_configured(self) -> bool:
        return bool(self._token_fetcher is not None or self.enforce_url)

    def _load_ed25519_private_key(self) -> Optional[Ed25519PrivateKey]:
        raw = self._signing_key_raw.strip()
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
            raise SarathiTokenError(f"Invalid Sarathi Ed25519 request-signing key: {exc}") from exc
        raise SarathiTokenError("Sarathi Ed25519 request-signing key must be 32 raw bytes (64-hex or base64url).")

    def _validate_issued_token(self, token: str, expected_policy: str) -> str:
        if not isinstance(token, str) or not token.strip():
            raise SarathiTokenError("Sarathi /sarathi/enforce returned an empty token.")
        tok = token.strip()
        try:
            hdr = jwt.get_unverified_header(tok)
            claims = jwt.decode(tok, options={"verify_signature": False})
        except jwt.InvalidTokenError as exc:
            raise SarathiTokenError(f"Sarathi returned malformed JWT: {exc}") from exc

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
        subject: Optional[str] = None,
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

        eff_trace = trace_id or f"trc-cmo-{uuid.uuid4().hex[:12]}"
        req_body: Dict[str, Any] = {
            "evaluator_id": self.evaluator_id or "bhiv.cmo.agent.prod.v1",
            "audience": self.audience,
            "policy_reference": policy,
            "sub": subject or f"cmo-req-{uuid.uuid4().hex[:12]}",
            "trace_id": eff_trace,
            "execution_id": f"exec-{uuid.uuid4().hex[:12]}",
            "ttl_seconds": SARATHI_MAX_LIFETIME_SECONDS,
        }
        body_bytes = _canonical_json_bytes(req_body)
        headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Trace-Id": eff_trace,
        }
        if self._api_key:
            headers["X-API-Key"] = self._api_key

        priv_key = self._load_ed25519_private_key()
        if priv_key is not None:
            ts = str(int(time.time()))
            digest = hashlib.sha256(body_bytes).hexdigest()
            sig_input = f"POST\n/sarathi/enforce\n{ts}\n{digest}".encode("utf-8")
            sig_b64u = base64.urlsafe_b64encode(priv_key.sign(sig_input)).rstrip(b"=").decode("ascii")
            headers["X-Sarathi-Timestamp"] = ts
            headers["X-Sarathi-Signature"] = sig_b64u

        try:
            if self._http_client is not None:
                resp = self._http_client.post(self.enforce_url, content=body_bytes, headers=headers, timeout=self.timeout_seconds)
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.post(self.enforce_url, content=body_bytes, headers=headers)
        except Exception as exc:
            raise SarathiTokenError(f"Sarathi /sarathi/enforce unreachable: {exc}") from exc

        if resp.status_code != 200:
            raise SarathiTokenError(f"Sarathi /sarathi/enforce denied request (HTTP {resp.status_code}).")

        try:
            data = resp.json()
        except Exception as exc:
            raise SarathiTokenError("Sarathi /sarathi/enforce returned invalid JSON.") from exc

        verdict = str(data.get("verdict") or data.get("sarathi:verdict") or "ALLOW").upper()
        if verdict != "ALLOW":
            raise SarathiTokenError(f"Sarathi /sarathi/enforce returned verdict={verdict}.")

        tok = data.get("token") or data.get("access_token") or data.get("jwt")
        return self._validate_issued_token(tok, policy)
