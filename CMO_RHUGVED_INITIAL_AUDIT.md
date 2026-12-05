# CMO Runtime Initial Audit (`CMO_RHUGVED_INITIAL_AUDIT.md`)

**Auditor / Owner:** Rhugved (CMO Runtime & MASTERDB Integration)  
**Audit Date:** 2026-12-05  
**Target Shared Architecture:** `CMO Kernel -> FastAPI -> MASTERDB`  
**CMO Repository:** `c:\Users\A\Desktop\Bhiv_Rhugved\CMO Agent\evidence-grounded-rag` (Branch `feat/cmo-v2-convergence-po`, `HEAD` commit `60f837e`, plus local uncommitted ARTHA read-only integration from current session)  
**MASTERDB Reference Repository:** `https://github.com/BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service` (Branch `main`)

---

## 1. Repository, Branch & Baseline State

- **Active Git Branch:** `feat/cmo-v2-convergence-po` (tracked with `origin/feat/cmo-v2-convergence-po` at `60f837e`)
- **Other Branches Present:** `main`, `review/hariom-v2-from-base`
- **Recent Commits Inspected:**
  - `60f837e` — `docs(task-b): add phase 4 v1.1.1 validation log and script`
  - `448994a` — `docs(task-b): add contract v1.1.1 and phase 4 validation logs`
  - `57d72ca` — `docs(task-b): add retrieval evaluation write-up (reported results)`
  - `c71fbe4` — `docs(rhugved): finalize CMO_RUNTIME_INTEGRATION_REPORT.md and RHUGVED_HANDOVER.md for Phase 5/6 convergence`
  - `12fa5a4` — `feat(phase1): implement CMO-P1-08 char_offset, CMO-P1-13 query v1.1 alignment, CMO-P1-04 SIMULATED badges, and CMO-P1-15 CI pytest gate`
- **Test Baseline Before This Mandate:** `224 passed in 9.99s` (`219` Phase 1/Task 2/Task 3 tests + `5` ARTHA read-only integration tests on Python `3.11.9`).
- **CI Pipeline (`.github/workflows/cicd.yml`):** Runs `pytest tests/ -v --tb=short` inside `python:3.11.9-slim`, validates `docker-compose.production.template.yml`, and builds/deploys only on `main`.

---

## 2. Architecture Audit: What Exists & Is Reusable

### 2.1 CMO Kernel (`src/evidence_rag/`)
- **Reusable Without Rebuilding:**
  - `RAGPipeline` (`pipeline.py`): Deterministic ingestion, chunking (`chunking.py` with chunk-level `char_offset`), TF-IDF / vector retrieval (`retrieval.py`, `embeddings.py`), citation span verification (`evidence.py`), conflict detection (`conflict_detection.py`), confidence scoring (`confidence.py`), and corpus freshness validation (`freshness.py`).
  - `DecisionWorkflow` (`workflow.py`, `workflow_schemas.py`): Hard-stop evaluation gate (`AWAITING_APPROVAL`, `INSUFFICIENT_EVIDENCE`, `CONFLICT_DETECTED`, `INVALID_REQUEST`, `INDEX_UNAVAILABLE`), human reviewer validation (`validate_reviewer_identity`), deterministic replay, and immutable JSON persistence (`RecordStore` in `record_store.py`).
  - **Rule Compliance:** Do NOT create a separate RAG, vector store, database, or model gateway.

