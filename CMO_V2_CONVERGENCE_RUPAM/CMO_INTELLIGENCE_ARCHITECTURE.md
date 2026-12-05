Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 5f23a05 (code unchanged since ba11463; later commits add documents only). Tests not run. Status: PROPOSED draft.

# CMO Intelligence Architecture (`CMO_INTELLIGENCE_ARCHITECTURE.md`)

---

## 1. Purpose and Scope

This document consolidates the audited intelligence architecture, reuse decisions, output contract (`v1.1.0`), operating loop mapping, domain coverage, evaluation status, and risks for **CMO Agent V2** on canonical **Path B** (`CMO Kernel -> FastAPI -> MASTERDB`).

**What this document does NOT claim:**
- **No tests were run** in this audit (`199` test functions exist in `tests/`, runtime pass/fail at `ba11463` / `5f23a05` is `UNKNOWN`).
- **No live MASTERDB** production integration (`BLOCKED` on TANTRA RS256 token and Render `MASTERDB_DATABASE_URL`).
- **No production deployment** (`bhiv-cmo-agent-k8s/` added in `9ddbfef` is `PROPOSED` configuration only; no deployment evidence was seen).
- **No MDU schema registration** (status BLOCKED: the request in evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md has not been registered).

---

## 2. Current Path: `CMO Kernel -> FastAPI -> MASTERDB`

