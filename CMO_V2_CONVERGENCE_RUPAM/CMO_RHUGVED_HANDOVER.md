Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 3a8d5a6. Tests not run. Status: PROPOSED draft.

# CMO Agent V2 — Developer Handover (`CMO_RHUGVED_HANDOVER.md`)

---

## 1. Purpose, Scope, and What This Handover Does NOT Claim

This document is a plain-English handover for **Rhugved** (Backend / Runtime Integration Lead) to implement the intelligence contract updates and runtime hardening items in **CMO Agent V2** (`Path B: CMO Kernel -> FastAPI -> MASTERDB`).

**Plain-English Technical Terms Used in This Document:**
- **RAG (Retrieval-Augmented Generation):** Looking up facts in approved company documents before writing an answer.
- **Chunk:** A small text piece cut from a longer document so search can pinpoint exact passages.
- **Embedding / Vector:** A list of numbers representing the meaning/words of a text chunk for math-based search.
- **FastAPI:** The Python web framework that exposes the CMO Agent over HTTP API routes.
- **JSON Schema (Draft 2020-12):** A rulebook file that checks whether a JSON response has the exact right field names and types.
- **Abstention (`INSUFFICIENT_EVIDENCE`):** Refusing to guess an answer when the documents do not have enough proof.
- **Hard Stop (`AWAITING_APPROVAL`):** Pausing a campaign proposal so a named human manager must approve or reject it before anything happens.
- **CORS (Cross-Origin Resource Sharing):** Browser security rules that control which websites are allowed to call an API.

**What this handover does NOT claim:**
- **No tests were run** in this audit (`199` test functions exist in `tests/`, runtime pass/fail is `UNKNOWN`).
- **No live MASTERDB** production connection (`BLOCKED` on TANTRA RS256 token and Render `MASTERDB_DATABASE_URL`).
- **No production deployment** (`bhiv-cmo-agent-k8s/` added in `9ddbfef` is `PROPOSED` configuration only).
- **No MDU schema registration** (status BLOCKED: the request in evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md has not been registered).
- **Contract `v1.1.0` is not yet accepted** (Status: `PROPOSED`).

---

## 2. Where Everything Is

- **Repository:** `https://github.com/BHIV-Engineering-Exchange/bhiv-cmo-agent`
- **Active Branch:** `feat/cmo-v2-convergence-po` (diverged from `main` @ `ba11463` with doc/k8s commits only; code in `src/` is unchanged since `ba11463`)
- **Key Folders & Files:**
  - `src/evidence_rag/` — Core RAG kernel (`pipeline.py`, `retrieval.py`, `evidence.py`, `chunking.py`, `freshness.py`, `workflow.py`, `schemas.py`, `workflow_schemas.py`, `embeddings.py`, `record_store.py`).
  - `src/evidence_rag/api/` — Path B FastAPI web service (`app.py`, `schemas.py`, `cmo_schemas.py`, `cmo_store.py`, `dependencies.py`, `masterdb_client.py`, `routes/query.py`, `routes/proposals.py`, `routes/governance.py`, `routes/auth.py`).
  - `tests/` — `35` test files (`199` test functions) across `unit/`, `integration/`, `functional/`, `boundary/`, `regression/`, `security/`, and `task3/`.
  - `data/` — Local knowledge corpus (`data/manifest.json` `DOC-001`–`DOC-026`, `data/marketing_corpus/manifest.json` `DOC-MKT-001`–`DOC-MKT-004`) and local storage (`data/index/`, `data/workflow_records/records.json`).
  - `scripts/evaluate_cmo_marketing_reproducible.py` — 14-query CMO marketing benchmark script.
  - `evaluation/` — Benchmark dataset (`questions.jsonl`) and saved results (`results/cmo_marketing_reproducible_benchmark.json`).
  - `CMO_V2_CONVERGENCE_PO/` — Pratik's Product Owner specs (`CMO_PRIORITISED_BACKLOG.csv`, `CMO_ACCEPTANCE_TEST_MATRIX.md`, `CMO_AUTHORITY_AND_APPROVAL_MATRIX.md`, `CMO_WORKFLOW_AND_STATE_CONTRACTS.md`, `PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`).
  - `CMO_V2_CONVERGENCE_RUPAM/` — Rupam's Task B audit, `v1.0.0`/`v1.1` output contracts (`CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/`), evaluation plan (`CMO_RETRIEVAL_EVALUATION/`), architecture (`CMO_INTELLIGENCE_ARCHITECTURE.md`), and dependency map (`CMO_INTEGRATION_AND_DEPENDENCY_MAP.md`).

