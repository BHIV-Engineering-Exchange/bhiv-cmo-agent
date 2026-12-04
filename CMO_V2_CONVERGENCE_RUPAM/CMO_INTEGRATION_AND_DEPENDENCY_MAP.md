Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 24a5c52. Tests not run. Status: PROPOSED draft.

# CMO Integration and Dependency Map (`CMO_INTEGRATION_AND_DEPENDENCY_MAP.md`)

---

## 1. Purpose and Scope

This document maps all external system integrations, internal backlog dependencies, critical-path blockers, parallel work groups, and open questions for **CMO Agent V2** (`Path B: CMO Kernel -> FastAPI -> MASTERDB`).

**What this map does NOT claim:**
- **No tests were run** in this audit (`199` test functions exist in `tests/`, runtime pass/fail is `UNKNOWN`).
- **No live MASTERDB** or production deployment (`bhiv-cmo-agent-k8s/` is `PROPOSED` configuration only).
- **No MDU schema registration** (status BLOCKED: not registered, see CMO-P1-10).
- **No new work assignments:** every owner listed is copied directly from existing repository files, or marked `to be confirmed`.

---

## 2. Integration Map

Sources: `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md`, `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`, `CMO_V2_CONVERGENCE_PO/CMO_AUTHORITY_AND_APPROVAL_MATRIX.md`, and `src/evidence_rag/api/`.

| System | Role (Ecosystem Boundary) | Interface in This Repo | Status | Owner | Evidence File |
|---|---|---|---|---|---|
| **MASTERDB** | Canonical retrieval & certified marketing dataset (`cap-cmo-marketing-intelligence`) | `src/evidence_rag/api/masterdb_client.py` (`MasterDBPersistenceAdapter`; falls back to `data/workflow_records/records.json`) | `BLOCKED` | `Kavy / Platform Security` (`CMO-P1-09`) | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md`, `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv` |
| **TANTRA** | Runtime authentication & orchestration (`iss: tantra-sarathi`, RS256 JWT) | `src/evidence_rag/api/dependencies.py` (`verify_tantra_token`), `src/evidence_rag/api/routes/auth.py` | `BLOCKED` | `Kavy / Platform Security` (`CMO-P1-09`) | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |
| **VAJRA** | Cryptographic identity & actor trust verification | `none` | `BLOCKED` | `Platform Security (TANTRA / VAJRA)` | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |
| **MDU Parakosha** | Canonical schema authority & data provenance/lineage | `docs/proposals/cmo_provenance_metadata.schema.json` (draft proposal only) | `BLOCKED` | `Hariom / Pratik / MDU` (`CMO-P1-10`) | `evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md` |
| **ARTHA** | Financial source of truth (read-only economics; zero ledger writes) | `none` (`cmo.artha_economics.v2` drafted in `PRATIK_BHUWAD_PO_DELIVERABLE_V2.md`) | `PROPOSED` | `Rhugved / Pratik` (`CMO-P1-12`) & `ARTHA Finance Team` | `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`, `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |
| **GC SHAKTI** | Constitutional governance & policy legitimacy | `none` | `PROPOSED` | `Pratik Bhuwad / Executive Governance (TMS / GC SHAKTI)` | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |
| **TMS** | Strategic direction & OKR alignment | `none` | `PROPOSED` | `Pratik Bhuwad / Executive Governance (TMS / GC SHAKTI)` | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |
| **Bucket/InsightFlow** | Immutable evidence storage & observability/telemetry replay | `none` (local JSON logs in `src/evidence_rag/record_store.py`) | `PROPOSED` | `Rhugved / Pratik` (`CMO-P1-12`) | `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`, `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |
| **BIQOS/CXO** | Shared founder-controlled workspace shell | `src/evidence_rag/api/static/index.html` (embedded prototype UI) | `PROPOSED` | `Pratik / BIQOS Lead` (`CMO-P1-11`) | `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`, `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |
| **Workflow Executor** | Only authorized real-world campaign execution engine | `none` | `BLOCKED` | `Workflow Executor Owner / GC SHAKTI / Pratik Bhuwad` | `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md` |

---

## 3. Dependency Table

