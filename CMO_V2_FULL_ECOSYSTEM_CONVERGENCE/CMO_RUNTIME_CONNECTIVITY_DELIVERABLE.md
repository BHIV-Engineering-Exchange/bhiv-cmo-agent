# CMO Agent V2 — Runtime Integration & Connectivity Deliverable

**Owner:** Rhugved — Runtime Integration  
**Repository:** `https://github.com/BHIV-Engineering-Exchange/bhiv-cmo-agent.git`  
**Assigned Tasks Covered:** Tasks 1–7 (`Rhugved – Runtime Integration`)  
**Canonical Schema:** `cmo.intelligence_output.v1.1.1` (`BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001`, MDU Registered `DRAFT`, Registry ID `fe54b84c-7204-44c3-b264-f0daa065ee0f`, LF SHA-256 `9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c` verified by `tests/regression/test_frozen_schema_v1_1_1_hash.py`)  

---

## 1. Release Candidate Commit & Deployment Environment (Task 1 & Task 2)

- **Canonical `origin/main` Commit:** `1c82fa1` (combining `3bf84cc`, `ec954c4`, `1dfed47`, `1c82fa1`; `feat/cmo-v2-convergence-po` @ `6e21067`).
- **Active Convergence Branch (`feat/cmo-v2-convergence-po`):** `6e21067` (`feat(runtime): support PRANA async ACK/BASE_URL, keyless 30s Bucket, and verified Niyantran dry-run trace`).
- **Verified Deployed Runtime Environment:** `https://cmo.blackholeinfiverse.com/` (`cmo-agent-api-prod`, Docker host port `8035 -> 8000` behind Nginx SSL, Python `3.11-slim`, CI/CD deployed from `main`).
  - Live snapshot captured `2026-12-17T10:24:17Z` in [`live_vm_runtime_evidence_20261217.json`](API_REQUEST_RESPONSE_SAMPLES/live_vm_runtime_evidence_20261217.json):
    - `GET /health` -> **`HTTP 200 OK`** (`kernel_status="READY"`, `persistence_status="READY"`, `masterdb_status="LOCAL_STORE_FALLBACK"`).
    - `GET /api/v1/contracts/intelligence-output` -> **`HTTP 200 OK`** (`contract_id="cmo.intelligence_output.v1.1.1"`, `supported_schema_versions=["v1.1.0", "v1.1.1"]`).
    - `GET /api/v1/integrations/status` -> **`HTTP 200 OK`** confirming VM `CMO_ENV_FILE` active and live `VERIFIED_RESPONSE` state for `insightflow` and `vajra`, plus `configured=true` for `prana`, `bucket`, and `workflow_executor_niyantran`.
- **Verified Local HTTP Runtime (for E2E workflows & direct probes):** `http://127.0.0.1:8021` / `127.0.0.1:8022` / `127.0.0.1:8023` / `127.0.0.1:8024` (`uvicorn evidence_rag.api.app:app --env-file .env`, Python `3.11.9` `.venv`).

---

## 2. Authentication, TANTRA Flow & Permission Results (Task 4)

1. **Deployed VM Auth Flow (`https://cmo.blackholeinfiverse.com/`, `2026-12-17`):**
   - `GET /api/v1/auth/whoami` without `Authorization` header -> **`HTTP 401 Unauthorized`**.
   - `GET /api/v1/auth/whoami` with arbitrary/unissued opaque token (`invalid-mock-token-999`) or forged RS256 JWT -> **`HTTP 401 Unauthorized`** (`IND-SEC-01` hardening verified live).
   - `GET /api/v1/auth/session` -> **`HTTP 200 OK`** (`mode="development_session"`, because VM `AUTH_STRICT_RS256=false` and `jwks_url=null` awaiting `BLK-001` from **Kavy**).
2. **TANTRA RS256 / JWKS & `CMO-P1-14` Identity Binding (`pytest` verified):**
   - Cryptographic RS256 signature verification via JWKS and strict `403` rejection of spoofed `reviewer_identity`/`signer_identity` verified in `tests/functional/test_convergence_runtime_items.py::test_tantra_jwks_verification_and_cmo_p1_14_identity_binding`.
   - Deployed TANTRA Sarathi `AUTH_JWKS_URL` & non-prod RS256 test token remain **`BLOCKED`** (Owner: **Kavy**, `BLK-001`).