---

## 3. Implementation Order

Ordered from `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv` and `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/`:

1. **`CMO-P1-05` — Isolated Pytest Baseline**
   - **What to do:** Reproduce the full `pytest` suite in an isolated Python `3.11.9` virtual environment (`numpy==1.26.4`) and Docker container, and save the raw test log.
   - **File path(s):** `tests/`, `pyproject.toml`, `Dockerfile`, `evidence_packet/`
   - **Contract ref:** `N/A`
   - **Owner:** `Rhugved`
   - **Dependency:** `None`
   - **Acceptance criteria:** `100% pass rate in clean isolated environment with numpy==1.26.4 and raw test log saved in evidence_packet/`

2. **`CMO-P1-13` — Fix `POST /api/v1/query` Dropping `status`, `limitations`, and `confidence=null`**
   - **What to change:** Update `KnowledgeQueryResponse` and `POST /query` so they return `status`, `limitations`, and `schema_version`, and return `confidence: null` when `status` is `INSUFFICIENT_EVIDENCE` or `ERROR`. *(Note: adding `freshness` on `/query` is `GAP-15` — currently an open decision whether `RAGPipeline.query()` should call `FreshnessValidator`.)*
   - **File path(s):** `src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/routes/query.py`, `src/evidence_rag/pipeline.py`
   - **Contract ref (`v1.1`):** `schema_version`, `status`, `limitations`, `confidence` (`null` on abstention/error), `error`
   - **Owner:** `Rhugved / Rupam`
   - **Dependency:** `CMO-P1-01`
   - **Acceptance criteria:** `KnowledgeQueryResponse includes status and limitations; refusals return INSUFFICIENT_EVIDENCE with confidence=null`

3. **`CMO-P1-08` — Fix `QA-014` Citation `quote` Spans and `char_offset`**
   - **What to change:** Update citation extraction so `Citation` includes a non-null exact `quote` substring and `char_offset` (`{start, end, basis}`), instead of `quote=None`. *(Depends on deciding `basis: "chunk"` vs. `"document"` per `OQ-04`, and `CMO-P1-10` for MDU registration.)*
   - **File path(s):** `src/evidence_rag/evidence.py`, `src/evidence_rag/schemas.py`, `src/evidence_rag/api/routes/query.py`
   - **Contract ref (`v1.1`):** `observed_facts[].citation.quote`, `observed_facts[].citation.char_offset`
   - **Owner:** `Rupam (v1.1 contract) / Rhugved (impl)`
   - **Dependency:** `CMO-P1-01 & CMO-P1-10`
   - **Acceptance criteria:** `All returned citations include non-null exact quote span and valid char_offset per v1.1 contract`

4. **`CMO-P1-15` — Add `pytest` Execution Step to CI/CD**
   - **What to change:** Add an isolated Python `3.11.9` `pytest` job/step to the GitHub Actions workflow so CI fails on any test regression.
   - **File path(s):** `.github/workflows/cicd.yml`
   - **Contract ref:** `N/A`
   - **Owner:** `Rhugved`
   - **Dependency:** `CMO-P1-05`
   - **Acceptance criteria:** `CI workflow runs isolated Python 3.11.9 pytest suite and fails build on any test regression`

5. **`CMO-P1-14` — Bind `reviewer_identity` to TANTRA Token Claims (`QA-015`)**
   - **What to change:** Decode and verify the authenticated TANTRA JWT `sub`/`role` claim in `verify_tantra_token` and check `reviewer_identity` against it on proposal approval/rejection and 5-gate sign-off instead of trusting the request body string alone.
   - **File path(s):** `src/evidence_rag/api/dependencies.py`, `src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py`
   - **Contract ref:** `cmo.workflow_approval.v2`
   - **Owner:** `Rhugved`
   - **Dependency:** `CMO-P1-09`
   - **Acceptance criteria:** `Server binds or verifies reviewer_identity against authenticated TANTRA JWT sub/role claim`

---

## 4. Contract Mapping Table (`v1.1.0`)