| Link | What Exists | File Path(s) | Evidence | Status |
|---|---|---|---|---|
| **1. CMO Kernel** | Deterministic ingestion, cleaning, boundary chunking, 512-dim HybridTfidf embeddings, cosine retrieval, sufficiency guard, conflict detection, citation validation, freshness check, and `DecisionWorkflow` hard stop (`AWAITING_APPROVAL`). | `src/evidence_rag/pipeline.py`, `src/evidence_rag/retrieval.py`, `src/evidence_rag/conflict_detection.py`, `src/evidence_rag/evidence.py`, `src/evidence_rag/freshness.py`, `src/evidence_rag/workflow.py` | Code and test suites exist on disk; CLI entry point in `src/evidence_rag/cli.py`. | `VERIFIED NON-PRODUCTION` |
| **2. FastAPI Microservice** | Stateless REST wrapper exposing `/health`, `/query`, `/proposals/*`, `/auth/session`, `/dashboard/*`, `/governance/*`, `/cmo/chat`, and static UI. | `src/evidence_rag/api/app.py`, `src/evidence_rag/api/routes/*.py`, `src/evidence_rag/api/dependencies.py` | Route handlers and API tests (`tests/functional/test_api_endpoints.py`) exist on disk. | `VERIFIED NON-PRODUCTION` |
| **3. MASTERDB Persistence Adapter (Local)** | `MasterDBPersistenceAdapter` inherits from `RecordStore` and connects via `httpx`. **Silent fallback:** if `MASTERDB_URL` is unreachable or points to `127.0.0.1:8000` / `localhost:8000` / `api_port`, it silently falls back to local `data/workflow_records/records.json` (`LOCAL_STORE_FALLBACK`). | `src/evidence_rag/api/masterdb_client.py` (L21–66), `src/evidence_rag/record_store.py` (L28) | Local fallback verified by code inspection; local mock container defined in `docker-compose.yml` (L34–40). | `VERIFIED NON-PRODUCTION` |
| **4. Live Production MASTERDB** | Protected endpoints on Render (`https://bhiv-masterdb-ingestion-certification.onrender.com`) fail closed (`401 DENY:MISSING_IDENTITY`). Owner: `Kavy / Platform Security` (`CMO-P1-09`). | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` (L47), `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv` (L13) | Blocked on TANTRA Sarathi RS256 token (`BLK-001`) and persistent `MASTERDB_DATABASE_URL` (`BLK-002`). | `BLOCKED` |

---

## 3. Reuse Decisions

Derived from `CMO_V2_CONVERGENCE_RUPAM/CMO_CAPABILITY_REUSE_MATRIX.csv`:

| Component | Decision | Evidence File | Owner |
|---|---|---|---|
| Document Ingestion | `reuse as-is` | `src/evidence_rag/ingestion.py`, `tests/integration/test_ingestion.py` | Rupam Patne (original) / Pratik Bhuwad (PO) |
| Text Cleaning | `reuse as-is` | `src/evidence_rag/cleaning.py`, `tests/unit/test_cleaning.py` | Rupam Patne (original) / Pratik Bhuwad (PO) |
| Boundary-Aware Chunking | `reuse as-is` | `src/evidence_rag/chunking.py`, `tests/unit/test_chunking.py` | Rupam Patne (original) / Pratik Bhuwad (PO) |
| TF-IDF Embeddings | `adapter needed` | `src/evidence_rag/embeddings.py` (L94–99 `pickle` usage), `tests/unit/test_embeddings.py` | Rupam Patne (original) / Rhugved (Backend) |
| Vector Indexing | `reuse as-is` | `src/evidence_rag/indexing.py`, `tests/integration/test_indexing.py` | Rupam Patne (original) |
| Semantic Retrieval & Sufficiency Check | `reuse as-is` | `src/evidence_rag/retrieval.py`, `tests/integration/test_retrieval.py`, `tests/regression/test_ac2_semantic_grounding.py` | Rupam Patne / Hariom Upadhyay |
| Conflict Detection | `reuse as-is` | `src/evidence_rag/conflict_detection.py`, `tests/functional/test_conflict_detection.py` | Rupam Patne |
| Citation Validation | `reuse as-is` | `src/evidence_rag/evidence.py`, `tests/functional/test_citation_validation.py` | Rupam Patne / Hariom Upadhyay |
| Confidence Scoring | `reuse as-is` | `src/evidence_rag/confidence.py`, `tests/unit/test_confidence.py` | Rupam Patne |
| Freshness Validation | `reuse as-is` | `src/evidence_rag/freshness.py`, `tests/unit/test_freshness_validation.py` | Hariom Upadhyay / Pratik Bhuwad |
| Decision Workflow & Hard Stop | `reuse as-is` | `src/evidence_rag/workflow.py`, `src/evidence_rag/workflow_schemas.py`, `tests/task3/test_task3_approval_integrity.py` | Pratik Bhuwad / Rhugved |
| Flat-File Record Store | `adapter needed` | `src/evidence_rag/record_store.py`, `tests/task3/test_task3_replay.py` | Rhugved |
| CLI Entry Points | `reuse as-is` | `src/evidence_rag/cli.py`, `tests/functional/test_workflow_cli_separation.py` | Rupam Patne / Rhugved |
| Path B FastAPI Microservice | `adapter needed` | `src/evidence_rag/api/app.py`, `src/evidence_rag/api/routes/`, `tests/functional/test_api_endpoints.py` | Rhugved / Pratik Bhuwad |
| Knowledge QA Endpoint (`POST /query`) | `adapter needed` | `src/evidence_rag/api/routes/query.py`, `src/evidence_rag/api/schemas.py` | Rhugved / Pratik Bhuwad |
| Proposal Approval & Reviewer Auth | `adapter needed` | `src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/dependencies.py` | Rhugved / Platform Security |
| MASTERDB Persistence Adapter | `blocked` | `src/evidence_rag/api/masterdb_client.py` | Kavy / Rhugved |
| TANTRA RS256 / VAJRA Auth | `blocked` | `src/evidence_rag/api/dependencies.py`, `src/evidence_rag/api/routes/auth.py` | Platform Security (TANTRA/VAJRA) / Kavy |
| Executive Command Center & 5-Gate Store | `gap` | `src/evidence_rag/api/cmo_store.py`, `tests/functional/test_cmo_executive_command_center.py` | Rhugved / Pratik Bhuwad |
| Docker Containerization | `unknown` | `Dockerfile`, `Dockerfile.prod`, `docker-compose.yml` | Rhugved / Alay Patel |
| 30 Non-Kernel Capabilities (Registry) | `gap` | `CMO_V2_EOD_CONVERGENCE/06_AGENT_ARCHITECTURE/AGENT_CAPABILITY_REGISTRY.md` | Pratik Bhuwad (PO) |
| MDU Schema Registration | `blocked` | `docs/proposals/cmo_provenance_metadata.schema.json` | MDU Schema Authority / Hariom Upadhyay |
| ARTHA Read-Only Economics | `gap` | `PRATIK_BHUWAD_PO_DELIVERABLE_V2.md` (`cmo.artha_economics.v2`) | ARTHA Finance Team / Pratik Bhuwad |
| Workflow Executor / Live Publishing | `blocked` | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` | Workflow Executor Owner / GC SHAKTI |