3. **Live VAJRA Permission Evaluation (`https://vajra.blackholeinfiverse.com` via Deployed VM):**
   - `POST /api/v1/integrations/vajra/permission-check` for both `action="POST /publish"` (`resource="campaign"`, `trace_id="TRC-VM-20261217-CHK4"`) and `action="RETRIEVE"` (`resource="cap-cmo-marketing-intelligence"`, `trace_id="TRC-VM-20261217-CHK5"`) returned **VAJRA `HTTP 200 OK`** (`allowed=true`, `state="GRANT"`, `reason="ALLOW: Valid permission in state 'GRANT'"`, `permission_id="perm-e58db626-41510c143aa3fc22"`, `commitment_hash="126108ae5a827df1883bd0f79f93742212aa9daa69fb6f399d32d5185cc07fd4"`).

---

## 3. Authenticated Service Calls & Request/Response Handling (Task 3 & Task 5)

| Target Service | Method / Path Exercised | Live Result (`2026-12-17`) | Trace ID / Sample Artifact | Status & Blocker Owner |
| --- | --- | --- | --- | --- |
| **VAJRA** (Deployed VM -> `https://vajra.blackholeinfiverse.com`) | `POST /api/v1/integrations/vajra/canonical-digest` & `/vajra/permission-check` | Digest **`HTTP 200 OK`** (`sha256:944f8374...`); Permission Check **`HTTP 200 GRANT`** (`allowed=true`, `permission_id=perm-e58db626-41510c143aa3fc22`) on both `POST /publish` & `RETRIEVE`; TruthStore anchoring & chain integrity verified in `vajra_live_verification_20261217.json` (`on_chain=false`) | `TRC-VM-20261217-DIG3`, `TRC-VM-20261217-CHK4`, `TRC-VM-20261217-CHK5` (`live_vm_runtime_evidence_20261217.json`) | **`VERIFIED LIVE`** (**Prakash**) |
| **PRANA** (`http://163.128.209.18:8103`) | `GET /prana/status` (VM) & `POST /proposals/evaluate` -> `GET /integrations/prana/replay/{trace_id}` (local) | Deployed VM `configured=true`; local live ingest **`HTTP 200 OK`** (`124ms` server, `accepted=true`, `persisted=true`, `propagation_mode="async"`), immediate `/replay` **`VERIFIED_IN_PRANA_DB`** (`GAP-25` closed) | `TRC-20261217-F6950BAF` | **`VERIFIED LIVE`** (**Rukkaiya**) |
| **Bucket** (`http://163.128.209.18:8012`) | `GET /integrations/status` (VM) & live `GET /bucket/latest-hash` (`30s` keyless) | Deployed VM `configured=true`; live keyless `GET /bucket/latest-hash` returned **`HTTP 200 OK`** (`artifact_count=839490`) | `TRC-BKT-LIVE-VRF-01` | **`VERIFIED LIVE` (Read)** (`BKT-P1-04` auth & write index latency optimization pending **Siddhesh**) |
| **InsightFlow** (`http://163.128.209.18:8031`) | `POST /api/v1/integrations/insightflow/telemetry` (Deployed VM -> `/telemetry/ingest`) | Deployed VM telemetry ingest returned **`HTTP 200 OK`** (`{"status":"ingested","decision_id":"TRC-VM-INS-20261217-02"}`, `call_count=3`; client generates UTC `timestamp` internally) | `TRC-VM-INS-20261217-02` (`live_vm_runtime_evidence_20261217.json`) | **`VERIFIED LIVE`** (**Ishan**) |
| **Niyantran** (`https://niyantran.blackholeinfiverse.com`) | `POST /api/v1/execution/execute` -> `POST /api/tantra/execution/participate` & `GET /history` (PO dry-run, then reverted OFF) | **`HTTP 200 OK`** (`executed=true`, `status="completed"`, `contract_hash=500c395a...`, `result_hash=3ddd3f4a...`, 2 events + lineage hashes); post-run **`CMO_EXECUTION_ENABLED=false`** verified (`EXECUTION_DISABLED`); VM `configured=true, execution_enabled=false` | `exec-cmo-dryrun-695f75a875` / `TRC-20261217-ED796A83` (`live_niyantran_dry_run_trace.json`) | **`VERIFIED LIVE` (Controlled Dry-Run)** (Reverted OFF — **Rudra / Pratik**) |
| **ARTHA / `CFO_ARTHA`** (`https://artha.blackholeinfiverse.com`) | `GET /api/v1/artha/status` & `/artha/economics` (Deployed VM) | `/health` returned HTML SPA (`ARTHA_UNCONNECTED`); `/api/v1/ledger/summary` returns **`HTTP 401 (User not found)`** | `live_vm_runtime_evidence_20261217.json` | **`BLOCKED`** (Active viewer user mapping pending **Ashmit**) |
| **Query Knowledge Engine (`/api/v1/query` on Deployed VM)** | `POST /api/v1/query` (Answered & Abstention) | **`HTTP 200 OK`**: Answered (`v1.1.1`, `confidence=0.2244`, chunk citations) & Abstention (`v1.1.1`, `INSUFFICIENT_EVIDENCE`, `confidence=null`) | `TRC-QRY-20261217-DBE04AA8`, `TRC-QRY-20261217-2B35F42D` (`live_vm_runtime_evidence_20261217.json`) | **`VERIFIED LIVE`** (`PO-DEP-01` CLOSED) |