*(Descriptions only; no code changes made to `bhiv-cmo-agent`.)*

| `v1.1` Field | Existing Field in Code (File Path) | Gap Today | Change Needed (Describe Only) |
|---|---|---|---|
| `schema_version` | None (`src/evidence_rag/api/schemas.py`) | `/query` emits no contract version. | Add `schema_version: "v1.1.0"` to the `/query` response model. |
| `trace_id` | `KnowledgeQueryResponse.trace_id` (`api/schemas.py` L38), `WorkflowRecord.trace_id` (`workflow_schemas.py` L88) | Present on both. | Keep as-is. |
| `status` | `RAGResponse.status` (`schemas.py` L89), `WorkflowRecord.status` (`workflow_schemas.py` L87) | `api/routes/query.py` (L38–45) drops `response.status`. | Include `status` in `KnowledgeQueryResponse` and map `INDEX_UNAVAILABLE` / `GENERATION_UNAVAILABLE` to `ERROR`. |
| `evidence_ids` | `RAGResponse.source_document_ids`, `source_chunk_ids` (`schemas.py` L92–93) | Dropped by `api/routes/query.py`. | Expose `{document_ids, chunk_ids}` in the `/query` response. |
| `observed_facts` | `RecommendationReport.verified_facts` (`workflow_schemas.py` L49) + `Citation` (`schemas.py` L61) | Absent on `/query`; `evidence.py` (L35–41) sets `quote=None` and has no `char_offset`. | Populate `quote` and `char_offset` in `evidence.py` (`CMO-P1-08`) and expose structured facts on `/query` if unified. |
| `retrieved_evidence` | `RAGResponse.evidence` (`schemas.py` L91), `KnowledgeQueryResponse.evidence` (`api/schemas.py` L37) | Missing `raw_similarity` in `query.py` (L27–35). | Include `raw_similarity` from `RetrievedChunk` in `evidence_data`. |
| `provenance` | `DocumentMetadata` (`schemas.py` L17–30) + `cmo_provenance_metadata.schema.json` | `/query` omits `content_hash`, `version`, `owner`, `rights`. | Attach document provenance fields from manifest/index metadata. |
| `freshness` | `FreshnessValidator.evaluate_manifest()` (`freshness.py` L168), called in `workflow.py` (L230) | `RAGPipeline.query()` does not call `FreshnessValidator` (`GAP-15`). | Open decision: wire `FreshnessValidator` into `/query` or mark `freshness: null` until decided. |
| `confidence` | `RAGResponse.confidence` (`schemas.py` L95), `KnowledgeQueryResponse.confidence` (`api/schemas.py` L35) | `pipeline.py` (L184) returns `0.0` on `INSUFFICIENT_EVIDENCE` instead of `null`. | Return `None` (`null`) when `status` is `INSUFFICIENT_EVIDENCE` or `ERROR` (`CMO-P1-13`). |
| `inference`, `assumptions`, `unknowns` | `RecommendationReport.inferences`, `assumptions`, `unknowns` (`workflow_schemas.py` L53–64) | Only populated in `/proposals/evaluate`, not `/query`. | Return `[]` on `/query` (or populate `unknowns` on `INSUFFICIENT_EVIDENCE` / `ERROR`). |
| `risks` | `RiskItem` (`api/cmo_schemas.py` L84–88) | Absent on `/query`; `RecommendationReport.risk_assessment` is a string. | Return `List[RiskItem]` (`[]` when none). |
| `recommendation` | `RecommendationReport.summary`, `recommended_action` (`workflow_schemas.py` L48, L66) | Absent on `/query`. | Return `null` on `/query` abstention/error or `{summary, recommended_action}` when applicable. |
| `limitations` | `RAGResponse.limitations` (`schemas.py` L96) | `api/routes/query.py` (L38–45) drops `response.limitations`. | Expose `limitations` list in `KnowledgeQueryResponse` (`CMO-P1-13`). |
| `error` | `ErrorResponse` (`api/schemas.py` L70–74) | `api/routes/query.py` (L46–48) raises `HTTPException(500)` instead of returning structured `error` in contract shape. | Return `{error_code, detail}` when `status` is `ERROR` or `INVALID_INPUT`, `null` otherwise. |

---