---

## 4. Intelligence Output Contract (`v1.1.0`)

- **Contract Status:** `PROPOSED` (`CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/intelligence_output.v1.1.schema.json`).
- **MDU Registration:** BLOCKED (not registered, see CMO-P1-10 and evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md).
- **Naming Note:** `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv` calls this contract `"cmo.market_intelligence.v2 (v1.1)"`, whereas the schema `$id` uses `cmo.intelligence_output.v1.1`. The canonical name is to be confirmed with Pratik (`CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md`).

### Relationship to Existing Schemas
- **`RAGResponse`** (`src/evidence_rag/schemas.py` L86–99) provides `status`, `evidence`, `source_document_ids`, `source_chunk_ids`, `citations`, `confidence`, and `limitations`.
- **`KnowledgeQueryResponse`** (`src/evidence_rag/api/schemas.py` L31–39) provides `query`, `answer`, `confidence`, `citations`, `evidence`, `trace_id`, `timestamp`.
- **`WorkflowRecord` & `RecommendationReport`** (`src/evidence_rag/workflow_schemas.py` L46–97) provide `verified_facts`, `inferences`, `assumptions`, `unknowns`, `summary`, and `recommended_action`.
- **`FreshnessResult`** (`src/evidence_rag/freshness.py` L18–36) provides `FreshnessStatus` and 48-hour SLA diagnostics.
- **`RiskItem`** (`src/evidence_rag/api/cmo_schemas.py` L84–88) provides `{id, risk, severity}` (`HIGH`, `MEDIUM`, `LOW`) for `risks[]`.
- **`cmo_provenance_metadata.schema.json`** (`docs/proposals/cmo_provenance_metadata.schema.json`) provides provenance fields (`owner`, `rights`, `access_classification`, `provenance_ref`, `content_hash`).

### Gaps Against Current `/query` Response
1. **`status` and `limitations` dropped (`GAP-01` -> `CMO-P1-13`):** `POST /query` (`src/evidence_rag/api/routes/query.py` L38–45) discards `RAGResponse.status` and `RAGResponse.limitations`.
2. **`confidence` on abstention (`GAP-01` -> `CMO-P1-13`):** `RAGPipeline.query()` (`src/evidence_rag/pipeline.py` L184) returns `confidence=0.0` on `INSUFFICIENT_EVIDENCE`, whereas `v1.1.0` requires `confidence: null` on `INSUFFICIENT_EVIDENCE` and `ERROR`.
3. **Citation `quote` is `null` (`GAP-18` / `QA-014` -> `CMO-P1-08`):** `CitationValidator.extract_citations()` (`src/evidence_rag/evidence.py` L35–41) builds `Citation` without `quote` or `char_offset`.
4. **No `freshness` on `/query` (`GAP-15` -> `CMO-P1-08` / `CMO-P1-13`):** `RAGPipeline.query()` does not call `FreshnessValidator` (only `DecisionWorkflow.evaluate_proposal()` in `src/evidence_rag/workflow.py` L230 does).
5. **Freshness Shape Difference with MDU Request:** As documented in `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/MDU_REGISTRATION_PACKAGE.md`, `v1.1.0` uses a response-level `freshness` summary matching `FreshnessResult` (`src/evidence_rag/freshness.py`), whereas `docs/proposals/cmo_provenance_metadata.schema.json` uses per-document `{sla_hours, sla_status, freshness_state}`.

---

## 5. Operating Loop Map

