# CMO Agent V2 — Runtime Integration & Connectivity Deliverable

**Owner:** Rhugved — Runtime Integration  
**Repository:** `https://github.com/BHIV-Engineering-Exchange/bhiv-cmo-agent.git`  
**Assigned Tasks Covered:** Tasks 1–7 (`Rhugved – Runtime Integration`)  
**Canonical Schema:** `cmo.intelligence_output.v1.1.1` (SHA-256 unchanged; verified by `tests/regression/test_frozen_schema_v1_1_1_hash.py`)  

---

## 1. Release Candidate Commit & Deployment Environment (Task 1 & Task 2)

- **Canonical `origin/main` Commit:** `d70e2f4dee7453beb85a8421084fee9e23d813f6` (`d70e2f4`, `Merge pull request #1 from BHIV-Engineering-Exchange/feat/cmo-v2-convergence-po`, incorporating frozen schema & MDU doc commit `18f42d6`).
- **Active Convergence Branch Head (`feat/cmo-v2-convergence-po`):** Merged upstream `origin/feat/cmo-v2-convergence-po` (`9aeea5a`) at `a5706e873208a8f97e1c3b4e16e15751a99b9cbc` (`a5706e8`), followed by runtime telemetry timeout & replay verification hardening and these convergence evidence updates.
- **Deployment Environment Posture:**
  - **Remote Production / Staging VM URL:** **`BLOCKED`** (no remote VM host/SSH credentials or Docker Hub secrets are provisioned in this session; CI VM deployment in `.github/workflows/cicd.yml` is gated on pushes to `main`; Docker Desktop daemon is stopped locally on this Windows workstation).
  - **Verified Reachable Local HTTP Runtime:** `http://127.0.0.1:8021` (`uvicorn evidence_rag.api.app:app --env-file .env`, Python `3.11.9` `.venv`) — exercised end-to-end with raw logs captured in:
    - [`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/live_runtime_workflow_e2e.json`](API_REQUEST_RESPONSE_SAMPLES/live_runtime_workflow_e2e.json)
    - [`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/live_uvicorn_runtime.log`](API_REQUEST_RESPONSE_SAMPLES/live_uvicorn_runtime.log)
  - **Reachability Health Responses:**
    - `GET /health` -> `HTTP 200 OK` (`6.85ms`, `kernel_status="READY"`, `persistence_status="READY"`, `masterdb_status="LOCAL_STORE_FALLBACK"`, `index_fingerprint="3dc1043ae20e75128b2460fb6fe7c8b03d126d4109e15998e53cda7446238836"`).
    - `GET /api/v1/health` -> `HTTP 200 OK` (`52.32ms`, `version="2.0.0"`, `path="Path B"`).

---

## 2. Authentication, TANTRA Flow & Permission Results (Task 4)

1. **Live HTTP Auth Flow (`http://127.0.0.1:8021`, `.env` active posture):**
   - `GET /api/v1/auth/whoami` without `Authorization` header -> **`HTTP 401 Unauthorized`** (`"Missing Authorization header. An authoritative Bearer token is required."`).
   - `GET /api/v1/auth/session` -> **`HTTP 200 OK`** (`auth_enabled=true`, `mode="development_session"` because `.env` has `AUTH_STRICT_RS256=false`, `AUTH_JWKS_URL` empty).
   - `GET /api/v1/auth/whoami` with Bearer session token -> **`HTTP 200 OK`** (`actor="cmo-dev-caller"`, `roles=["operator", "viewer"]`, `auth_method="DEV_BEARER"`, `is_tantra_verified=false`).
   - `POST /api/v1/auth/token` (MASTERDB token negotiation `{"actor": "CMO_AGENT"}`) -> **`HTTP 503 Service Unavailable`** (fail-closed `[WinError 10061]` against local unprovisioned `MASTERDB_URL=http://127.0.0.1:8000`).
