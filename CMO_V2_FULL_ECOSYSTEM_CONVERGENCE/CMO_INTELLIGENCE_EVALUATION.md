Produced: 2026-12-09. Status: PROPOSED draft. Results marked REPORTED were not run by Rupam. Baseline: f1c1ee0.
Baseline updated 2026-12-10: canonical commit e1b9388 (Pratik). Text above was written at the earlier baseline. src, tests, configs, data and scripts are identical between 4313a66 and e1b9388.

# CMO Intelligence Evaluation

## 1. Purpose and Scope
This document records the evaluation baseline for CMO Agent V2's intelligence layer against the Phase 1 acceptance thresholds (`POD-12`).

**What this file does NOT claim:**
- No live online research (`BLOCKED`).
- No production readiness (`VERIFIED LIVE` is not claimed for any metric).
- Nothing is deployed.

## 2. Thresholds (`POD-12`, Pratik, 2026-12-07)
- **Abstention Accuracy:** `100%`
- **Mean Recall@4:** `>= 90%`
- **Citation Structural Validity:** `100%`
- **Domain Isolation (`ISO-02`, bidirectional):** `100%`

## 3. Results Against Thresholds

| Metric | Threshold | Result | Who ran it | Commit and environment | Status | Evidence file |
| --- | --- | --- | --- | --- | --- | --- |
| Mean Recall@4 | `>= 90%` | `1.0` (14-query benchmark) | Rhugved | `6136be3` (stated in report), `Python 3.11.9`; git remote and folder `UNKNOWN` (log paths show `evidence-grounded-rag`) | `REPORTED` (provenance `UNKNOWN`) | `evidence_packet/CMO_RUNTIME_INTEGRATION_REPORT.md` |
| Citation Structural Validity | `100%` | `1.0` (14-query benchmark) | Rhugved | `6136be3` (stated in report), `Python 3.11.9`; git remote and folder `UNKNOWN` | `REPORTED` (provenance `UNKNOWN`) | `evidence_packet/CMO_RUNTIME_INTEGRATION_REPORT.md` |
| Domain Isolation (14-query) | `100%` | `1.0` (14-query benchmark) | Rhugved | `6136be3` (stated in report), `Python 3.11.9`; git remote and folder `UNKNOWN` | `REPORTED` (provenance `UNKNOWN`) | `evidence_packet/CMO_RUNTIME_INTEGRATION_REPORT.md` |
| Abstention Accuracy | `100%` | No result (`status_accuracy` `1.0` includes abstention cases but is not the same metric) | — | — | `UNKNOWN` | `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/METRICS.md` |
| Abstention Accuracy (8 of 12 gap queries) | `100%` | `6/8` (`75%`) `INSUFFICIENT_EVIDENCE`; `2/8` `ANSWERED` (`GAP-COMP-02`, `GAP-PROD-02`) | Rupam | `4313a66` (in-process TestClient, dev token, not TANTRA, not live research) | `VERIFIED NON-PRODUCTION` | `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/LIVE_RESEARCH_EVIDENCE/RUN_RECORD.md` |

Local abstention capture, Rupam, 8 queries, commit `4313a66` (in-process TestClient, dev token, not a TANTRA token, not live research): `6` of `8` returned `INSUFFICIENT_EVIDENCE` (`75%`); `2` returned `ANSWERED` (`GAP-COMP-02` `0.2796` `TRC-QRY-20261209-61896D3D` citing `DOC-MKT-001`, `DOC-MKT-004`, `DOC-MKT-003` — does not address the question: `"Competitor Trademark Bidding: Prohibited across all paid search ad networks"`; `GAP-PROD-02` `0.2912` `TRC-QRY-20261209-D6613E25` citing `DOC-MKT-001`, `DOC-MKT-002` — does not address the question: `"driving a 25% increase in sales-qualified enterprise leads (SQLs)"`). The `PO-DEF-06` guard present in `4313a66` did not block these two queries. Whether the sufficiency floor allowed them through: `UNKNOWN` (not investigated). Against the `100%` threshold (`POD-12`): not met on this local run. Status: `VERIFIED NON-PRODUCTION`. This is `8` of the `12` proposed queries and does not replace the full run. Full Abstention Accuracy and `ISO-02` stay `UNKNOWN`.
| Bidirectional Domain Isolation (`ISO-02`) | `100%` | Not run (part of 12 proposed queries) | — | — | `UNKNOWN` | `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv` |