### 2.2 FastAPI Microservice (`src/evidence_rag/api/`)
- **Implemented Endpoints:**
  - Health/Session: `/health`, `/auth/session` (both `/` and `/api/v1`)
  - Intelligence & Governance: `/query`, `/proposals/evaluate`, `/proposals/{id}/approve`, `/proposals/{id}/reject`, `/proposals/{id}/replay`, `/proposals/{id}`, `/proposals`
  - Command Center (`SIMULATED` fixtures in `cmo_store.py`): `/dashboard/kpis`, `/dashboard/strategy-progress`, `/dashboard/campaign-portfolio`, `/dashboard/budget-summary`, `/dashboard/forecast-and-risks`, `/governance/recommendations`, `/governance/decision-queue`, `/governance/decisions/{decision_id}/sign-off`, `/governance/risks`, `/cmo/chat`
  - ARTHA Finance Read-Only Connector (`AGT-PI-04` / `cmo.artha_economics.v2`): `/artha/status`, `/artha/economics`, `/artha/resources/{resource}`, `/artha/write` (strictly `GET`-only unless explicitly contract-approved)
- **Versioned Intelligence Contracts (Rupam's Deliverables):**
  - `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json` defines `cmo.intelligence_output.v1.1.1` (16 canonical required fields + 5 optional deprecated legacy fields per Pratik's Option A decision; `schema_version` enum `["v1.1.0", "v1.1.1"]`).

### 2.3 MASTERDB Repository Capabilities (`BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service`)
Direct inspection of `main.py`, `auth/`, `api/pravah.py`, `models.py`, `models_pravah.py`, and `services/cmo_data_validation_service.py` confirms MASTERDB already owns and provides:
- **Authentication & Identity (`auth/service.py`, `auth/dependencies.py`, `POST /auth/token`):**
  - Expects signed expiring JWTs (`RS256` with `iss` in `{tantra-sarathi, masterdb, masterdb-production}` plus non-prod `{masterdb-test-fixture, masterdb-local}`; `aud` in `{masterdb, tantra-bridge, masterdb-production}`; required `sub`, `roles`, `iat`, `exp`). In non-production dev mode, `HS256` tokens via `POST /auth/token` are also supported when configured.
- **Health, Readiness & Self-Description (`GET /health`, `GET /ready`, `GET /runtime/identity`, `GET /metrics`):**
  - `/health` returns `{"status": "ok"}`; `/ready` validates `bcaes_registry`, `canonical_repository`, `persistence`, and `vajra_db`; `/runtime/identity` exposes service manifest and capabilities.
- **Governed Capability Registry (`POST /capabilities/register`, `GET /capabilities`, `GET /capabilities/{id}/contract`, `POST /access/request`, `POST /capabilities/{id}/retrieve`):**
  - Returns `AccessContract` (`request_id`, `access_token`, `authorized`, `expires_at`) and `CapabilityRetrieveResponse` (`data`, `capability`, `contract_version`, `provenance`, `request_id`, `access_metadata`, `trace_id`, `execution_id`, `content_digest_sha256`).
- **Pravah Event Bus & Replay Ledger (`api/pravah.py`, `models_pravah.py`, `POST /pravah/events`, `GET /pravah/ledger`, `GET /pravah/state/{entity_id}`):**
  - Strictly validates `PravahEvent` with `ConfigDict(extra="forbid")` (`event_type` must be a valid `PravahEventType` enum, `entity_type` must be a valid `PravahEntityType` enum, `entity_id`, `topic`, `producer`, `correlation_id`, `idempotency_key`, `payload`, `timestamp`) and requires an admin/operator Bearer token (`require_admin_operator`).
- **CMO Data Validation Engine (`services/cmo_data_validation_service.py`, `datasets/cmo/`):**
  - Defines 5-pillar CMO validation across 16 mandatory campaign fields (`REQUIRED_FIELDS`), `CAMPAIGN_ID_REGEX` (`^CMP-[0-9]{4}-[A-Z0-9]+-[0-9]{3,}$`), channels (`search`, `social`, `email`, `display`, `affiliate`, `video`), funnel invariants (`impressions >= clicks >= conversions >= 0`), ROAS consistency, duplicate detection, and 48h temporal freshness SLA.

---

## 3. Gaps & Missing Items Found

| # | Area | Current Gap / Defect | Impact |
|---|---|---|---|
| G-01 | **JWT RS256 / Auth Verification** | `src/evidence_rag/api/dependencies.py:verify_tantra_token` only checks non-empty Bearer strings and rejects two mock literals (`mock-rs256-test-token`, `test-token`) when `AUTH_STRICT_RS256=true`. `PyJWT` is not installed (`requirements.txt`), so real RS256 cryptographic signature verification, `exp`/`nbf`/`iss`/`aud`/`roles` checks, and `POST /auth/token` client negotiation with MASTERDB are missing. | Tokens cannot be cryptographically verified or propagated to MASTERDB in staging/production. |
| G-02 | **Pravah Event Schema Mismatch** | `masterdb_client.py:_sync_audit_event()` posts `{"event_type": "CMO_PROPOSAL_RECORDED", "request_id": ..., "status": ..., "department": ...}` to `POST /pravah/events` **without** Authorization header and **violates** MASTERDB's strict `PravahEvent(extra="forbid")` schema and `PravahEventType` enum. Sync errors are silently ignored. | Live MASTERDB rejects every CMO audit event with `401` or `422`. |
| G-03 | **Self-Probe Port Bug & Incomplete MASTERDB Client** | `masterdb_client.py:check_connection()` hardcodes blocking `http://127.0.0.1:8000` even when CMO runs on `:8001` and MASTERDB runs on `:8000`. It also lacks `/ready`, `/runtime/identity`, `/capabilities/{id}`, `/capabilities/{id}/contract`, `/pravah/ledger` lookups, content SHA-256 verification of retrieved datasets, and CMO-side exposure (`/masterdb/status`, `/masterdb/retrieve`, `/masterdb/validate-records`, `/masterdb/pravah/ledger`). | CMO cannot inspect, prove, or surface real MASTERDB capability retrieval or audit trail synchronization. |
| G-04 | **Rupam Contract Runtime Enforcement (`v1.1.1`)** | `KnowledgeQueryResponse` aligns cleanly with most fields, but runtime JSON schema validation against `cmo.intelligence_output.v1.1.1.schema.json` and API inspection endpoints (`/contracts/intelligence-output`, `schema_version` / contract projection checks for both `/query` and `/proposals/evaluate`) are absent. | Contract compliance is only verified via offline script instead of live runtime guarantees. |
| G-05 | **Frontend (`index.html`) Offline Mock Fallback & Unwired APIs** | `src/evidence_rag/api/static/index.html` retains lines 1240–1331 `"OFFLINE SIMULATION FALLBACK"` hardcoded caps/results and `LOCAL SIMULATED PROTOTYPE` decision recording when backend is offline, instead of failing closed (`API_UNAVAILABLE`). Moreover, `index.html` does not surface live `/health` MASTERDB connectivity, `/artha/status`, `/api/v1/dashboard/campaign-portfolio`, `/api/v1/dashboard/strategy-progress`, `/api/v1/governance/decision-queue`, or `/api/v1/cmo/chat`. | UI exhibits fallback mock behavior and leaves most FastAPI Command Center/MASTERDB/ARTHA endpoints unwired. |
| G-06 | **Execution / Campaign Publishing Guardrails** | `proposals.py` halts at `AWAITING_APPROVAL`, and ARTHA enforces read-only by default, but no centralized runtime execution-gate enforcement/endpoint explicitly blocks campaign publishing/execution triggers (`CMO_EXECUTION_ENABLED=false`) across the API layer. | Execution disablement rule needs explicit API enforcement and test evidence. |
| G-07 | **Docker & Deployment Configuration** | `docker-compose.yml` spins up a stub `python -c http.server` container (`cmo-masterdb-mock`) returning static strings instead of connecting cleanly to an external/shared MASTERDB runtime network + RS256 key configuration, and `requirements.txt` lacks `PyJWT[crypto]` and `jsonschema`. Dedicated audit, MASTERDB integration, contract, test, deployment, and handover docs are missing. | Docker stack relies on an inline mock server; deployment runbooks are incomplete. |

---

## 4. Explicitly Blocked / External Items (Honest Status)

1. **TANTRA Centralized RS256 Private Signing Key & Public Key Distribution (`AUTH_JWT_PUBLIC_KEY`):** Production TANTRA Sarathi issuer endpoint is external to this local repository. Implementation must support full RS256 verification via `AUTH_JWT_PUBLIC_KEY` / `AUTH_JWT_PUBLIC_KEY_PATH` (and verified fixture keys in tests) without committing secrets or inventing TANTRA network state.
2. **Live Shared Cloud MASTERDB & ARTHA Instances:** No verified live production `MASTERDB_URL` or `ARTHA_URL` server credentials are provisioned in this workspace. All integration behavior against MASTERDB and ARTHA contracts can be verified cleanly against ASGI / `httpx.MockTransport` or local service instances, while live cloud deployment claims remain explicitly marked `NOT DEPLOYED` without runtime proof.
3. **MDU Parakosha Registration (`CMO-P1-10`):** Remains `PROPOSED / BLOCKED` pending MDU liaison registration in `MDU_REGISTRATION_PACKAGE.md`.
4. **Live Ad Network / Financial Execution Connectors:** Disabled by architectural design (`CMO_EXECUTION_ENABLED=false`, `ARTHA_READ_ONLY=true`) unless explicitly authorized by an approved contract.

---

## 5. Incremental Implementation Plan

1. **Auth & Security Layer (`PyJWT` RS256/HS256 + `dependencies.py` + `auth.py`):** Implement verified JWT claims extraction (`ActorIdentity`), optional strict RS256 verification via `AUTH_JWT_PUBLIC_KEY`, `/auth/token` MASTERDB token negotiation, and `/execution/guard` fail-closed enforcement.
2. **MASTERDB Client & API Routes (`masterdb_client.py` + `routes/masterdb.py` + `cmo_validation.py`):** Fix self-port probe bug; implement contract-compliant `PravahEvent` publishing with Bearer token + `trace_id` propagation; verify SHA-256 `content_digest_sha256` on capability retrieval; integrate `CMODataValidationService` 5-pillar dataset validation rules reusing MASTERDB's exact schema; expose `/masterdb/status`, `/masterdb/capability`, `/masterdb/retrieve`, `/masterdb/pravah/ledger`, and `/masterdb/validate-records`.
3. **Versioned Contract Alignment (`contract_validator.py` + `routes/contracts.py`):** Load and validate against Rupam's `cmo.intelligence_output.v1.1.1.schema.json` at runtime while preserving `schema_version="v1.1.0"` backward compatibility in `/query`, and expose contract inspection/validation routes.
4. **Frontend Connection (`src/evidence_rag/api/static/index.html`):** Remove offline mock simulation fallbacks (`OFFLINE SIMULATION FALLBACK` and `LOCAL SIMULATED PROTOTYPE`); fail closed on `API_UNAVAILABLE`; wire Screen 1 & UI panels to `/api/v1/health`, `/api/v1/masterdb/status`, `/api/v1/artha/status`, `/api/v1/dashboard/campaign-portfolio`, `/api/v1/dashboard/strategy-progress`, `/api/v1/governance/decision-queue`, `/api/v1/governance/recommendations`, and `/api/v1/cmo/chat`.
5. **Testing, Docker & 5 Remaining Deliverable Docs:** Add unit, contract, security, integration, and E2E tests; update `requirements.txt`, `pyproject.toml`, `Dockerfile`, `docker-compose.yml`, `.env.example`; verify full pytest run cleanly; produce `CMO_MASTERDB_INTEGRATION.md`, `CMO_API_CONTRACTS.md`, `CMO_TEST_REPORT.md`, `CMO_DEPLOYMENT_GUIDE.md`, and `CMO_RHUGVED_IMPLEMENTATION_HANDOVER.md`.