| Item | Needs What | From Whom (Named Owner) | Why | Blocker Type | Backlog ID | Status |
|---|---|---|---|---|---|---|
| **Path B RAG Kernel (`GAP-08`, `GAP-16`, `GAP-17`)** | Reproducible benchmark & corpus preservation | `Rupam / Rhugved` | Preserve deterministic retrieval & Linear TV abstention (`DEFECT-SEMANTIC-001`) | `PARTIAL` | `CMO-P1-01` | `VERIFIED NON-PRODUCTION` |
| **Clean Test Baseline (`GAP-14`)** | Isolated Python `3.11.9` / Docker `pytest` run (`numpy==1.26.4`) | `Rhugved` | Confirm all `199` test functions pass at current HEAD and capture raw log | `PARTIAL` | `CMO-P1-05` | `VERIFIED NON-PRODUCTION` |
| **Citation Quote Spans (`GAP-18` / `QA-014`)** | `v1.1.0` contract (`char_offset` basis decision) + `evidence.py` update + MDU registration | `Rupam (v1.1 contract) / Rhugved (impl)` & `Hariom / Pratik / MDU` | Return non-null `quote` and valid `char_offset` on `POST /api/v1/query` | `PARTIAL` | `CMO-P1-08` | `PROPOSED` |
| **MASTERDB & TANTRA Prod Access (`GAP-04`, `GAP-05`)** | TANTRA Sarathi RS256 token (`BLK-001`) + persistent Render `MASTERDB_DATABASE_URL` (`BLK-002`) | `Kavy / Platform Security` | Unblock authenticated staging/prod retrieval and retire local `records.json` fallback | `FULL` | `CMO-P1-09` | `BLOCKED` |
| **MDU Schema Registration (`GAP-12`)** | Formal MDU Parakosha registration & lineage IDs (`BLK-004`) | `Hariom / Pratik / MDU` | Register 5 CMO v2 contracts + `cmo_provenance_metadata.schema.json` + `v1.1` | `FULL` | `CMO-P1-10` | `BLOCKED` |
| **`/query` Status & Confidence Fix (`GAP-01`, `GAP-15`)** | Expose `status`, `limitations`, `freshness`, and `confidence: null` on abstention/error | `Rhugved / Rupam` | Prevent `INSUFFICIENT_EVIDENCE` refusals from looking like normal HTTP 200 answers | `PARTIAL` | `CMO-P1-13` | `PROPOSED` |
| **Reviewer Identity Binding (`GAP-02`)** | Verify `reviewer_identity` against TANTRA JWT `sub`/`role` claims (`QA-015`) | `Rhugved` (depends on `CMO-P1-09` from `Kavy / Platform Security`) | Stop trusting unverified `reviewer_identity` strings from JSON request body | `FULL` | `CMO-P1-14` | `BLOCKED` |
| **CI Test Enforcement (`GAP-09`)** | Add `pytest` execution step to `.github/workflows/cicd.yml` | `Rhugved` (depends on `CMO-P1-05`) | Prevent untested builds from passing CI/CD | `PARTIAL` | `CMO-P1-15` | `PROPOSED` |
| **Command Center Honesty (`GAP-07`)** | Explicit `SIMULATED` badges & `API_UNAVAILABLE` error state | `Rhugved / Pratik` | Prevent fixture KPIs (`cmo_store.py`) from appearing as live metrics | `PARTIAL` | `CMO-P1-04` | `PROPOSED` |
| **BIQOS / CXO Route (`BLK-007`)** | Shared workspace route & TANTRA role scoping | `Pratik / BIQOS Lead` (depends on `CMO-P1-07` & `CMO-P1-09`) | Avoid shadow dashboard shell | `FULL` | `CMO-P1-11` | `PROPOSED` |
| **Telemetry & ARTHA Read-Only (`BLK-005`, `BLK-008`)** | Bucket/InsightFlow trace exporter + ARTHA `GET` contract sign-off | `Rhugved / Pratik` (depends on `CMO-P1-05`) | Export `trace_id` events & lock read-only budget ceiling contract | `PARTIAL` | `CMO-P1-12` | `PROPOSED` |

---

## 4. What Depends on Rupam's Task B Output

