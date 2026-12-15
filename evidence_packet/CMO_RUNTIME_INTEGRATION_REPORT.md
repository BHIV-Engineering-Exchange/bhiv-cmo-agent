# CMO Agent V2 — Runtime & Integration Report (`CMO_RUNTIME_INTEGRATION_REPORT.md`)

| Field | Value |
|---|---|
| **Document ID** | `EVID-CMO-RUNTIME-INTEGRATION-V2` |
| **Owner** | **Rhugved** (Backend, Runtime & CI/CD Lead) |
| **Date** | 2026-12-04 |
| **Branch / Baseline** | `feat/cmo-v2-convergence-po` (commits `12fa5a4`, `6136be3`, PO acceptance `7adf9fc`; `main` @ `ba11463`) |
| **Runtime Environment** | Python `3.11.9` (`.venv` & Docker `python:3.11.9-slim`), FastAPI + Uvicorn ASGI |
| **Overall Classification** | **`VERIFIED NON-PRODUCTION`** *(Command Center fixtures `SIMULATED`; Prod Auth/MDU `BLOCKED`)* |

---

## 1. Executive Summary

This report consolidates the runtime, API, container, CI/CD, and MASTERDB integration evidence for **CMO Agent V2 (Path B REST Microservice)** across the Phase 1 Convergence deliverables (`CMO-P1-01` through `CMO-P1-06`, `CMO-P1-08`, `CMO-P1-13`, `CMO-P1-15`).

- **Test Suite Verification:** **219 / 219 tests passed in 9.78s** in isolated Python `3.11.9` `.venv` ([phase1_pytest_raw_output.txt](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/phase1_pytest_raw_output.txt)).
- **CI/CD Verification:** GitHub Actions `Validate production deployment` and `Run isolated Python 3.11.9 pytest suite` (`python:3.11.9-slim` container with `numpy==1.26.4`) passed on `6136be3` and `b734304`; `main` production deployment health-probe deadlock was resolved in `ba11463`.
- **Governance Hard Stop:** All campaign proposal evaluations halt strictly at `AWAITING_APPROVAL` (`approval: null`), `CONFLICT_DETECTED`, or `INSUFFICIENT_EVIDENCE` with zero autonomous external execution or ad spend (`Workflow Executor` remains `BLOCKED`).

---

## 2. Architecture & Runtime Endpoints (`src/evidence_rag/api/`)

All routers are mounted under both root `/` and canonical `/api/v1/` in `src/evidence_rag/api/app.py`:

| Endpoint Group | Routes | Auth Gate (`verify_tantra_token`) | Runtime Classification |
|---|---|---|---|
| **Health & Auth Session** | `GET /api/v1/health`, `GET /api/v1/auth/session` | Public probe / Dev session negotiation | `VERIFIED NON-PRODUCTION` |
| **Knowledge QA (v1.1 / v1.1.1)** | `POST /api/v1/query` | Required (`Bearer`) | `VERIFIED NON-PRODUCTION` |
| **Proposal Governance** | `POST /api/v1/proposals/evaluate`, `/approve`, `/reject`, `/replay`, `GET /proposals` | Required (`Bearer`) | `VERIFIED NON-PRODUCTION` |
| **Executive Command Center** | `GET /api/v1/dashboard/kpis`, `/strategy-progress` (`/strategy/okrs`), `/campaign-portfolio` (`/campaigns`), `/budget-summary` (`/budget/summary`), `/forecast-and-risks` (`/analytics/forecast`) | Required (`Bearer`) | `SIMULATED` *(explicitly badged)* |
| **5-Gate Governance Queue** | `GET /api/v1/governance/recommendations`, `/decision-queue`, `/risks`, `POST /api/v1/governance/decisions/{decision_id}/sign-off` | Required (`Bearer`) | `SIMULATED` *(disk-persisted queue)* |
| **Omni-Search Chat** | `POST /api/v1/cmo/chat` | Required (`Bearer`) | `SIMULATED` *(metrics)* / `VERIFIED NON-PRODUCTION` *(policy RAG)* |

---

## 3. Phase 1 Convergence Runtime Changes