Aligned to `CMO_V2_CONVERGENCE_PO/CMO_PRODUCT_OPERATING_SPEC.md` (L22–36) and `CMO_V2_CONVERGENCE_PO/CMO_AUTHORITY_AND_APPROVAL_MATRIX.md` (L13–46). **No step has autonomous real-world execution permission; CMO plans and recommends, real-world execution goes only through `Workflow Executor` (`BLOCKED`), and approval stays human.**

| Step | Supporting Intelligence Capability | Trigger | Input | Output | Dependency | Escalation | Status |
|---|---|---|---|---|---|---|---|
| **1. SENSE** | `AGT-MI-01` Market Researcher, `AGT-MI-06` Source-Freshness Monitor (`freshness.py`) | Morning open, `/dashboard/*`, or `/proposals/evaluate` | Certified corpus (`data/manifest.json`, `data/marketing_corpus/manifest.json`), MASTERDB | Freshness report, retrieved chunks | Local index (`VERIFIED NON-PRODUCTION`); Prod MASTERDB (`BLOCKED`); ARTHA (`PROPOSED`) | Stale >48h triggers `CORPUS_FRESHNESS_WARNING` to human reviewer | `VERIFIED NON-PRODUCTION` |
| **2. DIAGNOSE** | `AGT-EQ-04` Contradiction Detector (`conflict_detection.py`), `AGT-EQ-06` Abstention (`retrieval.py`), `AGT-GR-01` Policy Checker (`workflow.py`) | Proposal evaluation or query | `WorkflowRequest`, retrieved chunks, `DOC-MKT-002` caps | Cap variances, `CONFLICT_DETECTED`, or `INSUFFICIENT_EVIDENCE` | `src/evidence_rag/` kernel | Policy conflict or Linear TV abstention halts recommendation | `VERIFIED NON-PRODUCTION` |
| **3. SET DIRECTION** | Strategy & OKRs (`cmo_store.py` `get_strategy_progress`) | Quarterly review or TMS update | TMS direction, OKR fixtures | Strategy progress / OKR change draft | TMS / GC SHAKTI (`PROPOSED`) | `STRATEGY_GATE` (Founder / CXO + TMS) | `SIMULATED` |
| **4. PLAN** | `AGT-CP-01` Campaign Strategist (`workflow.py`), `AGT-CP-02` Channel Planner | `POST /api/v1/proposals/evaluate` | `ProposalEvaluateRequest` | `WorkflowRecord` (`observed_facts`, `inferences`, `assumptions`, `unknowns`, `recommendation`) | `src/evidence_rag/` kernel + `MasterDBPersistenceAdapter` | Halts at `AWAITING_APPROVAL` (`approval: null`) | `VERIFIED NON-PRODUCTION` |
| **5. COORDINATE** | Team & Agency Ops (`cmo_store.py` `get_forecast_and_risks`), `AGT-CP-05` Calendar Planner | Weekly review or capacity check | `TeamCapacity` fixtures | Capacity utilization (`%`), milestone draft | `cmo_store.py` (fixtures); vendor workflow (`PROPOSED`) | `VENDOR_CONTRACT_GATE` | `SIMULATED` |
| **6. GOVERN** | `AGT-GR-02` Approval Monitor (`proposals.py`, `governance.py`), 5-Gate Queue | `AWAITING_APPROVAL` or `decision_queue.json` item | `ProposalApprovalRequest` / `GateSignOffRequest` | `APPROVED` or `REJECTED` immutable audit entry | `record_store.py`, `decision_queue.json`, TANTRA JWT (`BLOCKED` in prod) | Rejects blank/`Prof_Evaluator` (`422`) and duplicate decisions (`409`) | `VERIFIED NON-PRODUCTION` |
| **7. EXECUTE (AUTHORISED)** | External `Workflow Executor` | Human / GC SHAKTI `APPROVED` payload | Signed approval record | Real-world campaign activation | `Workflow Executor` (intentionally disabled) | Blocked in Phase 1; zero outbound calls | `BLOCKED` |
| **8. MEASURE** | `AGT-PI-01` KPI Analyst, `AGT-PI-02` Outcome Evaluator (`cmo.campaign_outcome.v2`) | Post-campaign review | Certified outcome dataset | Outcome metrics (`null` on missing) | `cmo.campaign_outcome.v2` (`PROPOSED`), MASTERDB | Non-causality caveat; missing metrics marked `UNKNOWN` | `PROPOSED` |
| **9. LEARN** | `AGT-PI-06` Telemetry & Replay (`record_store.py`, `proposals.py` `/replay`) | Every state transition / replay | `WorkflowRecord` + `trace_id` | Deterministic replay & audit log | Local `records.json` (`VERIFIED NON-PRODUCTION`); Bucket/InsightFlow (`PROPOSED`) | Alert ops on export failure | `PROPOSED` |
| **10. REFORECAST** | `AGT-CP-06` Budget Scenario Analyst, Forecast (`cmo_store.py`) | Month-end or variance alert | Monthly forecast fixtures, ARTHA read-only (`PROPOSED`) | Updated pipeline/ROI projections | `cmo_store.py` (fixtures); ARTHA (`PROPOSED`) | `BUDGET_GATE` for reallocations | `SIMULATED` |