| Task B Deliverable (`CMO_V2_CONVERGENCE_RUPAM/`) | Downstream Consumer | Why They Need It | Backlog ID |
|---|---|---|---|
| **Output Contracts (`v1.0.0` & `v1.1.0`) & `GAP_VS_CURRENT_API.md`** | `Rhugved` | Implements `status`, `limitations`, `confidence: null`, and `QA-014` `quote`/`char_offset` in `query.py` and `evidence.py`. | `CMO-P1-08`, `CMO-P1-13` |
| **MDU Registration Package Draft (`v1.1/MDU_REGISTRATION_PACKAGE.md`)** | `Pratik` & `Hariom` | Resolves freshness shape mismatch and submits `v1.1` addition to MDU Parakosha. | `CMO-P1-10` |
| **Domain Coverage (`CMO_INTELLIGENCE_DOMAIN_COVERAGE.md`) & Reuse Matrix** | `Pratik` (PO) | Confirms which of the 10 intelligence domains are backed by corpus docs vs. `GAP`/`SIMULATED` (`OQ-03`) and informs Phase 2 scope. | `CMO-P1-04`, `CMO-P2-01` |
| **Retrieval Evaluation Plan (`CMO_RETRIEVAL_EVALUATION/METRICS.md`, `query_set.csv`)** | `Tester` & `Rhugved` | Provides locked metric definitions and the 12 `PROPOSED` abstention/isolation queries for independent verification. | `CMO-P1-01`, `CMO-P1-05` |
| **Gaps & Risks Register (`CMO_GAPS_AND_RISKS_REGISTER.md`, `GAP-01`–`GAP-21`)** | `Pratik`, `Rhugved`, `Tester` | Tracks open security, storage, CI, and documentation mismatches (`GAP-02`, `GAP-03`, `GAP-09`, `GAP-21`). | `CMO-P1-14`, `CMO-P1-15` |

---

## 5. What Rupam's Task B Depends On

- **Product Scope & Canonical Naming (`Pratik`):** Locking canonical contract name (`cmo.market_intelligence.v2 (v1.1)` vs. `cmo.intelligence_output.v1.1`) and confirming `CMO-P1-04` / `GAP-19` / `GAP-21` doc fixes (`CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md`).
- **Runtime Implementation & Benchmark Runs (`Rhugved`):** Running isolated `pytest` (`CMO-P1-05`), implementing `CMO-P1-08` (`char_offset` basis decision `OQ-04`) and `CMO-P1-13` (`/query` contract alignment), and running retrieval benchmarks (`scripts/evaluate_cmo_marketing_reproducible.py`).
- **MDU Submission Route (`Pratik / Hariom`):** Deciding who submits the `v1.1` contract addition and resolving the freshness shape mismatch with `docs/proposals/cmo_provenance_metadata.schema.json` (`CMO-P1-10`).
- **MASTERDB & TANTRA Access (`Kavy / Platform Security`):** Provisioning `CMO_AGENT` RS256 token and `MASTERDB_DATABASE_URL` (`CMO-P1-09`) so `MasterDBPersistenceAdapter` can move beyond local `records.json` fallback.

---

## 6. Parallel Work Groups

### Group 1 — Can Start Now (No External Cloud Blockers)
- **Rupam's Task B Drafts *(Completed as `PROPOSED` drafts)*:** Output contracts `v1.0.0`/`v1.1.0`, `validate_examples_v1_1.py` (`3/3` passed), domain coverage, reuse matrix, evaluation plan, gaps register, and architecture/dependency maps (`CMO_V2_CONVERGENCE_RUPAM/`).
- **Local Runtime & Kernel Fixes (`Rhugved` / `Pratik`):**
  - `CMO-P1-05`: Reproduce full `pytest` suite in isolated Python `3.11.9` / Docker (`Rhugved`).
  - `CMO-P1-13`: Fix `/query` dropping `status` and `limitations` + `confidence: null` on abstention (`Rhugved / Rupam`).
  - `CMO-P1-08` *(code implementation part)*: Fix `QA-014` in `evidence.py` (`Rupam / Rhugved`).
  - `CMO-P1-04` & `CMO-P1-07`: Add `SIMULATED` badges, remove silent fallback in `api.js`, commit modular UI (`Rhugved / Pratik`).
- **External Provisioning Track (`Kavy / Platform Security`):**
  - `CMO-P1-09`: Provision TANTRA Sarathi RS256 token (`BLK-001`) and Render `MASTERDB_DATABASE_URL` (`BLK-002`).

### Group 2 — After Group 1
- `CMO-P1-15`: Add `pytest` step to `.github/workflows/cicd.yml` (`Rhugved`, after `CMO-P1-05`).
- `CMO-P1-10`: Register 5 CMO v2 contracts + `v1.1` with MDU Parakosha (`Hariom / Pratik / MDU`, after `CMO-P1-09`).
- `CMO-P1-14`: Bind `reviewer_identity` to TANTRA JWT `sub`/`role` (`Rhugved`, after `CMO-P1-09`).
- `CMO-P1-12`: Wire Bucket/InsightFlow trace export & complete ARTHA read-only review (`Rhugved / Pratik`, after `CMO-P1-05`).
- `CMO-P1-11`: Wire CMO workspace route into BIQOS / CXO Suite shell (`Pratik / BIQOS Lead`, after `CMO-P1-07` & `CMO-P1-09`).