---

## 4. End-to-End Real Cross-System Workflows Executed (Task 6)

1. **Full Approval + PRANA Replay + VAJRA + CXO + Guardrail Flow (`live_runtime_workflow_e2e.json`):** `POST /planning/campaigns` -> `POST /proposals/evaluate` (`REQ-LIVE-CONV-8CA9D5`) -> `POST /approve` (`409` duplicate check) -> `GET /integrations/prana/replay/TRC-20261214-A7F4BD31` (`VERIFIED_IN_PRANA_DB`) -> VAJRA digest (`200`) & permission check (`403 DENY`) -> CXO exchange `BLOCKED` -> fail-closed `403` execution & ARTHA write gates.
2. **PO-Authorized Controlled Niyantran Execution Dry-Run (`live_niyantran_dry_run_trace.json`, `2026-12-17`):** Evaluated & approved `REQ-NYN-DRYRUN-D4DF58` -> dispatched `cmo.execution_dry_run.v1` / `cmo_dry_run` to `https://niyantran.blackholeinfiverse.com/api/tantra/execution/participate` (`HTTP 200 completed`) -> verified `GET /api/tantra/execution/exec-cmo-dryrun-695f75a875/history` (`HTTP 200 ok`, 2 chained events & lineage) -> immediately confirmed `CMO_EXECUTION_ENABLED=false` (`EXECUTION_DISABLED`).

---

## 5. Remaining Blocked Ecosystem Items by Responsible Owner (Task 7)

| System | Current State | Responsible Owner | Exact Blocker |
| --- | --- | --- | --- |
| **TANTRA** | `BLOCKED` | **Kavy** | Deployed Sarathi `AUTH_JWKS_URL` & non-prod RS256 test token unissued (`BLK-001`, blocks enabling `AUTH_STRICT_RS256=true` on VM) |
| **MASTERDB** | `BLOCKED` | **Kavy** (+ **Pratik** Phase 2) | Live `MASTERDB_URL` & token unissued (`http://127.0.0.1:8000` `LOCAL_STORE_FALLBACK` on VM); `WorkflowRecord` 16-field schema deferred to Phase 2 (`BLK-002`, `GAP-23`, `GAP-24`) |
| **ARTHA** | `BLOCKED` | **Ashmit** | `https://artha.blackholeinfiverse.com/api/v1/ledger/summary` returns `HTTP 401 ("User not found")` on active token; `/health` serves HTML SPA |
| **MDU** | `REGISTERED` (`DRAFT`) — Governance Approval Pending | **Nupur / Hariom / Pratik / GC SHAKTI** | Registered in MDU Parakosha on `2026-12-17 14:44 IST` (`BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001`, Registry ID `fe54b84c-7204-44c3-b264-f0daa065ee0f`, LF SHA-256 `9e57cd7a...`); `GC SHAKTI` final governance approval pending (`CMO-P1-10` / `BLK-004`) |
| **CXO Receivers** | `BLOCKED` | **CXO Owners** | `CXO_ENDPOINTS_JSON` / webhook URLs unconfigured on VM |
| **Live Market Research Tool** | `BLOCKED` | **Platform Owners / Pratik** | No approved live web search path (`PO-DEF-02`; 5 uncovered domains abstain cleanly) |

---

## 6. Automated Test Verification After Final Code Edits

- **Full Pytest Suite:** **`252 passed`** (`0` failed, `0` skipped) in `55.78s` — raw log: [`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/full_pytest_raw_output.txt`](TEST_RESULTS/full_pytest_raw_output.txt)
- **Security, Approval, Replay & Convergence Subset:** **`65 passed`** (`0` failed, `0` skipped) in `8.93s` — raw log: [`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/APPROVAL_AND_SECURITY_TESTS/security_approval_pytest_raw_output.txt`](APPROVAL_AND_SECURITY_TESTS/security_approval_pytest_raw_output.txt)