---

## 6. Domain Coverage Summary (10-to-13 Mapping)

Mapped from `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_DOMAIN_COVERAGE.md` to `CMO_V2_CONVERGENCE_PO/CMO_DOMAIN_RESPONSIBILITY_MAP.md` (file header v2.0.0; referred to as v2.0.1 in convergence prompt):

| Rupam Intelligence Domain | Pratik CMO Domain(s) | Corpus Docs (`manifest.json` / `marketing_corpus/manifest.json`) | Status |
|---|---|---|---|
| 1. **Market** | Domain 3 (Market Intelligence) | `DOC-MKT-001`, `DOC-MKT-003`, `DOC-021`, `DOC-022` | `VERIFIED NON-PRODUCTION` |
| 2. **Customer** | Domains 3 & 7 (Customer Intelligence & Lifecycle) | None (no corpus docs) | `SIMULATED` |
| 3. **Competitor** | Domain 3 (Market Intelligence) | None (no corpus docs) | `PROPOSED` |
| 4. **Brand** | Domain 4 (Brand & Positioning) | `DOC-MKT-004` (compliance/brand safety only) | `VERIFIED NON-PRODUCTION` |
| 5. **Product** | Domain 5 (Product Marketing & GTM Launch) | None (no corpus docs) | `PROPOSED` |
| 6. **GTM** | Domain 5 (Product Marketing & GTM Launch) | None (no corpus docs) | `PROPOSED` |
| 7. **Growth / Demand** | Domain 6 (Growth & Demand Pipeline) | `DOC-021`, `DOC-023`, `DOC-MKT-001` | `VERIFIED NON-PRODUCTION` |
| 8. **Channel** | Domain 8 (Campaign Portfolio & Calendar) | `DOC-MKT-002`–`004`, `DOC-022`–`026` | `VERIFIED NON-PRODUCTION` |
| 9. **Reputation** | Domains 4 & 13 (Brand & Risks/Compliance) | None (no corpus docs) | `UNKNOWN` |
| 10. **Opportunity / Threat** | Domains 1 & 13 (Command Center & Risk Watchlist) | None (no corpus docs; hardcoded `RiskItem` strings in `cmo_store.py`) | `SIMULATED` |