### Group 3 — After Group 2
- `CMO-P2-01`: Live backend workflows for remaining CMO domains (`S-02`, `S-04`, `S-05`, `S-06`, `S-10`, `S-11`, `S-12`) wired to MASTERDB/ARTHA (`Pratik / Rupam / Rhugved`, after Phase 1 complete).
- Independent Tester (`Samsoorya Rajakumar`) & Parikshak final Phase 1 verification (`CMO_V2_EOD_CONVERGENCE/00_EXECUTIVE_SUMMARY.md`).

---

## 7. Critical Path

1. **`CMO-P1-09` (`BLOCKED` — `Kavy / Platform Security`)** stops **live MASTERDB**, **`CMO-P1-10` (MDU registration)**, **`CMO-P1-14` (`reviewer_identity` JWT verification)**, and **`CMO-P1-11` (BIQOS/CXO staging route)**.
2. **`CMO-P1-10` (`BLOCKED` — `Hariom / Pratik / MDU`)** stops formal MDU-registered sign-off of **`CMO-P1-08` (`cmo.market_intelligence.v2 (v1.1)`)**.
3. **`CMO-P1-05` (`VERIFIED NON-PRODUCTION` — `Rhugved`)** stops **`CMO-P1-15` (CI pytest enforcement)** and **`CMO-P1-12` (Bucket/InsightFlow & ARTHA sign-off)**.
4. **`CMO-P1-01` + `CMO-P1-04` + `CMO-P1-07` + `CMO-P1-09` + `CMO-P1-10` + `CMO-P1-11` + `CMO-P1-12`** together gate **`CMO-P2-01` (Phase 2 full CMO domains)**.
5. **`Workflow Executor` (`BLOCKED` — `GC SHAKTI / Pratik`)** intentionally stops all real-world ad publishing and spend throughout Phase 1.

---

## 8. Risks of the Dependency Chain

From `CMO_V2_CONVERGENCE_RUPAM/CMO_GAPS_AND_RISKS_REGISTER.md`:
- **`GAP-02` (High):** `reviewer_identity` is accepted from JSON body without TANTRA JWT claim verification (`CMO-P1-14`).
- **`GAP-03` (High):** `embeddings.py` uses `pickle.dump`/`pickle.load` for `embedding_model.pkl`.
- **`GAP-04` & `GAP-05` (High):** `MasterDBPersistenceAdapter` silently falls back to local `records.json` while production Render MASTERDB is `BLOCKED` (`CMO-P1-09`).
- **`GAP-06` (High):** 6 of 10 intelligence domains have zero corpus documents in `data/manifest.json` and `data/marketing_corpus/manifest.json`.
- **`GAP-07` (Medium):** Command Center endpoints in `cmo_store.py` serve hardcoded `SIMULATED` data (`CMO-P1-04`).
- **`GAP-09` & `GAP-14` (Medium):** `.github/workflows/cicd.yml` has no `pytest` step (`CMO-P1-15`), and `199` test functions on disk have not been run at `ba11463`.
- **`GAP-12` & `GAP-15` & `GAP-18` (Medium):** MDU schema registration is `BLOCKED` (`CMO-P1-10`), `/query` has no `freshness` check, and `QA-014` leaves `Citation.quote` as `null` (`CMO-P1-08`).
- **`GAP-16` & `GAP-17` (Medium):** Benchmark script hardcodes 14 queries and overwrites a tracked JSON file; 12 `PROPOSED` queries in `query_set.csv` remain unexecuted.

---

## 9. Open Questions by Owner

Compiled strictly from `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/QUESTIONS.md`, `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md`, and `CMO_V2_CONVERGENCE_PO/PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`:

- **Pratik:**
  - Canonical contract name: `cmo.market_intelligence.v2 (v1.1)` vs. `cmo.intelligence_output.v1.1` (`v1.1/QUESTIONS.md` #2).
  - Minimum pass/fail score thresholds for `Abstention Accuracy`, `Mean Recall@4`, and `Mean Precision@4` (`CMO_RETRIEVAL_EVALUATION/QUESTIONS.md` #2).
  - Who submits the `v1.1` contract addition to MDU (`Pratik` vs. `Hariom`, `v1.1/QUESTIONS.md` #3) and how to resolve the freshness shape mismatch (`v1.1/QUESTIONS.md` #4).
- **Rhugved:**
  - `OQ-01`: Commit uncommitted `static/css/` & `static/js/` UI refactor onto `main` (after adding `SIMULATED` badges) or keep on a feature branch?
  - `OQ-02`: Exact passing `pytest` count in isolated `.venv` (`numpy==1.26.4`) / Docker post-`ffa5900`?
  - `OQ-04`: Should `evidence.py` / `POST /api/v1/query` use `char_offset` `basis: "chunk"` or `basis: "document"`, and can `QA-014` be fixed without breaking existing tests? (`v1.1/QUESTIONS.md` #1).
  - Retrieval evaluation execution questions: `DecisionWorkflow` vs. `RAGPipeline` for freshness (`CMO_RETRIEVAL_EVALUATION/QUESTIONS.md` #1), domain isolation direction (#3), `mock` vs. `groq`/`gemini` (#4), and read-only runner for `query_set.csv` (#5).
- **Rupam:**
  - `OQ-03`: Confirm `REUSABLE AS-IS` vs. `ADAPTER NEEDED` vs. `GAP` status across the 10 CMO intelligence domains *(addressed in `CMO_CAPABILITY_REUSE_MATRIX.csv` and `CMO_INTELLIGENCE_DOMAIN_COVERAGE.md`)*.
- **Hariom:**
  - Freshness shape mismatch between `freshness.py` and `cmo_provenance_metadata.schema.json`, and MDU `v1.1` submission ownership (`v1.1/QUESTIONS.md` #3, #4).
- **Kavy / Platform Security / BIQOS Lead (`OQ-05`):**
  - Target ETA for TANTRA RS256 token issuance (`BLK-001`), Render PostgreSQL `MASTERDB_DATABASE_URL` (`BLK-002`), MDU schema registration (`BLK-004`), and BIQOS shared route assignment (`BLK-007`).

---

## 10. Evidence Index

- **Rupam Convergence Drafts (`CMO_V2_CONVERGENCE_RUPAM/`):** `CMO_INTELLIGENCE_ARCHITECTURE.md`, `CMO_CAPABILITY_REUSE_MATRIX.csv`, `CMO_INTELLIGENCE_DOMAIN_COVERAGE.md`, `CMO_GAPS_AND_RISKS_REGISTER.md`, `CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/intelligence_output.v1.1.schema.json`, `CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/MDU_REGISTRATION_PACKAGE.md`, `CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md`, `CMO_RETRIEVAL_EVALUATION/METRICS.md`, `CMO_RETRIEVAL_EVALUATION/query_set.csv`, `CMO_RETRIEVAL_EVALUATION/QUESTIONS.md`.
- **PO Convergence Specs (`CMO_V2_CONVERGENCE_PO/`):** `CMO_PRIORITISED_BACKLOG.csv`, `CMO_AUTHORITY_AND_APPROVAL_MATRIX.md`, `CMO_WORKFLOW_AND_STATE_CONTRACTS.md`, `CMO_PRODUCT_OPERATING_SPEC.md`, `CMO_DOMAIN_RESPONSIBILITY_MAP.md`, `PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`.
- **EOD Convergence & MDU Gates:** `CMO_V2_EOD_CONVERGENCE/07_BIQOS_CXO_INTEGRATION/INTEGRATION_MATRIX.md`, `CMO_V2_EOD_CONVERGENCE/00_EXECUTIVE_SUMMARY.md`, `evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md`, `docs/proposals/cmo_provenance_metadata.schema.json`.
- **Code & Config Referenced:** `src/evidence_rag/api/masterdb_client.py`, `src/evidence_rag/api/dependencies.py`, `src/evidence_rag/api/routes/auth.py`, `src/evidence_rag/api/routes/query.py`, `src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py`, `src/evidence_rag/api/cmo_store.py`, `src/evidence_rag/api/static/index.html`, `src/evidence_rag/record_store.py`, `src/evidence_rag/embeddings.py`, `src/evidence_rag/evidence.py`, `src/evidence_rag/freshness.py`, `src/evidence_rag/pipeline.py`, `src/evidence_rag/workflow.py`, `.github/workflows/cicd.yml`, `bhiv-cmo-agent-k8s/`.