2. **TANTRA RS256 / JWKS & `CMO-P1-14` Identity Binding (`pytest` verified):**
   - Cryptographic RS256 signature verification via JWKS and strict `403` rejection of spoofed `reviewer_identity`/`signer_identity` under `AUTH_STRICT_RS256=true` are verified in `tests/functional/test_convergence_runtime_items.py::test_tantra_jwks_verification_and_cmo_p1_14_identity_binding`.
   - Live deployed TANTRA Sarathi URL & non-prod RS256 token remain **`BLOCKED`** (Owner: **Kavy**, `BLK-001`).
3. **Live VAJRA Permission Evaluation (`https://vajra.blackholeinfiverse.com`):**
   - `POST /api/v1/integrations/vajra/permission-check` (`actor="CMO_AGENT"`, `action="POST /publish"`, `resource="campaign"`, `trace_id="TRC-20261214-A7F4BD31"`) -> **VAJRA `HTTP 403`** (`allowed=false`, `"DENY: No permission records found for subject"`).

---

## 3. Authenticated CXO Service Calls & Request/Response Handling (Task 3 & Task 5)

| Target Service | Method / Path Exercised | Live Result | Trace ID / Sample Artifact | Status & Blocker Owner |
| --- | --- | --- | --- | --- |
| **VAJRA** (`https://vajra.blackholeinfiverse.com`) | `POST /api/v1/integrations/vajra/canonical-digest` | **`HTTP 200 OK`** (`sha256:5b7c7fc...`, `339.38ms`) | `TRC-20261214-A7F4BD31` (`live_runtime_workflow_e2e.json`) | **`VERIFIED LIVE`** (Prakash) |
| **VAJRA** (`https://vajra.blackholeinfiverse.com`) | `POST /api/v1/integrations/vajra/permission-check` | **VAJRA `HTTP 403`** (`DENY: No permission records found for subject`, `308.81ms`) | `TRC-20261214-A7F4BD31` (`live_runtime_workflow_e2e.json`) | **`VERIFIED LIVE` / Policy `DENY`** (`CMO_AGENT` permission grant pending **Prakash**) |
| **PRANA** (`http://163.128.209.18:8103`) | `GET /health` & `POST /prana/ingest` -> `GET /replay/{trace_id}` | `POST /prana/ingest` authenticated (`25`-char key in `.env`) & persisted record (`submission_id=prana-d0bcc3bc8984`) in PRANA MongoDB, verified via `GET /api/v1/integrations/prana/replay/TRC-20261214-A7F4BD31` -> **`VERIFIED_IN_PRANA_DB`** (`HTTP 200`); client `POST` itself hit **`TIMEOUT`** at `2.0s` | `TRC-20261214-A7F4BD31`, `TRC-PRN-LIVE-02`, `TRC-PRN-LIVE-03` | **`BLOCKED`** (Sync server-side forwarding timeout on PRANA ingest — **Rukkaiya**, `GAP-25`) |
| **ARTHA / `CFO_ARTHA`** (`https://artha.blackholeinfiverse.com`) | `POST /api/v1/cxo/exchange` (`destination="CFO_ARTHA"`) & direct `GET /api/v1/ledger/summary` | Read-only `/health` returned HTML SPA (`ARTHA_UNCONNECTED`, `live_balance_status="UNKNOWN"`); direct API token call returned **`HTTP 401 User not found`** | `TRC-CXO-20261214-8C37BE8B` / `TRC-20261212-b9abf239` | **`BLOCKED`** (Active viewer user mapping for `ARTHA_API_TOKEN` pending **Ashmit**) |
| **Bucket** (`http://163.128.209.18:8012`) | `GET /bucket/latest-hash` (`2026-12-12`) & `POST /bucket/artifact` (`2026-12-14`) | `2026-12-12` read returned **`HTTP 200 OK`** (`artifact_count=801831`); `2026-12-14` write probes & PRANA's internal forward returned **`TIMEOUT`** (`Read timed out` after `3s`–`5s`) | `TRC-BKT-LIVE-02` / `TRC-BKT-LIVE-D56E76` | **Read `VERIFIED LIVE` (`2026-12-12`); `2026-12-14` intermittent `TIMEOUT` / `BLOCKED`** (**Siddhesh**) |
| **Query Knowledge Engine (`/api/v1/query`)** | `POST /api/v1/query` + `/contracts/intelligence-output/validate` | Answered (`v1.1.1`, `ANSWERED`, `confidence=0.3553`, chunk citations) & Abstention (`v1.1.1`, `INSUFFICIENT_EVIDENCE`, `confidence=null`), both validated with `0` errors | `TRC-QRY-20261214-6F789030`, `TRC-QRY-20261214-F1AA3211` | **`VERIFIED NON-PRODUCTION`** |
| **Safety & Execution Gates** | `POST /api/v1/execution/execute` & `POST /api/v1/artha/write` | Fail-closed **`HTTP 403 EXECUTION_DISABLED`** & **`HTTP 403 ARTHA_READ_ONLY_CONTRACT_REQUIRED`** | `REQ-LIVE-CONV-8CA9D5` (`live_runtime_workflow_e2e.json`) | **`VERIFIED NON-PRODUCTION`** (Intentional Gate — **Rudra / Pratik**) |