*(Pratik's remaining 3 PO domains — Domain 1 Executive Command Center `SIMULATED`, Domain 10 Team & Agency Ops `SIMULATED`, and Domain 13 Governance/5-Gate `VERIFIED NON-PRODUCTION` — are operational/UX/governance layers.)*

---

## 7. Failure and Abstention Behavior

| Status | What the Code Does Today | What `v1.1.0` Contract Requires |
|---|---|---|
| **`INSUFFICIENT_EVIDENCE`** | `pipeline.py` (L177–185) & `workflow.py` (L265–291) abstain on low similarity (`< 0.20`), `< 28%` term coverage (`retrieval.py` L181–199), or Linear TV (`DEFECT-SEMANTIC-001`). However, `pipeline.py` sets `confidence=0.0`, and `POST /query` (`query.py` L38–45) drops `status` and `limitations` and returns HTTP 200. | Empty `evidence_ids`, `observed_facts: []`, `retrieved_evidence: []`, `confidence: null`, `recommendation: null`, and non-empty `unknowns[]` (`CMO-P1-13`). |
| **`ERROR`** | `query.py` (L46–48) catches exceptions and raises `HTTPException(500)`. `pipeline.py` returns `INDEX_UNAVAILABLE` / `GENERATION_UNAVAILABLE`. | `status: "ERROR"`, `confidence: null`, `recommendation: null`, and non-null `error: {error_code, detail}`. |
| **`CONFLICT_DETECTED`** | `conflict_detection.py` flags `DOC-009/020`, `DOC-024/025`, and `DOC-MKT-002/004`. `workflow.py` halts at `CONFLICT_DETECTED`; `POST /query` drops `status`. | `status: "CONFLICT_DETECTED"` surfaced explicitly in output envelope without silently choosing one side. |
| **`INVALID_INPUT`** | `pipeline.py` returns `ResponseStatus.INVALID_INPUT`; FastAPI Pydantic validation returns HTTP `422` (`ProposalEvaluateRequest`). | `status: "INVALID_INPUT"` with structured `error` (`{error_code, detail}`). |

---

## 8. Evaluation

- **What exists:**
  - `evaluation/questions.jsonl` (`25` queries `Q01`–`Q25` covering `DOC-001`–`DOC-020` technical docs only; `evaluation/README.md` still documents `22` queries).
  - `scripts/evaluate_cmo_marketing_reproducible.py` (`14` hardcoded `MKT-R01`–`MKT-R14` queries; writes/overwrites `evaluation/results/cmo_marketing_reproducible_benchmark.json`).
  - `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv` (`12` `PROPOSED` queries: `10` abstention queries for the `5` gap domains + `2` domain-isolation queries; not yet run).
- **What is `UNKNOWN`:** Actual runtime test/benchmark scores at `ba11463` / `5f23a05` (no tests or benchmarks were executed in this audit).
- **Who runs it:** `Rhugved` owns reproducing the full pytest suite in isolated Python `3.11.9` / Docker (`CMO-P1-05` in `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`).

---

## 9. Risks and Limits (from `CMO_GAPS_AND_RISKS_REGISTER.md`)

- **`GAP-03` (High):** `src/evidence_rag/embeddings.py` (L94–99) uses `pickle.dump` / `pickle.load` for `embedding_model.pkl` (arbitrary code execution risk if untrusted).
- **`GAP-04` (High):** `src/evidence_rag/record_store.py` (L28) writes to local `records.json`; `MasterDBPersistenceAdapter` (`src/evidence_rag/api/masterdb_client.py` L39–66) silently falls back to local `records.json` when `MASTERDB_URL` is `localhost` or unreachable.
- **`GAP-11` (Medium):** `src/evidence_rag/api/app.py` (L52–58) sets `allow_origins=["*"]` with `allow_credentials=True`.
- **`GAP-02` (High — `CMO-P1-14`):** `approve_proposal` / `reject_proposal` (`src/evidence_rag/api/routes/proposals.py` L64–175) take `reviewer_identity` from the request body and do not verify it against `token` from `verify_tantra_token` (`src/evidence_rag/api/dependencies.py` L36–77).
- **`GAP-09` (Medium — `CMO-P1-15`):** `.github/workflows/cicd.yml` has no `pytest` execution step.
- **`GAP-14` (Medium):** Unexplained historical test-count differences across docs (`116`, `126`, `130`, `132`, `136`, `154`, vs. `199` test functions across `35` files on disk at `ba11463`; runtime status `UNKNOWN`).
- **`GAP-16` (Medium):** `scripts/evaluate_cmo_marketing_reproducible.py` (L21–36, L121–122) hardcodes the 14 `MKT-R` queries and overwrites `evaluation/results/cmo_marketing_reproducible_benchmark.json`.

---

## 10. Blocked Dependencies and Owners

Sources: `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv` and `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md`:

| Dependency | Blocker | Named Owner (from Repo Files) | Status |
|---|---|---|---|
| **MASTERDB (Production Render)** | Missing `MASTERDB_DATABASE_URL` (`BLK-002`) & TANTRA token (`BLK-001`) | `Kavy / Platform Security` (`CMO-P1-09`) | `BLOCKED` |
| **TANTRA / VAJRA Token** | Production RS256 JWKS / token for `CMO_AGENT` not provisioned (`BLK-001`) | `Kavy / Platform Security` (`CMO-P1-09`) | `BLOCKED` |
| **MDU Parakosha** | 5 CMO v2 contracts + `cmo_provenance_metadata.schema.json` + `v1.1` not registered (`BLK-004`) | `Hariom / Pratik / MDU` (`CMO-P1-10`) | `BLOCKED` |
| **ARTHA** | Read-only `cmo.artha_economics.v2` contract review pending (`BLK-005`) | `Rhugved / Pratik` (`CMO-P1-12`) & `ARTHA Finance Team` | `PROPOSED` |
| **Bucket / InsightFlow** | Live `trace_id` streaming exporter not wired (`BLK-008`) | `Rhugved / Pratik` (`CMO-P1-12`) | `PROPOSED` |
| **Workflow Executor** | Intentionally disconnected; zero real-world execution permissions granted | `Workflow Executor Owner / GC SHAKTI / Pratik Bhuwad` | `BLOCKED` |

---

## 11. Non-Goals

Per `CMO_V2_EOD_CONVERGENCE/00_EXECUTIVE_SUMMARY.md` and `CMO_V2_CONVERGENCE_PO/CMO_DOMAIN_RESPONSIBILITY_MAP.md`:
- **No** parallel RAG store, vector database, model gateway, identity system, or shadow financial database.
- **No** unregistered schema minted without MDU Parakosha authority.
- **No** autonomous ad publishing, campaign activation, or financial ledger writes.
- **Neural retrieval option:** Neural/dense retrieval is **not** decided in this document; it is listed solely as a future option for **Rhugved** and **Pratik** to decide (`to be confirmed`).

---

## 12. Evidence Index

- **Section 1:** `bhiv-cmo-agent-k8s/`, `evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md`
- **Section 2:** `src/evidence_rag/pipeline.py`, `src/evidence_rag/retrieval.py`, `src/evidence_rag/conflict_detection.py`, `src/evidence_rag/evidence.py`, `src/evidence_rag/freshness.py`, `src/evidence_rag/workflow.py`, `src/evidence_rag/cli.py`, `src/evidence_rag/api/app.py`, `src/evidence_rag/api/routes/*.py`, `src/evidence_rag/api/dependencies.py`, `src/evidence_rag/api/masterdb_client.py`, `src/evidence_rag/record_store.py`, `docker-compose.yml`, `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md`, `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`
- **Section 3:** `CMO_V2_CONVERGENCE_RUPAM/CMO_CAPABILITY_REUSE_MATRIX.csv`, `CMO_V2_EOD_CONVERGENCE/06_AGENT_ARCHITECTURE/AGENT_CAPABILITY_REGISTRY.md`, `PRATIK_BHUWAD_PO_DELIVERABLE_V2.md`, `Dockerfile`, `Dockerfile.prod`
- **Section 4:** `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/intelligence_output.v1.1.schema.json`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/MDU_REGISTRATION_PACKAGE.md`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md`, `src/evidence_rag/schemas.py`, `src/evidence_rag/workflow_schemas.py`, `src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/cmo_schemas.py`, `docs/proposals/cmo_provenance_metadata.schema.json`
- **Section 5:** `CMO_V2_CONVERGENCE_PO/CMO_PRODUCT_OPERATING_SPEC.md`, `CMO_V2_CONVERGENCE_PO/CMO_AUTHORITY_AND_APPROVAL_MATRIX.md`, `src/evidence_rag/api/cmo_store.py`, `src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py`
- **Section 6:** `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_DOMAIN_COVERAGE.md`, `CMO_V2_CONVERGENCE_PO/CMO_DOMAIN_RESPONSIBILITY_MAP.md`, `data/manifest.json`, `data/marketing_corpus/manifest.json`
- **Section 7:** `src/evidence_rag/pipeline.py`, `src/evidence_rag/retrieval.py`, `src/evidence_rag/workflow.py`, `src/evidence_rag/conflict_detection.py`, `src/evidence_rag/api/routes/query.py`
- **Section 8:** `evaluation/questions.jsonl`, `evaluation/README.md`, `scripts/evaluate_cmo_marketing_reproducible.py`, `evaluation/results/cmo_marketing_reproducible_benchmark.json`, `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv`
- **Section 9:** `CMO_V2_CONVERGENCE_RUPAM/CMO_GAPS_AND_RISKS_REGISTER.md`, `src/evidence_rag/embeddings.py`, `src/evidence_rag/api/app.py`, `.github/workflows/cicd.yml`
- **Section 10 & 11:** `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`, `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md`, `CMO_V2_EOD_CONVERGENCE/00_EXECUTIVE_SUMMARY.md`

## Update 5 Dec 2026: UI surface mapping and corrections

### Operating loop to UI screens (PROPOSED)

Screen IDs come from `CMO_SCREEN_AND_USER_JOURNEY_SPEC.md`. This maps intended surfaces and does not show that a screen is connected to the runtime.

| Loop step | Screens | Phase |
|---|---|---|
| SENSE | S-01, S-03; S-10 (no customer corpus yet) | S-01, S-03: Phase 1; S-10: Phase 2 |
| DIAGNOSE | S-03, S-14, S-04 | S-03, S-14: Phase 1; S-04: Phase 2 |
| SET DIRECTION | S-02 | Phase 2 |
| PLAN | S-13, S-07, S-05 | S-13, S-07: Phase 1; S-05: Phase 2 |
| COORDINATE | S-09, S-07, S-11 | S-07: Phase 1; S-09, S-11: Phase 2 |
| GOVERN | S-15 | Phase 1 |
| EXECUTE (AUTHORISED) | None; execution is BLOCKED | Not applicable |
| MEASURE | S-12, S-06 | Phase 2 |
| LEARN | S-12, S-14 | S-14: Phase 1; S-12: Phase 2 |
| REFORECAST | S-08 | Phase 2 |

S-16 (user control and AI pause) applies across all steps.

### Corrections to earlier sections

- The current contract is `cmo.intelligence_output.v1.1.1` (PROPOSED), replacing `v1.1.0` in section 4.
- Citation `quote` and `char_offset`: fix present in code (GAP-18). The v1.1.1 sample check matched 2 quotes.
- Abstention `confidence`: the v1.1.1 abstention sample has `confidence: null`.
- My 14-query retrieval run is recorded in `CMO_RETRIEVAL_EVALUATION/CMO_RETRIEVAL_EVALUATION.md`.

## AegisCore comparison (reviewed 5 Dec 2026)

Source: `rupam_handover/04_cmo_rag_comparison.md` (my report dated 14 Nov 2026, commit `0de4b52`).

- AegisCore is the Task 1 reference specification (`DOC-001` to `DOC-020`, `docs/architecture_overview.md`), not a second running system.
- That report concluded that Evidence-Grounded RAG implements AegisCore, and recommended reuse: no rebuild and no parallel retrieval store.
- Reuse as-is: cleaning, chunking, citation validation, conflict detection, confidence scoring, workflow state machine, marketing policy corpus.
- Adapt: FastAPI transport, MASTERDB storage adapter, TANTRA/VAJRA authentication.
- Since then: a FastAPI layer exists in code. Production MASTERDB and TANTRA authentication are BLOCKED.
- Historical figures in that report (132 tests, latency, retrieval success) were not re-verified.
- Its mention of ad platform dispatch does not change the current rule: execution only through Workflow Executor.
