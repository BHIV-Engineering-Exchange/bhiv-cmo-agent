# Rhugved — Backend, Runtime & CI/CD Handover (`RHUGVED_HANDOVER.md`)

| Field | Value |
|---|---|
| **Document ID** | `EVID-CMO-RHUGVED-HANDOVER-V2` |
| **Author / Owner** | **Rhugved** (Backend, Runtime Integration & CI/CD Lead) |
| **Date** | 2026-12-04 |
| **Target Branch** | `feat/cmo-v2-convergence-po` (commits `12fa5a4`, `6136be3`, `7adf9fc`) & `main` (`ba11463`) |
| **Handoff Recipients** | **Pratik Bhuwad** (CMO PO), **Rupam Patne** (Task B), **Independent Tester**, **Parikshak** |

---

## 1. Scope Owned & Delivered

1. **Path B Stateless REST Microservice (`src/evidence_rag/api/`):**
   - Dual-mounted routes (`/` and `/api/v1/`) for `/health`, `/auth/session`, `/query`, `/proposals/*`, `/dashboard/*`, `/governance/*`, and `/cmo/chat`.
   - Mandatory hard-stop gate preserved: `POST /api/v1/proposals/evaluate` halts at `AWAITING_APPROVAL` (`approval: null`), `CONFLICT_DETECTED`, or `INSUFFICIENT_EVIDENCE` with zero outbound spend or ad-network triggers.
2. **Phase 1 Convergence Implementation (`feat/cmo-v2-convergence-po` @ `12fa5a4`, `6136be3`):**
   - **`CMO-P1-08` (`QA-014`):** Added `CharOffset` and `Citation.char_offset` (`basis: "chunk"`) in `src/evidence_rag/schemas.py` and `src/evidence_rag/evidence.py` (`find_quote_span()`, `validate_citations()`, `validate_claim_citation()`), guaranteeing `retrieved_evidence[].text[start:end] == quote`.
   - **`CMO-P1-13`:** Updated `KnowledgeQueryResponse` and `POST /api/v1/query` (`src/evidence_rag/api/schemas.py`, `routes/query.py`) to return `schema_version`, `status`, `limitations`, `evidence_ids`, `observed_facts`, `provenance`, response-level `freshness` (`FreshnessValidator`), `risks`, `unknowns`, `error`, `confidence: null` on `INSUFFICIENT_EVIDENCE` / errors, plus optional deprecated legacy fields (`query`, `answer`, `citations`, `evidence`, `timestamp`) per PO Option (A) / `cmo.intelligence_output.v1.1.1`.
   - **`CMO-P1-04`:** Added explicit `data_status: "SIMULATED"`, `simulated: true`, `simulation_notice`, and `X-CMO-Data-Status: SIMULATED` header across Command Center and Governance endpoints (`cmo_schemas.py`, `dashboard.py`, `governance.py`, `cmo_chat.py`); updated `index.html` with `SIMULATED` Command Center KPIs and `API_UNAVAILABLE` fail-closed handling (no silent mock fallbacks).
   - **`CMO-P1-15`:** Added isolated `python:3.11.9-slim` `pytest` gate in `.github/workflows/cicd.yml` (`needs: [validate, test]` before `build`; production `build`/`deploy` restricted to `main`).
3. **Production Stability & Container Fixes (`main` @ `ba11463`):**
   - Fixed self-referential `/health` probe deadlock in `src/evidence_rag/api/masterdb_client.py` via `_probe_guard` and loopback port detection.
   - Added `/app/data/governance` directory ownership and `cmo_governance` volume in `Dockerfile`, `Dockerfile.prod`, and `docker-compose.production.template.yml`.
   - Increased VM deployment health-check window to 300s and added SSH keepalive + job timeouts in `.github/workflows/cicd.yml`.

---

## 2. Reproducible Runbook (Quick Commands)

### 2.1 Run Full Isolated Pytest Suite (`CMO-P1-05`)
```powershell
cd "c:\Users\A\Desktop\Bhiv_Rhugved\CMO Agent\evidence-grounded-rag"
.\.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
```
- **Verified Baseline:** **`219 passed in 9.78s`** (Python `3.11.9`, 0 failures, 0 skipped).
- **Saved Raw Log:** [phase1_pytest_raw_output.txt](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/phase1_pytest_raw_output.txt).