---

## 4. End-to-End Real Cross-System Workflow Executed (Task 6)

Captured in [`live_runtime_workflow_e2e.json`](API_REQUEST_RESPONSE_SAMPLES/live_runtime_workflow_e2e.json) against running local server `http://127.0.0.1:8021`:
1. `POST /api/v1/planning/campaigns` -> `HTTP 201 Created` (`plan_id="PLN-CMO-..."`, `trace_id="TRC-PLN-20261214-E0B61CBE"`, `requires_human_approval=true`, `external_publishing_enabled=false`).
2. `POST /api/v1/proposals/evaluate` (`REQ-LIVE-CONV-8CA9D5`) -> `HTTP 200 OK` (`status="AWAITING_APPROVAL"`, `trace_id="TRC-20261214-A7F4BD31"`, `approval=null`, emitted PRANA `cmo_execution_started` & `state_changed`).
3. `POST /api/v1/proposals/REQ-LIVE-CONV-8CA9D5/approve` -> `HTTP 200 OK` (`status="APPROVED"`, emitted PRANA `approval_granted` & `completed`), followed by duplicate approval guard `POST .../approve` -> **`HTTP 409 Conflict`**.
4. `GET /api/v1/integrations/prana/replay/TRC-20261214-A7F4BD31` -> polled `+6s`, `+14s`, `+22s`; resolved at `+22s` with **`HTTP 200 OK`, `found=true`, `status="VERIFIED_IN_PRANA_DB"`** (`submission_id="prana-d0bcc3bc8984"`).
5. `POST /api/v1/integrations/vajra/canonical-digest` -> live **`HTTP 200 OK`** digest linked to `TRC-20261214-A7F4BD31`.
6. `POST /api/v1/integrations/vajra/permission-check` -> live **`HTTP 403 DENY`** on `POST /publish` for `CMO_AGENT`.
7. `POST /api/v1/cxo/exchange` (`CFO_ARTHA` `TRC-CXO-20261214-8C37BE8B` & `CTO` `TRC-CXO-20261214-6ADD0576`) -> cleanly handled `BLOCKED` without fabricated upstream data.
8. `POST /api/v1/execution/execute` & `POST /api/v1/artha/write` -> both rejected fail-closed with **`HTTP 403`**.

---

## 5. Integration Defects & Blockers Summary (Task 7)

