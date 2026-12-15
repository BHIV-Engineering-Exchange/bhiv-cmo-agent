# CMO → MASTERDB Runtime Integration (`CMO_MASTERDB_INTEGRATION.md`)

**Owner:** Rhugved (CMO Runtime & MASTERDB Integration)  
**Shared Architecture:** `CMO Kernel -> FastAPI -> MASTERDB`  
**Target MASTERDB Service:** `BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service`  
**Primary Capability:** `cap-cmo-marketing-intelligence` (`CMO_AGENT`)

---

## 1. Reuse Principle & Boundary Discipline

Per the shared ecosystem architecture:
- **Zero Duplicate Databases, Vector Stores, RAG Engines, or Model Gateways:** CMO Agent reuses its existing deterministic `RAGPipeline` / `DecisionWorkflow` kernel (`src/evidence_rag/`) and delegates external dataset governance, capability access control, 5-pillar campaign integrity validation alignment, and Pravah replay ledger event auditing to MASTERDB via `MasterDBPersistenceAdapter` (`src/evidence_rag/api/masterdb_client.py`).
- **Fail-Closed Degradation:** When `MASTERDB_URL` is unconfigured, unreachable, or times out, local durable `RecordStore` JSON persistence continues uninterrupted and retrieval explicitly returns `OFFLINE_FALLBACK` / `TIMEOUT` / `LOCAL_STORE_FALLBACK` (`data: null`) without fabricating records.

---

## 2. Implemented MASTERDB Connectivity & Protocol Alignment

| Step / Surface | MASTERDB Target Endpoint | CMO Implementation | Behavior & Guarantees |
|---|---|---|---|
| **Health / Readiness / Identity** | `GET /health`, `GET /ready`, `GET /runtime/identity` | `MasterDBPersistenceAdapter.check_connection()` & `GET /api/v1/masterdb/status` | Fixes prior `:8000` hardcoded self-probe block (only blocks genuine same-port self loops against `api_settings.api_port`); measures latency (`latency_ms`) and reports `MASTERDB_CONNECTED` vs `LOCAL_STORE_FALLBACK`. |
| **Token Exchange** | `POST /auth/token` | `MasterDBPersistenceAdapter.request_service_token()` & `POST /api/v1/auth/token` | Exchanges `actor` + `password` for an expiring MASTERDB JWT when configured; never embeds secrets or sends placeholder mock strings in `AUTH_STRICT_RS256=true` mode. |
| **Capability & Contract Discovery** | `GET /capabilities/{capability_id}`, `GET /capabilities/{capability_id}/contract` | `MasterDBPersistenceAdapter.get_capability_contract()` & `GET /api/v1/masterdb/capability` | Resolves live capability metadata and machine-readable MDU/capability contract references for `cap-cmo-marketing-intelligence`. |
| **Governed Data Retrieval** | `POST /access/request` -> `POST /capabilities/{capability_id}/retrieve` | `MasterDBPersistenceAdapter.fetch_marketing_intelligence()` & `POST /api/v1/masterdb/retrieve` | Obtains scoped `AccessContract`, retrieves `CapabilityRetrieveResponse`, propagates `X-Trace-Id` / `X-Correlation-Id` / `trace_id`, verifies `content_digest_sha256` (returning `DIGEST_MISMATCH` on tamper), preserves `provenance`, and runs 5-pillar validation. |
| **5-Pillar Campaign Data Validation** | Aligned with MASTERDB `services/cmo_data_validation_service.py` | `CMORecordValidator` (`src/evidence_rag/api/cmo_validation.py`) & `POST /api/v1/masterdb/validate-records` | Evaluates Schema Consistency (25%), Completeness (25%), 48h Temporal Freshness SLA (20%), Metric Integrity Boundaries (15%), and Duplicate Detection (15%), producing `CERTIFIED` / `CONDITIONAL_APPROVAL` / `REJECTED`. |
| **Pravah Replay Ledger Sync** | `POST /pravah/events`, `GET /pravah/ledger` | `MasterDBPersistenceAdapter.emit_pravah_event()` / `_sync_audit_event()` & `GET /api/v1/masterdb/pravah/ledger` | Emits strict `PravahEvent` envelopes (`extra="forbid"`, valid `PravahEventType` values `VALIDATION_COMPLETED`, `COMPLIANCE_EVALUATED`, `CERTIFICATION_GRANTED`, `STATUS_CHANGED`, `TRANSITION_FAILED`; `entity_type="task"`, `correlation_id=record.trace_id`, deterministic `idempotency_key`, and Bearer auth). Records sync outcomes in `last_pravah_sync` / `pravah_sync_log`. |

---

## 3. JWT & TANTRA Security Alignment (`src/evidence_rag/api/security.py`)

Aligned directly with MASTERDB `auth/service.py` (`AuthService.decode_token`):
- Uses `PyJWT` + `cryptography` (`AUTH_JWT_PUBLIC_KEY` or `AUTH_JWT_PUBLIC_KEY_PATH`, enforcing `>=2048`-bit RSA).
- Validates `alg == RS256`, `exp`, `nbf`, `iat` skew (`<= 300s`), non-empty `sub`, trusted `iss` (`tantra-sarathi`, `masterdb`, `masterdb-production`, plus `masterdb-local` / non-prod `masterdb-test-fixture`), trusted `aud` (`masterdb`, `tantra-bridge`, `masterdb-production`, `cmo-agent`), and non-empty `roles`.
- Rejects `alg=none`, tampered signatures, expired tokens, HS256 symmetric tokens, and mock placeholder strings (`mock-rs256-test-token`, `test-token`, `cmo-session-dev-token`) under `AUTH_STRICT_RS256=true`.

---

## 4. Governance & Side-Effect Isolation

- **Proposals (`src/evidence_rag/api/routes/proposals.py`):** Halts strictly at `AWAITING_APPROVAL`, `CONFLICT_DETECTED`, or `INSUFFICIENT_EVIDENCE` until an explicit human reviewer approves/rejects.
- **Execution Gate (`src/evidence_rag/api/routes/contracts.py`):** `CMO_EXECUTION_ENABLED=false` by default; `POST /api/v1/execution/execute` returns HTTP `403 EXECUTION_DISABLED`.
- **ARTHA Finance (`src/evidence_rag/api/artha_client.py`):** Strictly read-only `GET` (`ARTHA_READ_ONLY=true`, `ARTHA_WRITE_CONTRACT_APPROVED=false`) unless an explicitly approved write contract matches method and path.
