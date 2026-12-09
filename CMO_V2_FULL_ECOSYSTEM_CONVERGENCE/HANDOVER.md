Produced: 2026-12-09. Status: PROPOSED draft. Baseline: 2b7f264.

# CMO Agent V2 — Developer Handover

## 1. What This Is and What It Is Not
This is the handover guide for **CMO Agent V2**, an evidence-grounded decision-support API that retrieves policy/marketing documents, cites exact text spans, and abstains (`INSUFFICIENT_EVIDENCE`) when evidence is missing.

- **Not deployed:** Everything verified so far ran locally (`VERIFIED NON-PRODUCTION`).
- **Not live:** Nothing is `VERIFIED LIVE`. No production request, response, and trace ID has been captured from a deployed environment.

## 2. Where Everything Is
- **Repository:** `BHIV-Engineering-Exchange/bhiv-cmo-agent`
- **Active branch:** `feat/cmo-v2-convergence-po`
- **Key folders and files:**
  - `src/evidence_rag/`: Core Python package (retrieval, chunking, freshness, conflict detection, workflow state, FastAPI routes).
  - `tests/`: Automated unit, boundary, functional, regression, and security test suite.
  - `data/`: Local synthetic/test document corpus (`manifest.json` and `marketing_corpus/manifest.json`).
  - `CMO_V2_CONVERGENCE_RUPAM/`: Intelligence contracts (`v1.0.0`, `v1.1`, `v1.1.1`), domain coverage, retrieval evaluation, and phase 4 validation logs.
  - `CMO_V2_CONVERGENCE_PO/`: Product Owner specs, Journeys A/B/C, authority matrix, and open questions.
  - `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/`: Convergence evidence packet (`INTELLIGENCE_WORKFLOWS/`, `CMO_INTELLIGENCE_EVALUATION.md`, `HANDOVER.md`).

## 3. The Canonical Contract (`cmo.intelligence_output.v1.1.1`)
A **contract** is the strict JSON Schema that defines the required fields, types, and rules for every `/query` response.
- **Schema file:** `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`
- **Existing validator scripts:**
  - `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/validate_examples_v1_1_1.py` (validates the 3 schema example payloads).
  - `CMO_V2_CONVERGENCE_RUPAM/phase4_validation/validate_phase1_samples_v1_1_1.py` (validates real `/query` API sample payloads).
  - `src/evidence_rag/api/contract_validator.py` (runtime validator exposed at `/contracts/intelligence-output/validate`).

## 4. How to Reproduce the Test Baseline (`VERIFIED NON-PRODUCTION`)
- **Python & environment:** Use **Python 3.11.9** in a clean **venv** (isolated Python environment) outside the repo folder, with `numpy==1.26.4`.
- **Dependencies:** Install from `requirements.txt` (do **not** rely on `requirements.lock` alone — `requirements.lock` installs `numpy 2.4.6` and omits `fastapi` and `uvicorn`).
- **Proxy note:** If a local HTTP proxy exists on the machine, set `NO_PROXY=127.0.0.1,localhost` before running `pytest`; otherwise `test_masterdb_persistence_adapter_graceful_offline` receives HTTP `400` from the proxy instead of connection refused.
- **Recorded baseline at commit `42ba949`:** `229 collected, 228 passed, 1 failed` (`tests/functional/test_api_endpoints.py::test_masterdb_persistence_adapter_graceful_offline` failed due to local proxy; passes `1 passed` with `NO_PROXY=127.0.0.1,localhost`).

## 5. Known Defects and Owners (From Repo Files)
- **`POD-06` (`/query` schema version & runtime validation):** `/query` still emits `"v1.1.0"` in 4 places (`src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/routes/query.py`) and does not call `validate_intelligence_output` at runtime. **Owner:** Rhugved.
- **`CMO-P1-14` (Unbound `reviewer_identity`):** `reviewer_identity` / `signer_identity` is read from the request body instead of the verified JWT `sub` claim (`src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py`). **Owner:** Rhugved.
- **`GAP-22` (Benchmark provenance):** `6136be3` benchmark folder/remote provenance is `UNKNOWN`; `scripts/evaluate_cmo_marketing_reproducible.py` lacks `--queries`/`--output` flags. **Owner:** Rhugved.
- **`embedding_model.pkl`:** Uses `pickle` serialization (`src/evidence_rag/`). **Owner:** Rhugved.
- **Local `records.json` fallback:** `MasterDBPersistenceAdapter` falls back to local `records.json` (`src/evidence_rag/api/masterdb_client.py`). **Owner:** Rhugved / Kavy.