## 5. Required Tests (`CMO_ACCEPTANCE_TEST_MATRIX.md` & Required Scenarios)

| Scenario | Existing Test File(s) or `GAP` | Status |
|---|---|---|
| **Happy path** (`ANSWERED`, `$30k` LinkedIn `AT-01`) | `tests/functional/test_api_endpoints.py`, `tests/functional/test_pipeline_qa.py`, `tests/functional/test_v2_linkedin_acceptance.py` | `VERIFIED NON-PRODUCTION` *(tests not run here)* |
| **Invalid input** (`INVALID_INPUT` / `422`) | `tests/boundary/test_input_validation.py`, `tests/functional/test_api_endpoints.py` | `VERIFIED NON-PRODUCTION` |
| **Missing evidence** (empty KB / missing docs) | `tests/boundary/test_empty_knowledge_base.py`, `tests/functional/test_pipeline_qa.py`, `tests/functional/test_workflow.py` | `VERIFIED NON-PRODUCTION` |
| **Abstention (`INSUFFICIENT_EVIDENCE`, `AT-04`)** | `tests/functional/test_api_endpoints.py` (L137), `tests/functional/test_pipeline_qa.py` (L41), `tests/regression/test_ac2_semantic_grounding.py`, `tests/regression/test_ui_and_workflow_fixes.py` | `VERIFIED NON-PRODUCTION` *(needs `confidence=null` test for `CMO-P1-13`)* |
| **Error (`INDEX_UNAVAILABLE` / structured `error`)** | `tests/boundary/test_corrupt_index.py`, `tests/functional/test_day3_scenarios.py` (L198) | **GAP** for structured `v1.1` `error` object on `/query` |
| **Auth failure (`401` / `AT-08`)** | `tests/functional/test_api_endpoints.py` (L64), `tests/functional/test_cmo_executive_command_center.py` (L428), `tests/regression/test_ui_and_workflow_fixes.py` (L193) | **GAP** for `reviewer_identity` vs. JWT claim binding (`CMO-P1-14`) |
| **Timeout** | None found in `tests/` | **GAP** |
| **Unavailable dependency (`LOCAL_STORE_FALLBACK`, `AT-08`)** | `tests/functional/test_api_endpoints.py` (L312) | `VERIFIED NON-PRODUCTION` |
| **Duplicate and replay (`409 Conflict`, `AT-03`)** | `tests/functional/test_api_endpoints.py` (L199, L251), `tests/functional/test_cmo_executive_command_center.py` (L267), `tests/task3/test_task3_replay.py` | `VERIFIED NON-PRODUCTION` |
| **Approval rejection (blank / `Prof_Evaluator`, `AT-02`)** | `tests/functional/test_api_endpoints.py`, `tests/task3/test_task3_approval_integrity.py`, `tests/regression/test_qa_hardening_defects.py` | `VERIFIED NON-PRODUCTION` |
| **No-side-effect hard stop at `AWAITING_APPROVAL` (`AT-01`)** | `tests/functional/test_v2_linkedin_acceptance.py` (L26), `tests/functional/test_api_endpoints.py` (L101), `tests/task3/test_task3_approval_integrity.py` | `VERIFIED NON-PRODUCTION` |

---

## 6. Evaluation

- **Existing 14 queries (`MKT-R01`–`MKT-R14`):** Hardcoded in `scripts/evaluate_cmo_marketing_reproducible.py` (L21–36).
- **Proposed 12 queries:** Defined in `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv` (`10` abstention queries for the `5` gap domains + `2` domain-isolation queries; Status: `PROPOSED`, not yet run).
- **Known limits:**
  - The 14 queries are hardcoded inside the Python script and cannot be swapped via an external CSV without code changes (`GAP-16`).
  - **Warning:** Running **the existing command** (`python scripts/evaluate_cmo_marketing_reproducible.py` from repo root) **overwrites a tracked repository file**: `evaluation/results/cmo_marketing_reproducible_benchmark.json` (L121–122).
- **Results:** `UNKNOWN` until Rhugved runs the suite and shares the raw output.

---

## 7. Known Risks Before Changing Code (`CMO_GAPS_AND_RISKS_REGISTER.md`)

