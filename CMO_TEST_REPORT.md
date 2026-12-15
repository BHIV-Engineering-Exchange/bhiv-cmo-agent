# CMO Runtime Test Report (`CMO_TEST_REPORT.md`)

**Test Environment:** Windows 11, Python `3.11.9` (`.venv\Scripts\python.exe`), `pytest-9.2.0`, `PyJWT-2.15.1`, `jsonschema-4.26.0`, `fastapi-0.165.0`, `httpx-0.28.1`  
**Branch:** `feat/cmo-v2-convergence-po` (uncommitted working changes over `60f837e`)

---

## 1. Test Execution Summary

| Command | Scope | Result | Notes |
|---|---|---|---|
| `.\.venv\Scripts\python.exe -m pytest tests/functional/test_artha_integration.py -v --tb=short` | ARTHA Read-Only Integration & Write-Contract Gate (5 tests) | **5 passed in 0.96s** | Verified via `httpx.MockTransport` (`ARTHA_UNCONNECTED`, `LIVE`, `403` write block, contract-scoped write). |
| `.\.venv\Scripts\python.exe -m pytest tests/functional/test_masterdb_runtime_e2e.py -v --tb=short` | JWT RS256, 5-Pillar Validation, MASTERDB Client, Pravah Ledger, `v1.1.1` Contracts, Execution Gate, E2E Flow (5 tests) | **5 passed in 1.21s** | Verified via ephemeral 2048-bit RSA keys and `httpx.MockTransport` matching `BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service`. |
| `.\.venv\Scripts\python.exe -m pytest tests/ -q --tb=short` | Full Repository Regression Suite (unit, boundary, integration, functional, security, task3, regression) | **229 passed in 14.32s** | 0 failed, 0 skipped. |
| `docker compose config -q` | Docker Compose Schema Validation (`docker-compose.yml`) | **Exited with code 0** | Validates `cmo-api` build, environment wiring, volumes, healthcheck, and bridge network. |

---

## 2. New Coverage Added (`test_masterdb_runtime_e2e.py` & `test_artha_integration.py`)

1. **RS256 JWT & Strict Governance (`test_rs256_jwt_strict_verification_and_claim_rejection`):**
   - Verifies valid RS256 token decoding (`sub`, `roles`, `iss`, `aud`, `nbf`, `exp`) and `/api/v1/auth/whoami` claim projection.
   - Rejects mock placeholders (`mock-rs256-test-token`), expired tokens, wrong RSA signing keys, and untrusted issuers with HTTP `401`.
2. **5-Pillar CMO Campaign Data Validation (`test_five_pillar_cmo_validation_unit_and_api`):**
   - Verifies `100.0 / TRUSTED / CERTIFIED` on valid campaign rows and detects stale timestamps (`TEMPORAL_STALENESS_DETECTED`), duplicate `campaign_id` (`DUPLICATE_RECORDS_DETECTED`), empty provenance (`MISSING_MANDATORY_FIELDS`), and `clicks > impressions` (`METRIC_INTEGRITY_BOUNDARY_VIOLATION`) both in unit calls and `POST /api/v1/masterdb/validate-records`.
3. **CMO Kernel -> FastAPI -> MASTERDB E2E (`test_masterdb_end_to_end_runtime_and_pravah_trace_preservation`):**
   - Validates `GET /api/v1/masterdb/status`, `GET /api/v1/masterdb/capability`, `POST /api/v1/auth/token`, two-step `POST /api/v1/masterdb/retrieve` (with SHA-256 `content_digest_sha256` verification), `POST /api/v1/proposals/evaluate` -> `POST /api/v1/proposals/{id}/approve`, `403 EXECUTION_DISABLED` on `POST /api/v1/execution/execute`, and `PravahEvent` replay ledger sync preserving `correlation_id == trace_id`.
4. **Resilience & Failure Boundaries (`test_masterdb_timeout_tamper_and_access_denied_handling`):**
   - Verifies explicit handling of `DIGEST_MISMATCH`, `TIMEOUT`, and `ACCESS_DENIED` without fabricating synthetic records.
5. **Versioned Contract Validation & Frontend Cleanliness (`test_versioned_intelligence_contracts_v1_1_1_and_frontend_no_offline_sim`):**
   - Validates live `/api/v1/query` (`ANSWERED` and `INSUFFICIENT_EVIDENCE`) JSON responses against `intelligence_output.v1.1.1.schema.json` via `Draft202012Validator`.
   - Verifies `"OFFLINE SIMULATION FALLBACK"` and `"LOCAL SIMULATED PROTOTYPE"` are absent from `src/evidence_rag/api/static/index.html`.

---

## 3. Honest Scope Limitations

- Upstream calls to `BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service` and `BHIV-SYSTEM/bhiv-Ai-Artha` were tested offline via `httpx.MockTransport` modeled directly against inspected upstream source contracts. Live network integration requires running MASTERDB/ARTHA containers or staging URLs with valid runtime credentials.
- No live cloud deployment or container build/up was claimed or executed in this environment (`docker compose config -q` validated compose configuration only).