## 6. Integration Status by System
Copied from `BIQOS_SYSTEM_INTEGRATION_MATRIX.csv` (no statuses upgraded):

| System | Owner | Status |
| --- | --- | --- |
| `TANTRA` | Kavy | `BLOCKED` |
| `MASTERDB` | Kavy | `BLOCKED` |
| `PRANA` | Rukkaiya | `PROPOSED` |
| `Bucket` | Siddhesh | `PROPOSED` |
| `InsightFlow` | Vijay | `UNKNOWN` |
| `MANTRA` | Ashmit (source owner) | `UNKNOWN` |
| `YANTRA` | Ashmit (source owner) | `UNKNOWN` |
| `VAJRA` | Prakash | `PROPOSED` |
| `ARTHA` | Ashmit | `PROPOSED` |
| `MDU` | Nupur | `BLOCKED` |
| `Workflow Executor` | Rudra | `UNKNOWN` |
| `BIQOS` | `UNKNOWN` | `UNKNOWN` |
| `CXO Suite` | `UNKNOWN` | `UNKNOWN` |

## 7. Authority Boundaries That Must Not Change
- **Human approval gates:** Publishing, paid advertising, spend, vendor commitments, external communications, legal/brand-sensitive claims, and policy changes require explicit human approval.
- **No autonomous spend or publishing:** CMO cannot approve or execute its own material actions.
- **ARTHA read-only:** `ArthaClient` is `GET`-only (`cmo.artha_economics.v2`); no financial writes.
- **Real-world execution:** Permitted only through **Workflow Executor** (`UNKNOWN`).
- **No new schema without MDU:** Schema changes must go through MDU review (`CMO-P1-10`).
- **No parallel infrastructure:** Do not build a parallel RAG, vector DB, model gateway, identity system, event bus, dashboard shell, or evidence store.

## 8. Safe Working Rules
- Always check `git status` and `git branch` before making any change.
- Never run `git push --force`, `git reset --hard`, or `git clean`.
- Take a backup or work in a separate clone before any destructive step.

## 9. Open Questions by Owner
From `CMO_V2_CONVERGENCE_PO/PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`:
- **Rhugved (`OQ-01`):** Commit or branch-isolate uncommitted UI refactor (`static/css/`, `static/js/`) after adding `SIMULATED` badges.
- **Rupam Patne (`OQ-03`):** Confirm 10-domain coverage status (`REUSABLE AS-IS` vs `ADAPTER NEEDED` vs `GAP`).
- **Rupam / Rhugved (`OQ-04`):** Populate exact sentence/span quotes in `evidence.py` (`QA-014`).
- **Kavy / Platform Security / BIQOS Lead (`OQ-05`):** Target ETA for `BLK-001` (TANTRA RS256), `BLK-002` (MASTERDB), `BLK-004` (MDU), `BLK-007` (BIQOS).

## 10. Next Three Tasks
1. **Rupam:** Maintain intelligence evaluation, workflow grounding, and evidence packet (`VERIFIED NON-PRODUCTION`).
2. **Rhugved (or reassigned runtime owner):** Wire `v1.1.1` emission & runtime validation (`POD-06`), bind `reviewer_identity` to JWT (`CMO-P1-14`), and exercise first authenticated cross-system call.
3. **Pratik:** Confirm frozen journeys, cross-CXO expectations, and MDU submission (`CMO-P1-10` with Hariom).

## 11. Evidence Index
- `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/CMO_INTELLIGENCE_EVALUATION.md`
- `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/INTELLIGENCE_WORKFLOWS/EVIDENCE_AVAILABILITY_MATRIX.md`
- `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/INTELLIGENCE_WORKFLOWS/QUESTIONS_FOR_PRATIK.md`
- `CMO_V2_CONVERGENCE_PO/PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`
- `C:\Users\rupam\baseline\c42ba949\pytest_output_numpy1264.txt`