### 3.1 `CMO-P1-08` (`QA-014`): Exact `quote` & `char_offset` (`basis: "chunk"`)
- **Files:** `src/evidence_rag/schemas.py` (`CharOffset`, `Citation.char_offset`), `src/evidence_rag/evidence.py` (`CitationValidator`).
- **Behavior:** Locked per `POD-08` (`basis: "chunk"`). Both `CitationValidator.validate_citations()` (`/api/v1/query`) and `CitationValidator.validate_claim_citation()` (`DecisionWorkflow`) compute exact 0-indexed character spans `{start, end, basis: "chunk"}` directly against `retrieved_evidence[].text` (`rc.chunk.text`), with whitespace-tolerant fallback ensuring `chunk_text[start:end] == quote`.
- **Evidence:** [phase1_query_v1_1_answered.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_query_v1_1_answered.json).

### 3.2 `CMO-P1-13`: `/api/v1/query` Output Contract Alignment & Freshness
- **Files:** `src/evidence_rag/api/schemas.py` (`KnowledgeQueryResponse`, `to_v1_1_dict()`), `src/evidence_rag/api/routes/query.py`.
- **Behavior:**
  - Exposes `schema_version` (`"v1.1.0"`), `status`, `evidence_ids`, `observed_facts`, `retrieved_evidence`, `provenance` (manifest + SHA-256 `content_hash`), response-level `freshness` (via `DecisionWorkflow.check_corpus_freshness()` / `FreshnessValidator`), `risks` list (`RiskItem`), `limitations`, `unknowns`, and `error`.
  - Preserves optional legacy fields (`query`, `answer`, `citations`, `evidence`, `timestamp`) per PO Option (A) / `cmo.intelligence_output.v1.1.1` decision so existing UI and tests stay backward-compatible.
  - Enforces `confidence: null`, empty `evidence_ids`, and empty `retrieved_evidence` on `INSUFFICIENT_EVIDENCE` abstentions and `INVALID_INPUT` / `ERROR` states.
- **Evidence:** [phase1_query_v1_1_abstention.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_query_v1_1_abstention.json), [phase1_query_v1_1_conflict.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_query_v1_1_conflict.json).

### 3.3 `CMO-P1-04`: Truthful `SIMULATED` Badging & Fail-Closed UI
- **Files:** `src/evidence_rag/api/cmo_schemas.py`, `src/evidence_rag/api/routes/dashboard.py`, `governance.py`, `cmo_chat.py`, `src/evidence_rag/api/static/index.html`.
- **Behavior:**
  - All `cmo_store.py`-backed Command Center and Governance endpoints include `data_status: "SIMULATED"`, `simulated: true`, `simulation_notice`, and HTTP header `X-CMO-Data-Status: SIMULATED`.
  - `POST /api/v1/cmo/chat` dynamically marks `data_status="SIMULATED"` (`simulated: true`) when fixture metrics are used and `data_status="VERIFIED NON-PRODUCTION"` (`simulated: false`) on corpus-only policy queries.
  - `index.html` renders the Executive Command Center snapshot with `SIMULATED` badges, surfaces `API_UNAVAILABLE` on backend/network failure (no silent offline fallback metrics), and renders `status`, `confidence` (`null`-safe), `freshness`, `quote`, and `char_offset`.
- **Evidence:** [phase1_dashboard_simulated_traces.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_dashboard_simulated_traces.json).

---

## 4. MASTERDB Integration, Containerization & CI/CD

### 4.1 MASTERDB Adapter (`src/evidence_rag/api/masterdb_client.py`)
- Implements `MasterDBPersistenceAdapter(RecordStore)` targeting `cap-cmo-marketing-intelligence` (`POST /access/request` -> `POST /capabilities/{id}/retrieve`, audit events to `/pravah/events`).
- **Deadlock Prevention (Commit `ba11463`):** Added thread-local recursion guard (`_probe_guard`) and loopback port detection in `check_connection()` so `/health` never issues blocking self-referential HTTP requests when `MASTERDB_URL` points to the container's own host/port; degrades deterministically to `LOCAL_STORE_FALLBACK`.