- **`GAP-03` (High):** `src/evidence_rag/embeddings.py` (L94–99) uses `pickle.dump` / `pickle.load` for `embedding_model.pkl` (arbitrary code execution risk if untrusted).
- **`GAP-04` (High):** `src/evidence_rag/api/masterdb_client.py` (L39–66) silently falls back to local flat-file `data/workflow_records/records.json` (`src/evidence_rag/record_store.py` L28) when `MASTERDB_URL` is `localhost` or unreachable.
- **`GAP-11` (Medium):** `src/evidence_rag/api/app.py` (L52–58) sets `allow_origins=["*"]` with `allow_credentials=True`.
- **`GAP-02` (High — `CMO-P1-14`):** `src/evidence_rag/api/routes/proposals.py` (L64–175) accepts `reviewer_identity` from the JSON body without checking it against `token` in `src/evidence_rag/api/dependencies.py` (L36–77).
- **`GAP-09` (Medium — `CMO-P1-15`):** `.github/workflows/cicd.yml` has no `pytest` execution step.

---

## 8. Authority Boundaries That Must Not Change

Per `CMO_V2_CONVERGENCE_PO/CMO_AUTHORITY_AND_APPROVAL_MATRIX.md`:
- **Human approval stays mandatory:** Proposals must halt at `AWAITING_APPROVAL` (`approval: null`).
- **Zero autonomous spend or publishing:** Real-world execution goes **only** through `Workflow Executor` (currently `BLOCKED`).
- **ARTHA stays read-only:** Zero ledger mutations or financial writes (`cmo.artha_economics.v2`).
- **No new schema without MDU authority:** All canonical schemas must be registered with MDU Parakosha (`CMO-P1-10`).
- **No parallel infrastructure:** Zero parallel RAG engines, vector databases, model gateways, or identity systems.

---

## 9. Safe Rollback Notes (Plain Words Only)

Before making any risky change or recovery step in git:
1. Check `git status` and confirm you are in the right repository (`bhiv-cmo-agent`) and branch (`feat/cmo-v2-convergence-po`).
2. Create a backup branch or copy any uncommitted local changes to a safe backup location before running any command that alters files or history.
3. Never discard untracked or uncommitted work without verifying it is saved elsewhere first.

---

## 10. Open Questions by Owner

