<<<<<<< HEAD
Produced: 2026-12-10 (`VERIFIED NON-PRODUCTION`). Updated runtime baseline: `20dee93` (superseding Rupam's 2026-12-09 `2b7f264` draft).
=======
Produced: 2026-12-09. Status: PROPOSED draft. Baseline: 2b7f264.
Baseline updated 2026-12-10: canonical commit e1b9388 (Pratik). Text above was written at the earlier baseline. src, tests, configs, data and scripts are identical between 4313a66 and e1b9388.
>>>>>>> 1d8f7f7 (docs(day4): record 6/8 local abstention result, canonical commit e1b9388, stale lockfile, authorship of 09ace26 and stale schema_version notes)

# CMO Agent V2 — Developer & Operator Handover

## 1. What This Is and What It Is Not
This is the handover guide for **CMO Agent V2**, an evidence-grounded decision-support API (`evidence_rag`) that retrieves policy/marketing documents, cites exact chunk-basis text spans, abstains (`INSUFFICIENT_EVIDENCE`) when evidence is missing, enforces human approval gates, and exposes fail-closed adapters for the shared BHIV ecosystem.

- **Environment Truth (`VERIFIED NON-PRODUCTION`):** All checks, API samples (`23` calls), PRANA telemetry captures (`14` events), and Journeys A/B/C tests ran locally/in-process.
- **Not Live / Not Deployed (`BLOCKED`):** Nothing is `VERIFIED LIVE`. Remote deployment targets, Docker Hub / SSH CI secrets, and external platform API keys/URLs remain unprovisioned (tracked in `KNOWN_GAPS_AND_BLOCKERS.md` and `DEPLOYMENT_PROOF/DEPLOYMENT_STATUS.md`).

---

## 2. Where Everything Is
- **Repository:** `BHIV-Engineering-Exchange/bhiv-cmo-agent` / `Rupam072006/evidence-grounded-rag`
- **Active Branch:** `feat/cmo-v2-convergence-po`
- **Key Folders and Runtime Modules:**
  - `src/evidence_rag/`: Core retrieval, chunking, freshness, conflict detection, workflow state, and FastAPI application (`app.py`).
  - `src/evidence_rag/api/routes/`:
    - `query.py`: `/api/v1/query` emitting `schema_version="v1.1.1"` with runtime `validate_intelligence_output` enforcement (`POD-06`).
    - `proposals.py` & `governance.py`: Human approval gates with JWT `sub` binding when RS256/JWKS verified (`CMO-P1-14`), `422` placeholder reviewer rejection, and `409` duplicate replay guard.
    - `cmo_ops.py` & `cmo_ops_store.py`: Campaign planning (`/planning/campaigns`), content briefs (`/content/briefs`), channel calendar (`/calendar/entries`), internal tasks (`/tasks`), and cross-CXO exchange (`/cxo/exchange`).
    - `contracts.py`, `prana_client.py`, `ecosystem_clients.py`, `integrations.py`: Contracts API, PRANA telemetry, Bucket, InsightFlow, VAJRA, Niyantran Workflow Executor (gated `403` by default), and `/api/v1/integrations/status`.
    - `artha_client.py` & `masterdb_client.py`: Strictly read-only ARTHA client (`403` on writes) and MASTERDB REST adapter (`cap-cmo-marketing-intelligence`).
    - `security.py`: TANTRA RS256 / JWKS JWT verification + dev fallback (`identity_bound=false`).
  - `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/`: Evidence packet (`CMO_RUNTIME_REPORT.md`, `CXO_INTEGRATION_MATRIX.csv`, `BIQOS_SYSTEM_INTEGRATION_MATRIX.csv`, `TEST_RESULTS/`, `APPROVAL_AND_SECURITY_TESTS/`, `API_REQUEST_RESPONSE_SAMPLES/`, `EXECUTION_TRACES/`, `DEPLOYMENT_PROOF/`, `KNOWN_GAPS_AND_BLOCKERS.md`, `EOD_DAY3_RHUGVED.md`).

---

<<<<<<< HEAD
## 3. Canonical Intelligence Contract (`cmo.intelligence_output.v1.1.1`)
- **Schema File:** `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`
- **Runtime Enforcement:** `src/evidence_rag/api/contract_validator.py` runs inside `/api/v1/query` (`query.py`) and is exposed at `/api/v1/contracts/intelligence-output/validate`. Validation failure returns a structured error object with `confidence: null`.
- **Standalone Validators:** `validate_examples_v1_1_1.py` (`3/3`) and `validate_phase1_samples_v1_1_1.py` (`3/3`).

---
=======
## 4. How to Reproduce the Test Baseline (`VERIFIED NON-PRODUCTION`)
- **Python & environment:** Use **Python 3.11.9** in a clean **venv** (isolated Python environment) outside the repo folder, with `numpy==1.26.4`.
- **Dependencies:** Install from `requirements.txt` (do **not** rely on `requirements.lock` alone — `requirements.lock` installs `numpy 2.4.6` and omits `fastapi` and `uvicorn`; confirmed stale by Pratik 2026-12-10; install `numpy==1.26.4` and `requirements.txt`, as the `Dockerfile` and CI do).
- **Proxy note:** If a local HTTP proxy exists on the machine, set `NO_PROXY=127.0.0.1,localhost` before running `pytest`; otherwise `test_masterdb_persistence_adapter_graceful_offline` receives HTTP `400` from the proxy instead of connection refused.
- **Recorded baseline at commit `42ba949`:** `229 collected, 228 passed, 1 failed` (`tests/functional/test_api_endpoints.py::test_masterdb_persistence_adapter_graceful_offline` failed due to local proxy; passes `1 passed` with `NO_PROXY=127.0.0.1,localhost`).
- **Canonical baseline (Pratik, 2026-12-10):** `e1b9388`; `219` at `1961bb5`; `228` of `229` at `42ba949` (Rupam); `229` of `229` at `e1b9388` `REPORTED` by Pratik.

## 5. Known Defects and Owners (From Repo Files)
- **`POD-06` (`/query` schema version & runtime validation):** `/query` still emits `"v1.1.0"` in 4 places (`src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/routes/query.py`) and does not call `validate_intelligence_output` at runtime. **Owner:** Rhugved.
  - **Update:** Fixed in `09ace26` (`PO-DEF-01`); `8` of `8` local responses emit `v1.1.1`. Runtime validation on `/query` (`POD-06`) is still open. `09ace26` was authored by `RupamPatne07` and changes `src/evidence_rag/api/routes/query.py`, `api/schemas.py` and `generation.py` (Rhugved's module) plus `tests/regression/test_phase1_convergence_alignment.py`. Rhugved was on leave. Rhugved's review is pending. Pratik's commit `4313a66` reports the fixes as verified; written authorization for the `src` edit: `UNKNOWN`.
  - **History note:** `EOD_DAY1_RUPAM.md` line 35 says `/query` emits `v1.1.0`. That was true on Day 1 and is kept as history.
- **`CMO-P1-14` (Unbound `reviewer_identity`):** `reviewer_identity` / `signer_identity` is read from the request body instead of the verified JWT `sub` claim (`src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py`). **Owner:** Rhugved.
- **`GAP-22` (Benchmark provenance):** `6136be3` benchmark folder/remote provenance is `UNKNOWN`; `scripts/evaluate_cmo_marketing_reproducible.py` lacks `--queries`/`--output` flags. **Owner:** Rhugved.
- **`embedding_model.pkl`:** Uses `pickle` serialization (`src/evidence_rag/`). **Owner:** Rhugved.
- **Local `records.json` fallback:** `MasterDBPersistenceAdapter` falls back to local `records.json` (`src/evidence_rag/api/masterdb_client.py`). **Owner:** Rhugved / Kavy.
>>>>>>> 1d8f7f7 (docs(day4): record 6/8 local abstention result, canonical commit e1b9388, stale lockfile, authorship of 09ace26 and stale schema_version notes)

## 4. How to Run, Reproduce Tests & Debug (`VERIFIED NON-PRODUCTION`)
- **Python Environment:** Python `3.11.9` in `.venv` (`numpy==1.26.4`). Install dependencies from `requirements.txt` (not `requirements.lock` alone).
- **Proxy Note:** If a local HTTP proxy intercepts loopback traffic, set `NO_PROXY=127.0.0.1,localhost`.
- **Run Full Pytest Suite (`243 passed in 17.85s`):**
  ```powershell
  .\.venv\Scripts\python.exe -m pytest tests/ -v --tb=short
  ```
- **Run Integrated Journeys A/B/C & Failure Suite (`4 passed in 1.21s`):**
  ```powershell
  .\.venv\Scripts\python.exe -m pytest tests/functional/test_convergence_journeys_and_failure_suite.py -v --tb=short
  ```
- **Run Reproducible Retrieval Benchmarks (14Q Built-in & 26Q Convergence CSV):**
  ```powershell
  .\.venv\Scripts\python.exe scripts\evaluate_cmo_marketing_reproducible.py --output CMO_V2_FULL_ECOSYSTEM_CONVERGENCE\TEST_RESULTS\benchmark_14q_eval.json
  .\.venv\Scripts\python.exe scripts\evaluate_cmo_marketing_reproducible.py --queries CMO_V2_CONVERGENCE_RUPAM\CMO_RETRIEVAL_EVALUATION\query_set.csv --output CMO_V2_FULL_ECOSYSTEM_CONVERGENCE\TEST_RESULTS\benchmark_26q_eval.json
  ```
- **Local FastAPI Launch & Health Probe:**
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn evidence_rag.api.app:app --host 127.0.0.1 --port 8001
  # Probe GET http://127.0.0.1:8001/api/v1/health and GET http://127.0.0.1:8001/api/v1/integrations/status
  ```

---

## 5. Deploy & Rollback Runbook
1. **Configuration (`.env` from `.env.example`):**
   - Never commit `.env` or private keys.
   - Keep `CMO_EXECUTION_ENABLED=false` (returns `403` on `/api/v1/execution/execute`) and `ARTHA_READ_ONLY=true` unless an explicit MDU/PO contract authorizes otherwise.
   - Configure `AUTH_STRICT_RS256=true` + `AUTH_JWKS_URL` / `AUTH_JWT_PUBLIC_KEY` and platform URLs/keys (`MASTERDB_URL`, `PRANA_API_KEY`, `BUCKET_API_KEY`, `INSIGHTFLOW_URL`, `INSIGHTFLOW_TOKEN`, `VAJRA_TANTRA_SECRET`, `TANTRA_EXECUTION_KEY`) before staging/production launch.
2. **Compose & CI Validation:**
   - Verified locally (`DEPLOYMENT_PROOF/docker_compose_validation_output.txt`): `docker compose config --quiet` (exit `0`) and `docker compose -f docker-compose.production.template.yml config --quiet` (exit `0`).
   - Deploy script: `bash scripts/deploy.sh` (see `CMO_DEPLOYMENT_GUIDE.md` for Docker/VM steps).
3. **Rollback Procedure:**
   - **CI/CD VM Rollback (`.github/workflows/cicd.yml`):** On `deploy` failure, the `Rollback on deployment failure` job automatically reads the last `SUCCESS` / `ROLLBACK_SUCCESS` / `BASELINE` 7-char SHA from `docs/RELEASE_HISTORY.md`, rewrites `docker-compose.production.yml`, runs `docker compose -f docker-compose.production.yml up -d --remove-orphans`, verifies `cmo-agent-api-prod` + `http://127.0.0.1:8035/health`, and logs `ROLLBACK_SUCCESS` or `ROLLBACK_FAILED`.
   - **Manual Emergency Rollback:** Stop runtime actions by setting `CMO_EXECUTION_ENABLED=false` and `ARTHA_READ_ONLY=true`, revert container tag to last known good SHA, or run `docker compose -f docker-compose.production.yml down`.

<<<<<<< HEAD
---
=======
## 8. Safe Working Rules
- Always check `git status` and `git branch` before making any change.
- Never run `git push --force`, `git reset --hard`, or `git clean`.
- Take a backup or work in a separate clone before any destructive step.
- Commits `c4f180b` and `e1b9388` say `'(local, not pushed)'` in their messages but are pushed. Do not amend them.
- `logs/rag_system.log` is tracked and changes when the app runs. Never stage it.
>>>>>>> 1d8f7f7 (docs(day4): record 6/8 local abstention result, canonical commit e1b9388, stale lockfile, authorship of 09ace26 and stale schema_version notes)

## 6. Current Runtime Defects, Blockers & Integration Status
- **Closed Locally (`VERIFIED NON-PRODUCTION` at `5da638b` / `20dee93`):**
  - `POD-06`: `/query` emits `"v1.1.1"` and validates runtime output (`confidence: null` on error/abstention).
  - `CMO-P1-14`: JWT `sub` identity binding implemented in `proposals.py` / `governance.py` (`identity_bound=false` flagged in dev fallback).
  - `GAP-22`: `--queries` & `--output` flags added to `scripts/evaluate_cmo_marketing_reproducible.py` (`5da638b` -> `20dee93` recorded in repo).
  - Ecosystem adapters (`TANTRA`, `MASTERDB`, `PRANA`, `Bucket`, `InsightFlow`, `VAJRA`, `ARTHA`, `Niyantran`, `CXO Suite`) wired & locally tested (`64` security/integration tests + `4` journey tests).
- **Still Open / External Blockers (`BLOCKED` / `UNKNOWN`):**
  - Live credentials & hosts: `BLK-001` (TANTRA Dev URL/token), `BLK-002` / `GAP-24` (MASTERDB Dev URL & Phase 2 `WorkflowRecord`), `GAP-25` (`PRANA_API_KEY`), Bucket credentials, InsightFlow URL/token, VAJRA secret, ARTHA scoped `viewer` token, `TANTRA_EXECUTION_KEY`, `CMO-P1-10` / `BLK-004` (MDU registration), remote CXO webhooks, and live web research path.
  - Known technical items inherited from baseline: `embedding_model.pkl` uses `pickle` serialization (`src/evidence_rag/`); `MasterDBPersistenceAdapter` keeps local `records.json` fallback (`GAP-23` Phase 1 Option C).

---

## 7. Authority Boundaries (Do Not Bypass)
- **Human approval gates:** Publishing, paid advertising, spend, vendor commitments, external communications, legal/brand-sensitive claims, and policy changes require human sign-off (`AWAITING_APPROVAL` hard-stop).
- **ARTHA read-only:** `ArthaClient` is `GET`-only (`cmo.artha_economics.v2`); writes return `403`.
- **Workflow Executor gate:** External execution routes strictly through Niyantran (`CMO_EXECUTION_ENABLED=false` default `403`).
- **Safe Git rules:** Never run `git push --force`, `git reset --hard`, or `git clean`; keep `.env` secrets untracked.