### 4.2 Docker & CI/CD Pipeline (`.github/workflows/cicd.yml`, `Dockerfile`, `docker-compose.production.template.yml`)
- **Non-Root Image:** Python `3.11-slim`, pinned `numpy==1.26.4`, non-root user `cmo:cmo` (UID `10001`), writable `/app/data/workflow_records`, `/app/data/governance`, and `/app/logs`.
- **CI Test Gate (`CMO-P1-15`):** `test` job executes `python -m pytest tests/ -v --tb=short` inside `python:3.11.9-slim`; `build` requires `needs: [validate, test]` and `github.event_name != 'pull_request' && github.ref == 'refs/heads/main'`.
- **VM Deployment Reliability (`ba11463`):** Extended deployment health-check window to 300s (30 × 10s), added SSH keepalives, and enforced job timeouts (`15m` deploy, `10m` rollback).

---

## 5. Verification Matrix & Benchmark Summary

| Verification Run | Scope / Command | Outcome | Evidence Artifact |
|---|---|---|---|
| **Full Pytest Suite (`.venv` Python 3.11.9)** | `.\.venv\Scripts\python.exe -m pytest tests/ -v --tb=short` | **219 passed in 9.78s** (0 failed, 0 skipped) | [phase1_pytest_raw_output.txt](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/phase1_pytest_raw_output.txt) |
| **Phase 1 Convergence Tests** | `tests/regression/test_phase1_convergence_alignment.py` | **7 / 7 passed** (`CMO-P1-04/08/13/15`) | [phase1_pytest_raw_output.txt](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/phase1_pytest_raw_output.txt) |
| **Command Center & 5-Gate Tests** | `tests/functional/test_cmo_executive_command_center.py` | **16 / 16 passed** | [phase1_pytest_raw_output.txt](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/phase1_pytest_raw_output.txt) |
| **Reproducible 14Q Benchmark (`6136be3`)** | `.\.venv\Scripts\python.exe scripts/evaluate_cmo_marketing_reproducible.py` | `Recall@4=1.0`, `Precision@4=0.5455`, `MRR=0.9394`, `Status=1.0 (14/14)`, `DomainIso=1.0`, `CitationValid=1.0` | `scripts/evaluate_cmo_marketing_reproducible.py` |
| **GitHub Actions CI (`6136be3`)** | `Validate production deployment` + `Run isolated Python 3.11.9 pytest suite` | **`success`** on both `push` and `pull_request` | `.github/workflows/cicd.yml` |

---

## 6. Remaining Blockers & Non-Goals (Honest Disclosure)

| ID | Status | Owner | Exact Unblock Requirement |
|---|---|---|---|
| **`CMO-P1-09` (`BLK-001` / `BLK-002`)** | `BLOCKED` | Kavy / Platform Security / Render | Issue TANTRA Sarathi RS256 Bearer token for `CMO_AGENT` and configure persistent `MASTERDB_DATABASE_URL` (PostgreSQL). |
| **`CMO-P1-10` (`BLK-004`)** | `BLOCKED` | Hariom Upadhyay / Pratik Bhuwad / MDU | Submit `MDU_REGISTRATION_PACKAGE.md` (`cmo.intelligence_output.v1.1.1`) & `cmo_provenance_metadata.schema.json` to MDU Parakosha for canonical lineage IDs. |
| **`CMO-P1-14` (`QA-015`)** | `BLOCKED` | Rhugved | Cross-check `reviewer_identity` / `signer_identity` against decoded TANTRA JWT `sub`/`role` claims once `CMO-P1-09` unblocks. |
| **`CMO-P1-07`** | `SIMULATED` | Pratik Bhuwad / Rhugved | Commit modular `static/css` + `static/js` UI refactor after Phase 4 acceptance. |
| **Workflow Executor** | `BLOCKED` *(Intentional)* | Executive Governance / GC SHAKTI | Zero live ad-publishing, email, or PO execution permissions granted in Phase 1. |

> **Non-Self-Verification Notice:** In compliance with CMO governance rules, neither Rhugved nor Pratik Bhuwad self-certifies production acceptance. Final verification belongs to **Independent Tester** and **Parikshak**.