### PRANA Ingest Timeout Root Cause (`GAP-25` Update)
- **Authentication Resolved:** Replacing the prior `26`-char key with the updated `25`-char `PRANA_API_KEY` in `.env` fixed the `401 Unauthorized` blocker — PRANA now authenticates and persists events to MongoDB (`GET /replay/{trace_id}` returns **`HTTP 200 OK`** for `TRC-PRN-LIVE-02`, `TRC-PRN-LIVE-03`, and workflow `TRC-20261214-A7F4BD31`).
- **Exact Remaining Blocker:** `POST http://163.128.209.18:8103/prana/ingest` executes downstream forwarding synchronously inside the request lifecycle (`http://163.128.209.18:8102/intelligence/ingest` Karma retry ~15s+5.4s and `http://163.128.209.18:8012/bucket/artifact` `Read timed out (read timeout=5)` / `HTTP 400 ValidationError`), so `POST /prana/ingest` routinely exceeds `PRANA_TIMEOUT_SECONDS=2.0` (and up to `15s`) before returning an HTTP response. `PranaClient` was updated to surface explicit `status="TIMEOUT"` (instead of `"PRANA_UNREACHABLE"`) and expose `GET /api/v1/integrations/prana/replay/{trace_id}` for persistence verification. **Owner:** **Rukkaiya** (make `/prana/ingest` return immediately after durable MongoDB write / async background propagation).

### Unavailable / Blocked Ecosystem Services by Responsible Owner

| System | Current State | Responsible Owner | Exact Blocker |
| --- | --- | --- | --- |
| **TANTRA** | `BLOCKED` | **Kavy** | Dev Sarathi base URL & non-prod RS256 test token unissued (`BLK-001`) |
| **MASTERDB** | `BLOCKED` | **Kavy** (+ **Pratik** Phase 2) | Dev URL unissued; `WorkflowRecord` 16-field vs Niyantran 5-field schema deferred to Phase 2 (`BLK-002`, `GAP-23`, `GAP-24`) |
| **PRANA** | `TIMEOUT` / `REPLAY_VERIFIED_LIVE` | **Rukkaiya** | Sync forwarding latency to Karma (`8102`) & Bucket (`8012`) causes client timeout >2s–15s on `POST /prana/ingest` (`GAP-25`) |
| **Bucket** | `TIMEOUT` (2026-12-14) | **Siddhesh** | `http://163.128.209.18:8012` timing out (`3s`–`5s` read timeout on `POST /bucket/artifact` in both CMO and PRANA forward logs) |
| **ARTHA** | `BLOCKED` | **Ashmit** | Live token yields `HTTP 401 User not found` on `/api/v1/ledger/summary` and `/health` returns HTML SPA |
| **VAJRA** | `VERIFIED LIVE` (Read Digest) / Policy `DENY` | **Prakash** | Live `/api/v1/permission/check` returns `403 DENY` until `CMO_AGENT` permission grant is created |
| **InsightFlow** | `SIMULATED` / `BLOCKED` | **Vijay** | No host URL or `X-Insight-Token` provisioned |
| **Niyantran (Workflow Executor)** | `SIMULATED` / Gated OFF | **Rudra** & **Pratik** | Intentionally disabled (`CMO_EXECUTION_ENABLED=false`) awaiting PO contract ID & handler readiness |
| **MDU** | `BLOCKED` | **Nupur / Hariom / Pratik** | `cmo.intelligence_output.v1.1.1` MDU registration not finalized (`CMO-P1-10` / `BLK-004`) |
| **CXO Receivers** | `BLOCKED` | **CXO Owners** | `CXO_ENDPOINTS_JSON` / webhook URLs unconfigured |
| **Remote VM Deployment** | `BLOCKED` | **Infra / CI Owners / Pratik** | No staging/prod VM target or GitHub Actions deploy secrets (`main`-only deploy) |

---

## 6. Automated Test Verification After Final Code Edits

- **Full Pytest Suite:** `248 passed` (`0` failed, `0` skipped) in `121.53s` — raw log: [`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/full_pytest_raw_output.txt`](TEST_RESULTS/full_pytest_raw_output.txt)
- **Security, Approval, Replay & Convergence Subset:** `57 passed` (`0` failed, `0` skipped) in `2.46s` — raw log: [`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/APPROVAL_AND_SECURITY_TESTS/security_approval_pytest_raw_output.txt`](APPROVAL_AND_SECURITY_TESTS/security_approval_pytest_raw_output.txt)