Copied from `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/QUESTIONS.md`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md`, and `CMO_V2_CONVERGENCE_PO/PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`:

- **Rhugved:**
  - **`char_offset` basis (`OQ-04` / `CMO-P1-08`):** Should runtime citations use `basis: "chunk"` or `basis: "document"`, and can `evidence.py` populate `quote` without breaking existing tests?
  - **`OQ-01`:** Commit uncommitted `static/css/` & `static/js/` UI refactor onto `main` (with `SIMULATED` badges) or keep on a feature branch?
  - **`OQ-02`:** What is the exact passing `pytest` count in isolated `.venv` (`numpy==1.26.4`) / Docker post-`ffa5900`?
  - **Evaluation execution (`CMO_RETRIEVAL_EVALUATION/QUESTIONS.md`):** Should freshness be tested on `DecisionWorkflow` vs. `RAGPipeline` (#1)? Which domain-isolation direction should `ISO-02` test (#3)? Run `mock` only or `groq`/`gemini` (#4)? Create a read-only runner for `query_set.csv` or add external CSV support (#5)?
- **Pratik:**
  - **Canonical contract name (`v1.1/QUESTIONS.md` #2):** `cmo.market_intelligence.v2 (v1.1)` vs. `cmo.intelligence_output.v1.1`?
  - **Pass/fail thresholds (`CMO_RETRIEVAL_EVALUATION/QUESTIONS.md` #2):** Minimum required `Abstention Accuracy`, `Mean Recall@4`, and `Mean Precision@4`?
  - **MDU `v1.1` submitter (`v1.1/QUESTIONS.md` #3) & freshness shape mismatch (`v1.1/QUESTIONS.md` #4):** Who submits `v1.1` (`Pratik` or `Hariom`), and how should `freshness.py` vs. `cmo_provenance_metadata.schema.json` be aligned?
- **Hariom:**
  - MDU `v1.1` submission ownership and freshness shape alignment (`v1.1/QUESTIONS.md` #3, #4).
- **Kavy / Platform Security / BIQOS Lead (`OQ-05`):**
  - Target ETA for TANTRA RS256 token (`BLK-001`), Render `MASTERDB_DATABASE_URL` (`BLK-002`), MDU registration (`BLK-004`), and BIQOS route (`BLK-007`)?

---

## 11. Handover Checklist

**Before starting, Rhugved must confirm:**
- [ ] Repo is `bhiv-cmo-agent` on the agreed target branch, with a clean `git status` or backed-up WIP.
- [ ] Isolated Python `3.11.9` virtual environment with `numpy==1.26.4` is active.
- [ ] Open decisions `OQ-04` (`char_offset` basis) and `GAP-15` (`/query` freshness) are aligned with Pratik/Rupam.

**Definition of "Done" per backlog item (required evidence: exact command run, environment details, and raw unedited test log):**
- **`CMO-P1-05`:** Full `pytest` suite passes 100% in isolated Python `3.11.9` / Docker; raw log saved in `evidence_packet/`.
- **`CMO-P1-13`:** `POST /api/v1/query` returns `status`, `limitations`, and `confidence: null` on `INSUFFICIENT_EVIDENCE` / `ERROR`, verified by raw `pytest` output.
- **`CMO-P1-08`:** Citations include non-null `quote` and valid `char_offset`, verified against `v1.1` schema (`validate_examples_v1_1.py` / `pytest`) with raw output.
- **`CMO-P1-14`:** `reviewer_identity` verified against TANTRA JWT `sub`/`role` claims, with negative `401`/`403` test logs.
- **`CMO-P1-15`:** `.github/workflows/cicd.yml` runs isolated Python `3.11.9` `pytest` suite on push/PR.

---

## 12. Evidence Index

- **Section 1 & 2:** `src/evidence_rag/`, `src/evidence_rag/api/`, `tests/`, `data/manifest.json`, `data/marketing_corpus/manifest.json`, `CMO_V2_CONVERGENCE_PO/`, `CMO_V2_CONVERGENCE_RUPAM/`, `bhiv-cmo-agent-k8s/`, `evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md`
- **Section 3 & 4:** `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/intelligence_output.v1.1.schema.json`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/CHANGELOG_v1.0.0_to_v1.1.0.md`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/GAP_VS_CURRENT_API.md`, `src/evidence_rag/schemas.py`, `src/evidence_rag/workflow_schemas.py`, `src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/cmo_schemas.py`, `src/evidence_rag/api/routes/query.py`, `src/evidence_rag/evidence.py`, `src/evidence_rag/chunking.py`, `src/evidence_rag/pipeline.py`, `src/evidence_rag/freshness.py`
- **Section 5:** `CMO_V2_CONVERGENCE_PO/CMO_ACCEPTANCE_TEST_MATRIX.md`, `tests/functional/test_api_endpoints.py`, `tests/functional/test_cmo_executive_command_center.py`, `tests/functional/test_day3_scenarios.py`, `tests/functional/test_pipeline_qa.py`, `tests/functional/test_v2_linkedin_acceptance.py`, `tests/functional/test_workflow.py`, `tests/boundary/test_input_validation.py`, `tests/boundary/test_empty_knowledge_base.py`, `tests/boundary/test_corrupt_index.py`, `tests/regression/test_ac2_semantic_grounding.py`, `tests/regression/test_qa_hardening_defects.py`, `tests/regression/test_ui_and_workflow_fixes.py`, `tests/task3/test_task3_approval_integrity.py`, `tests/task3/test_task3_replay.py`
- **Section 6:** `scripts/evaluate_cmo_marketing_reproducible.py`, `evaluation/results/cmo_marketing_reproducible_benchmark.json`, `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv`
- **Section 7 & 8:** `CMO_V2_CONVERGENCE_RUPAM/CMO_GAPS_AND_RISKS_REGISTER.md`, `CMO_V2_CONVERGENCE_PO/CMO_AUTHORITY_AND_APPROVAL_MATRIX.md`, `src/evidence_rag/embeddings.py`, `src/evidence_rag/api/masterdb_client.py`, `src/evidence_rag/record_store.py`, `src/evidence_rag/api/app.py`, `src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/dependencies.py`, `.github/workflows/cicd.yml`
- **Section 10 & 11:** `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/QUESTIONS.md`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md`, `CMO_V2_CONVERGENCE_PO/PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/MDU_REGISTRATION_PACKAGE.md`