## 4. Rupam's Own Runs (`VERIFIED NON-PRODUCTION`)
- **Pytest baseline at commit `42ba949`:** `Python 3.11.9`, `numpy 1.26.4`, clean venv outside repo (`C:\Users\rupam\baseline\c42ba949`): `229 collected, 228 passed, 1 failed`. The single failure is `test_masterdb_persistence_adapter_graceful_offline` (`tests/functional/test_api_endpoints.py`), caused by a local proxy returning HTTP `400`; it passes (`1 passed`) with `NO_PROXY=127.0.0.1,localhost`. Raw log: `C:\Users\rupam\baseline\c42ba949\pytest_output_numpy1264.txt`. Status: `VERIFIED NON-PRODUCTION`.
- **Pytest baseline at commit `1961bb5`:** `Python 3.11.9`, clean venv outside repo (`C:\Users\rupam\baseline\c1961bb5`): `219 collected, 218 passed, 1 failed` (same proxy cause). Raw log: `C:\Users\rupam\baseline\c1961bb5\pytest_output.txt`. Status: `VERIFIED NON-PRODUCTION`.
- **Canonical commit per Pratik (message of 2026-12-10):** `e1b9388`. The `219` passed run was at `1961bb5`. Pratik reports `62` passed and `229` of `229` at `e1b9388`: `REPORTED`, not reproduced by Rupam. Rupam's own run: `228` of `229` at `42ba949`, `229` of `229` with `NO_PROXY`. Code in `src`, `tests`, `configs`, `data` and `scripts` is identical between `4313a66` and `e1b9388`.
- **Update (2026-12-11, `origin/feat/cmo-v2-convergence-po` `3201d18`):** `26Q` benchmark (`benchmark_26q_eval.json`) `REPORTED` by Rhugved: `abstention_accuracy=0.6923` (`9/13`), `mean_recall_at_4=0.9231`, failing IDs `GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, `GAP-REP-02`, plus `ISO-01` (`ANSWERED` -> `INSUFFICIENT_EVIDENCE`). `242 passed` `REPORTED` in `TEST_RESULTS/full_pytest_raw_output.txt` (no commit hash in file; cited as `93c7fad`). Pratik's verdict in `3201d18`: `NOT ACCEPTED`. Samples in `API_REQUEST_RESPONSE_SAMPLES/` are wrapped envelopes (`response.body` validated `2/2` `PASS` in `phase5_validation`). `EXECUTION_TRACES/trace_index.json` shows `23` `http_calls` and `14` `prana_events_emitted` (`9` sample files vs `23` calls: `UNKNOWN`).
- **Contract validation (`cmo.intelligence_output.v1.1.1`):**
  - Schema examples: `3/3` passed. Raw log: `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/validation_output_v1_1_1.txt`. Status: `VERIFIED NON-PRODUCTION`.
  - Real `/query` samples: `3/3` passed; 1 dashboard trace `SHAPE UNCLEAR`. Raw log: `CMO_V2_CONVERGENCE_RUPAM/phase4_validation/validation_output_phase4_v1_1_1.txt`. Status: `VERIFIED NON-PRODUCTION`.

## 5. Domain Coverage
Corpus documents tagged synthetic/test support workflow tests only, not real business decisions (`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/INTELLIGENCE_WORKFLOWS/EVIDENCE_AVAILABILITY_MATRIX.md`). Live search is `BLOCKED`.

| # | CMO Domain | Corpus Documents | Status |
| --- | --- | --- | --- |
| 1 | Market | `DOC-MKT-001`, `DOC-MKT-003`, `DOC-021`, `DOC-022` | `VERIFIED NON-PRODUCTION` |
| 2 | Customer | None | `GAP` |
| 3 | Competitor | None | `GAP` |
| 4 | Brand | `DOC-MKT-004` (compliance/brand safety only) | `VERIFIED NON-PRODUCTION` |
| 5 | Product | None | `GAP` |
| 6 | GTM | None | `GAP` |
| 7 | Growth / Demand | `DOC-021`, `DOC-023`, `DOC-MKT-001` | `VERIFIED NON-PRODUCTION` |
| 8 | Channel | `DOC-MKT-002`, `DOC-MKT-003`, `DOC-MKT-004`, `DOC-022`–`DOC-026` | `VERIFIED NON-PRODUCTION` |
| 9 | Reputation | None | `GAP` |
| 10 | Opportunity / Threat | None | `GAP` |

## 6. The 12 Proposed Queries
- **Status:** Not run (`UNKNOWN`).
- **Reason:** `scripts/evaluate_cmo_marketing_reproducible.py` has no `--queries` or `--output` option and overwrites a tracked results file.
- **Owner:** Rhugved (on leave per Rupam's update of 2026-12-09, not a repo file).

## 7. Known Defects in the Intelligence Layer
- **`POD-06` (`/query` schema version & runtime validation):** `/query` still emits `schema_version="v1.1.0"` and does not validate against `v1.1.1` at runtime (`src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/routes/query.py`).
  - **Update:** Fixed in `09ace26` (`PO-DEF-01`); `8` of `8` local responses emit `v1.1.1`. Runtime validation on `/query` (`POD-06`) is still open.
  - **Authorship note:** `09ace26` was authored by `RupamPatne07` and changes `src/evidence_rag/api/routes/query.py`, `api/schemas.py` and `generation.py` (Rhugved's module) plus `tests/regression/test_phase1_convergence_alignment.py`. Rhugved was on leave. Rhugved's review is pending. Pratik's commit `4313a66` reports the fixes as verified; written authorization for the `src` edit: `UNKNOWN`.
- **`CMO-P1-14` (Unbound `reviewer_identity`):** `reviewer_identity` / `signer_identity` is validated from the request body rather than bound to the JWT `sub` claim (`src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py`).
- **`embedding_model.pkl`:** Uses `pickle` serialization (`src/evidence_rag/`).
- **Local `records.json` fallback:** `MasterDBPersistenceAdapter` falls back to local `records.json` (`src/evidence_rag/api/masterdb_client.py`).

## 8. Next Steps by Owner
- **Rhugved:** Add `--queries` and `--output` flags to `scripts/evaluate_cmo_marketing_reproducible.py`; confirm `6136be3` benchmark provenance (`GAP-22`); update `/query` to emit `"v1.1.1"` and validate at runtime (`POD-06`); bind `reviewer_identity` to JWT claims (`CMO-P1-14`).
- **Hariom Upadhyay & Pratik Bhuwad:** Submit `cmo.intelligence_output.v1.1.1` to MDU (`CMO-P1-10`).
- **Rupam Patne:** Maintain intelligence evaluation & workflow grounding evidence (`VERIFIED NON-PRODUCTION`).

## 9. Evidence Index
- `evidence_packet/CMO_RUNTIME_INTEGRATION_REPORT.md`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/CMO_RETRIEVAL_EVALUATION.md`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/METRICS.md`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/validation_output_v1_1_1.txt`
- `CMO_V2_CONVERGENCE_RUPAM/phase4_validation/validation_output_phase4_v1_1_1.txt`
- `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/INTELLIGENCE_WORKFLOWS/EVIDENCE_AVAILABILITY_MATRIX.md`
- `C:\Users\rupam\baseline\c42ba949\pytest_output_numpy1264.txt`
- `C:\Users\rupam\baseline\c1961bb5\pytest_output.txt`
- `src/evidence_rag/api/schemas.py`
- `src/evidence_rag/api/routes/query.py`
- `src/evidence_rag/api/routes/proposals.py`
- `src/evidence_rag/api/routes/governance.py`
- `src/evidence_rag/api/masterdb_client.py`