### 2.2 Run Reproducible 14-Query Marketing Benchmark
```powershell
cd "c:\Users\A\Desktop\Bhiv_Rhugved\CMO Agent\evidence-grounded-rag"
.\.venv\Scripts\python.exe scripts/evaluate_cmo_marketing_reproducible.py
```
- **Observed Metrics (`6136be3`):** `mean_recall_at_4=1.0`, `mean_precision_at_4=0.5455`, `mrr=0.9394`, `status_accuracy=1.0` (`14/14`), `domain_isolation=1.0`, `citation_validity_rate=1.0`.
- *Note:* `scripts/evaluate_cmo_marketing_reproducible.py` overwrites `evaluation/results/cmo_marketing_reproducible_benchmark.json` and currently hardcodes the 14 `BENCHMARK_QUERIES` (no CLI external query-file flag yet).

### 2.3 Run Path B REST Server Locally
```powershell
cd "c:\Users\A\Desktop\Bhiv_Rhugved\CMO Agent\evidence-grounded-rag"
.\.venv\Scripts\python.exe -m uvicorn evidence_rag.api.app:app --host 127.0.0.1 --port 8001
```
- Health probe: `GET http://127.0.0.1:8001/api/v1/health`
- UI dashboard: `http://127.0.0.1:8001/`

---

## 3. Handover File Index

| Artifact | Purpose | Path |
|---|---|---|
| **Runtime Integration Report** | Phase 1 architecture, endpoints, verification & blockers | [CMO_RUNTIME_INTEGRATION_REPORT.md](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/CMO_RUNTIME_INTEGRATION_REPORT.md) |
| **Raw Pytest Output** | Verbatim 219/219 test pass log | [phase1_pytest_raw_output.txt](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/phase1_pytest_raw_output.txt) |
| **Query Answered Trace (`v1.1`)** | `quote` + `char_offset` (`basis: "chunk"`), `freshness`, `provenance` | [phase1_query_v1_1_answered.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_query_v1_1_answered.json) |
| **Query Abstention Trace (`v1.1`)** | `INSUFFICIENT_EVIDENCE`, `confidence: null`, empty `evidence_ids` | [phase1_query_v1_1_abstention.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_query_v1_1_abstention.json) |
| **Query Conflict Trace (`v1.1`)** | `CONFLICT_DETECTED`, `HIGH` `risks` list, `char_offset` | [phase1_query_v1_1_conflict.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_query_v1_1_conflict.json) |
| **Dashboard Simulated Traces** | Command Center + Governance `SIMULATED` headers & payloads | [phase1_dashboard_simulated_traces.json](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/evidence_packet/api_samples/phase1_dashboard_simulated_traces.json) |
| **Phase 1 Regression Suite** | Automated assertions for `CMO-P1-04/08/13/15` | [test_phase1_convergence_alignment.py](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/tests/regression/test_phase1_convergence_alignment.py) |
| **Prior Handover & Review Packet** | Original Path B curl test recipes & Nov 21 baseline (`EVID-CMO-RHUGVED-HANDOVER-001`, superseded by this doc) | [review_packet.md](file:///c:/Users/A/Desktop/Bhiv_Rhugved/CMO%20Agent/evidence-grounded-rag/rhugved_handover/review_packet.md) |

---

## 4. Open Items & Pending Next Steps (Post-Handover)

1. **`cmo.intelligence_output.v1.1.1` Alignment:** Once Rupam issues `v1.1.1` allowing optional deprecated legacy fields (`query`, `answer`, `citations`, `evidence`, `timestamp`), bump `KnowledgeQueryResponse.schema_version` default (`"v1.1.0"` -> `"v1.1.1"`) if required, and validate `phase1_query_v1_1_*.json` directly against the `v1.1.1` schema.
2. **External Gates (`BLOCKED`):**
   - `CMO-P1-09`: TANTRA Sarathi RS256 credentials (`BLK-001`) + persistent PostgreSQL `MASTERDB_DATABASE_URL` (`BLK-002`).
   - `CMO-P1-10`: MDU Parakosha schema registration (`BLK-004`) by Hariom Upadhyay + Pratik Bhuwad.
   - `CMO-P1-14`: Bind `reviewer_identity` / `signer_identity` to decoded TANTRA JWT claims once `CMO-P1-09` clears.
3. **UI Modularization (`CMO-P1-07`) & BIQOS Integration (`CMO-P1-11`):** Commit modular `static/css` + `static/js` refactor cleanly with `SIMULATED` badges + `API_UNAVAILABLE` handling preserved, then wire into shared BIQOS shell (`BLK-007`).
4. **Observability & Finance (`CMO-P1-12`):** Wire Bucket/InsightFlow trace export (`BLK-008`) and complete ARTHA read-only economics sign-off (`BLK-005`).
