# CMO–MasterDB Security Review

- **Date:** 2026-12-23
- **Status:** `IMPLEMENTATION COMPLETE — AWAITING FORMAL PLATFORM/SECURITY SIGN-OFF`

## Controls Verified

1. **TANTRA EdDSA-Only Enforcement (BLK-001):**
   - `tantra_eddsa_only=True` rejects `RS256`, `HS256`, and `none` tokens on TANTRA paths.
   - Mandatory claims (`exp`, `iat`, `nbf`, `iss`, `aud`, `sub`, `jti`), token lifetime bounds, and clock-skew tolerance are enforced.
   - `skip_replay_check` removed from `src/evidence_rag/api/security.py` and `src/evidence_rag/api/dependencies.py`; verified identity is passed cleanly via `Depends(resolve_tantra_identity)`.
2. **Identity & Permission Separation:**
   - Machine identity (`tantra-evaluator`), human reviewer identity (`bind_identity_to_reviewer`), and BIQOS identity (`authorize_biqos_identity`) are strictly separated.
   - Permissions are resolved from trusted role records rather than arbitrary JWT `permissions` claims.
3. **Tenant Isolation & Least Privilege (BLK-002 / GAP-23 / GAP-24):**
   - MasterDB `/cmo/workflows` enforces `CMO_AGENT` entitlement (`AUTH_ENTITLED_APPS_CMO_AGENT`) and explicit tenant allowlisting (`AUTH_ALLOWED_TENANTS_CMO_AGENT`).
   - Cross-tenant read/write attempts return HTTP `403` and are logged without leaking cross-tenant records.
4. **Fail-Closed & Idempotency:**
   - CMO production configuration rejects loopback `MASTERDB_URL` and `MASTERDB_ALLOW_LOCAL_FALLBACK=true`.
   - `save_record` raises `MasterDBPersistenceError` if remote `/cmo/workflows` or `/pravah/events` sync fails in production.
   - Server-side `Idempotency-Key` table (`cmo_workflow_idempotency`) prevents duplicate writes across retries.

## Open Security Sign-Off Items

1. **Multi-Replica Replay Protection:** Current `JtiReplayStore` uses local SQLite. If CMO runs multiple replicas or containers without a shared volume, an approved centralized atomic replay store (e.g., Redis) is required.
2. **Official Sarathi Key Distribution:** Confirm whether production uses pinned Ed25519 keys (`AUTH_JWT_PUBLIC_KEY` / `AUTH_SARATHI_PINNED_KEYS`) or HTTPS JWKS (`AUTH_JWKS_URL`) and provision official keys.
3. **PRAVAH Lifecycle Ordering Note:** Isolated E2E confirmed MasterDB `/pravah/events` enforces `REGISTERED -> INGESTED -> VALIDATED -> CERTIFIED`; direct `VALIDATION_COMPLETED` on a brand-new `entity_id` returns `422` unless `INGESTION_REQUESTED` precedes it.
4. **Formal Sign-Off:** Designated Platform/Security reviewer approval required before production deployment.
