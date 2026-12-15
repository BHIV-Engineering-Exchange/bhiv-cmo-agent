Produced: 2026-12-10 (`VERIFIED NON-PRODUCTION`). Updated runtime baseline: `be9678a` / `49d8fa1` (incorporating Rupam's `2026-12-10` `d1311d1` and `2026-12-11` `6feebd4` notes; superseding `2b7f264`).
Canonical baseline note: `e1b9388` (Pratik) prior to `5da638b` -> `20dee93` -> `be9678a` convergence commits.

# CMO Agent V2 — Developer & Operator Handover

## 1. What This Is and What It Is Not
This is the handover guide for **CMO Agent V2**, an evidence-grounded decision-support API (`evidence_rag`) that retrieves policy/marketing documents, cites exact chunk-basis text spans, abstains (`INSUFFICIENT_EVIDENCE`) when evidence is missing, enforces human approval gates, and exposes fail-closed adapters for the shared BHIV ecosystem.

- **Environment Truth (`VERIFIED NON-PRODUCTION` / `SIMULATED`):** All CMO runtime checks, API samples (`23` calls), and Journeys A/B/C tests ran locally/in-process; external upstream integrations (`PRANA`, `Bucket`, `InsightFlow`, `VAJRA`, `ARTHA`, `Workflow Executor`, `MASTERDB`, `TANTRA`, `CXO`) are `SIMULATED` (via `MockTransport` / fail-closed probes) or `BLOCKED`.
- **Not Live / Not Deployed (`BLOCKED`):** Nothing is `VERIFIED LIVE`. Remote deployment targets (`main`-branch CI SSH deploy only), Docker Hub / SSH CI secrets, and external platform API keys/URLs remain unprovisioned (tracked in `KNOWN_GAPS_AND_BLOCKERS.md` and `DEPLOYMENT_PROOF/DEPLOYMENT_STATUS.md`).

---

## 2. Where Everything Is
- **Repository:** `https://github.com/BHIV-Engineering-Exchange/bhiv-cmo-agent.git` (`git remote -v` aligned directly to `BHIV-Engineering-Exchange/bhiv-cmo-agent`)
- **Active Branch:** `feat/cmo-v2-convergence-po`
- **Key Folders and Runtime Modules:**
  - `src/evidence_rag/`: Core retrieval (`retrieval.py`), chunking, freshness, generation (`generation.py`), conflict detection, workflow state, and FastAPI application (`app.py`).
  - `src/evidence_rag/api/routes/`:
    - `query.py`: `/api/v1/query` emitting `schema_version="v1.1.1"` with runtime `validate_intelligence_output` enforcement (`POD-06`).
    - `proposals.py` & `governance.py`: Human approval gates with JWT `sub` binding when RS256/JWKS verified (`CMO-P1-14`), `422` placeholder reviewer rejection, and `409` duplicate replay guard.
    - `cmo_ops.py` & `cmo_ops_store.py`: Campaign planning (`/planning/campaigns`), content briefs (`/content/briefs`), channel calendar (`/calendar/entries`), internal tasks (`/tasks`), and cross-CXO exchange (`/cxo/exchange`).
    - `contracts.py`, `prana_client.py`, `ecosystem_clients.py`, `integrations.py`: Contracts API, PRANA telemetry, Bucket, InsightFlow, VAJRA, Niyantran Workflow Executor (gated `403` by default), and `/api/v1/integrations/status`.
    - `artha_client.py` & `masterdb_client.py`: Strictly read-only ARTHA client (`403` on writes) and MASTERDB REST adapter (`cap-cmo-marketing-intelligence`).
    - `security.py`: TANTRA RS256 / JWKS JWT verification + dev fallback (`identity_bound=false`).
  - `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/`: Evidence packet (`CMO_RUNTIME_REPORT.md`, `CXO_INTEGRATION_MATRIX.csv`, `BIQOS_SYSTEM_INTEGRATION_MATRIX.csv`, `TEST_RESULTS/`, `APPROVAL_AND_SECURITY_TESTS/`, `API_REQUEST_RESPONSE_SAMPLES/`, `EXECUTION_TRACES/`, `DEPLOYMENT_PROOF/`, `KNOWN_GAPS_AND_BLOCKERS.md`, `EOD_DAY3_RHUGVED.md`).

---

## 3. Canonical Intelligence Contract (`cmo.intelligence_output.v1.1.1`)
- **Schema File:** `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`
- **Runtime Enforcement:** `src/evidence_rag/api/contract_validator.py` runs inside `/api/v1/query` (`query.py`) and is exposed at `/api/v1/contracts/intelligence-output/validate`. Validation failure returns a structured error object with `confidence: null`.
- **Standalone Validators:** `validate_examples_v1_1_1.py` (`3/3`) and `validate_phase1_samples_v1_1_1.py` (`3/3`).

---
### Baseline & Defect History (`1d8f7f7`, `3201d18`, `49d8fa1`)
- **Historical baselines:** `219` at `1961bb5`; `228/229` at `42ba949` (Rupam); `229/229` at `e1b9388` (Pratik); `242` at `20dee93`/`93c7fad` (26Q abstention `0.6923`, Pratik verdict `NOT ACCEPTED` in `3201d18`); `243/243` + `13/13` POD-12 abstention at `be9678a` / `49d8fa1`.
- **History note:** `EOD_DAY1_RUPAM.md` line 35 says `/query` emits `v1.1.0`; updated in `09ace26` (`PO-DEF-01`, reviewed/confirmed by Rhugved) and `5da638b` (`POD-06` runtime validation).

## 4. How to Run, Reproduce Tests & Debug (`VERIFIED NON-PRODUCTION`)
- **Python Environment:** Use **Python 3.11.9** in a clean **venv** (`numpy==1.26.4` in Docker/CI). `requirements.lock` was regenerated on 2026-12-12 (`GAP-26` closed) and `requirements.txt` remains the canonical cross-platform dependency manifest.
- **Proxy Note:** If a local HTTP proxy intercepts loopback traffic, set `NO_PROXY=127.0.0.1,localhost` before running `pytest` (otherwise `test_masterdb_persistence_adapter_graceful_offline` receives proxy HTTP `400`).
- **Tracked Log Note (`GAP-28` closed):** `logs/rag_system.log` was untracked via `git rm --cached logs/rag_system.log` and remains ignored via `.gitignore`.
- **Historical Baseline Trail:** `219` at `1961bb5`; `228/229` at `42ba949` (Rupam); `229/229` at `e1b9388` (Pratik); `242/242` at `20dee93` / `93c7fad`; `243/243` + `26/26` benchmark at `be9678a` / `e7fe7d2`; `244/244` at `aee6227`; `246/246` on `2026-12-12`; `origin/main` PR #1 merged at `d70e2f4`; **`248/248` (`57/57` security/approval/convergence) + live Uvicorn HTTP workflow & PRANA `/replay` DB verification on `2026-12-14`** (`CMO_RUNTIME_CONNECTIVITY_DELIVERABLE.md`, `live_runtime_workflow_e2e.json`).
- **Run Full Pytest Suite (`248 passed in 121.53s`):**
  ```powershell
  .\.venv\Scripts\python.exe -m pytest tests -v --tb=short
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
   - Configure `AUTH_STRICT_RS256=true` + `AUTH_JWKS_URL` / `AUTH_JWT_PUBLIC_KEY`, platform URLs/keys (`MASTERDB_URL`, `PRANA_API_KEY`, `BUCKET_API_KEY`, `INSIGHTFLOW_URL`, `INSIGHTFLOW_TOKEN`, `VAJRA_TANTRA_SECRET`, `TANTRA_EXECUTION_KEY`), and `CXO_ENDPOINTS_JSON` / `CXO_API_KEY` before staging/production launch.
2. **Compose & CI Validation:**
   - Verified locally (`DEPLOYMENT_PROOF/docker_compose_validation_output.txt`): `docker compose config --quiet` (exit `0`) and `docker compose -f docker-compose.production.template.yml config --quiet` (exit `0`).
   - CI VM deployment in `.github/workflows/cicd.yml` triggers on `main` branch only.
   - Deploy script: `bash scripts/deploy.sh` (see `CMO_DEPLOYMENT_GUIDE.md`).
3. **Rollback Procedure:**
   - **CI/CD VM Rollback (`.github/workflows/cicd.yml`):** On `deploy` failure, the `Rollback on deployment failure` job automatically reads the last `SUCCESS` / `ROLLBACK_SUCCESS` / `BASELINE` 7-char SHA from `docs/RELEASE_HISTORY.md`, rewrites `docker-compose.production.yml`, runs `docker compose -f docker-compose.production.yml up -d --remove-orphans`, verifies `cmo-agent-api-prod` + `http://127.0.0.1:8035/health`, and logs `ROLLBACK_SUCCESS` or `ROLLBACK_FAILED`.
   - **Manual Emergency Rollback:** Stop runtime actions by setting `CMO_EXECUTION_ENABLED=false` and `ARTHA_READ_ONLY=true`, revert container tag to last known good SHA, or run `docker compose -f docker-compose.production.yml down`.

---

## 6. Current Runtime Defects, Blockers & Integration Status
- **Commit `09ace26` Review Confirmation:** Reviewed by Rhugved on 2026-12-11 (`RupamPatne07` edit to `schemas.py`, `query.py`, `generation.py`, `test_phase1_convergence_alignment.py` for `PO-DEF-01` `v1.1.1` & `PO-DEF-06` abstention guard) — approved and superseded cleanly by `5da638b` (runtime validator) and `be9678a` (`13/13` POD-12 abstention closure).
- **Closed Locally (`VERIFIED NON-PRODUCTION` at `5da638b` / `20dee93` / `be9678a` / `e7fe7d2` / `aee6227`):**
  - `POD-06`: `/query` emits `"v1.1.1"` and validates runtime output (`confidence: null` on error/abstention).
  - `CMO-P1-14`: JWT `sub` identity binding implemented in `proposals.py` / `governance.py` (`identity_bound=false` flagged in dev fallback).
  - `GAP-22`, `GAP-26`, `GAP-27`, `GAP-28`, `GAP-32`: `--queries`/`--output` flags added; `26Q` benchmark closed to `26/26` (`13/13` POD-12 abstention & `ISO-01` routed); `requirements.lock` regenerated; `logs/rag_system.log` untracked; remote URL aligned.
  - Ecosystem adapters + `CXOReceiverClient` wired locally (`68` security/integration tests + `4` journey tests).
  - **VAJRA (`VERIFIED LIVE`):** Live `POST /api/governance/canonical-digest` (`200 OK`, `TRC-VJR-LIVE-DIG-01`, `TRC-20261214-A7F4BD31`) & `POST /api/v1/permission/check` (`403 DENY`, `TRC-VJR-LIVE-CHK-01`) captured in `live_vajra_and_artha_probes.json` & `live_runtime_workflow_e2e.json`.
  - **PRANA (`TIMEOUT` on sync ingest / `VERIFIED_IN_PRANA_DB` via replay):** Updated `25`-char `PRANA_API_KEY` resolved `401 Unauthorized` on `2026-12-14`; MongoDB persistence verified via `GET /api/v1/integrations/prana/replay/TRC-20261214-A7F4BD31` (`200 OK`), while sync downstream forwarding to Karma/Bucket still triggers client `TIMEOUT` at `2.0s` (**Rukkaiya**, `GAP-25`).
  - **Bucket (`BLOCKED` `TIMEOUT` `2026-12-14` / Historical read `2026-12-12`):** `GET /bucket/latest-hash` (`200 OK`, `artifact_count=801831`, `TRC-BKT-LIVE-02`) succeeded on `2026-12-12`, whereas `2026-12-14` write probes & PRANA forwarding hit `TIMEOUT` (**Siddhesh**).
- **Still Open / External Blockers (`BLOCKED` / `UNKNOWN`):**
  - Live credentials & hosts: `BLK-001` (TANTRA Dev URL/token), `BLK-002` / `GAP-24` (MASTERDB Dev URL & Phase 2 `WorkflowRecord`), `GAP-25` (PRANA server-side sync forwarding latency >2s–15s awaiting Karma `8102` / Bucket `8012`), Bucket write timeout (**Siddhesh**), InsightFlow URL/token, ARTHA active user mapping for `ARTHA_API_TOKEN` (`HTTP 401 User not found` on live probe), VAJRA `CMO_AGENT` permission grant (**Prakash**), Niyantran PO contract ID & `CMO_EXECUTION_ENABLED=true` authorization, `CMO-P1-10` / `BLK-004` (MDU registration), remote `CXO_ENDPOINTS_JSON` webhooks, `main`-branch VM deployment, and live web research path.
  - Known baseline technical items: `embedding_model.pkl` uses `pickle` (`src/evidence_rag/`); `MasterDBPersistenceAdapter` keeps local `records.json` fallback (`GAP-23` Phase 1 Option C).

---

## 7. Authority Boundaries & Safe Git Rules
- **Human approval gates:** Publishing, paid advertising, spend, vendor commitments, external communications, legal/brand-sensitive claims, and policy changes require human sign-off (`AWAITING_APPROVAL` hard-stop).
- **ARTHA read-only:** `ArthaClient` is `GET`-only (`cmo.artha_economics.v2`); writes return `403`.
- **Workflow Executor gate:** External execution routes strictly through Niyantran (`CMO_EXECUTION_ENABLED=false` default `403`).
- **Safe Git rules:** Never run `git push --force`, `git reset --hard`, or `git clean`; do not amend pushed commits `c4f180b` / `e1b9388`; never stage `logs/rag_system.log` or `.env` secrets.
