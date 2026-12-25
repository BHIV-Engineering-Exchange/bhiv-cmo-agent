# CMO Product Acceptance Report (`CMO_PRODUCT_ACCEPTANCE.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-12` |
| **Version** | `2.2.0` (Updated `2026-12-25` — Sarathi v1.5 E2E Reconciled) |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Branch / Baseline** | `main` @ `dc37142` (includes `a16a237`, `09594ad`, `dc37142`) |
| **Environment Exercised** | Deployed VM `https://cmo.blackholeinfiverse.com/` (`2026-12-16` build) + Local Non-Prod CMO `http://127.0.0.1:8001` (`2026-12-25` Sarathi v1.5 E2E) |
| **Current PO Verdict** | **`CONDITIONAL ACCEPTANCE`** *(All core CMO journeys, `cmo.intelligence_output.v1.1.1`, `267/267` tests, and `9/9` live Sarathi v1.5 non-prod E2E calls reconciled with Hemanth; full production go-live remains gated on hosted `CMO_ENV_FILE` provisioning, PostgreSQL migration `001_create_cmo_workflows.sql`, shared JTI replay store sign-off, production Sarathi caller registration, and hosted E2E verification)* |

---

## 1. Day 3 Business Journey Execution Results

### Journey A — CEO Quarterly Growth Strategy
| Check | Input / Action | Observed Result | Trace / ID | Verdict |
|---|---|---|---|---|
| **A1: Grounded Policy Query** | `POST /api/v1/query` (`"What is our LinkedIn advertising budget cap and policy for Q4 growth?"`) | HTTP `200`, `schema_version="v1.1.1"`, `status="ANSWERED"`, `confidence=0.421`, `citations=1`, `observed_facts=1` | `TRC-QRY-20261209-ADED0B50` | **PASS (Non-Prod)** *(`PO-DEF-01` FIXED on `09ace26`)* |
| **A2: Unsupported Live Market/Competitor Query** | `POST /api/v1/query` (`"What is our competitor pricing and live Q4 2026 market share in EMEA?"`) | HTTP `200`, `schema_version="v1.1.1"`, **`status="INSUFFICIENT_EVIDENCE"`**, `confidence=None`, `unknowns` populated | `TRC-QRY-20261209-B2838FF0` | **PASS (Non-Prod)** *(`PO-DEF-06` FIXED on `09ace26`)* |

### Journey B — Product GTM Programme & Cross-CXO Context
| Check | Input / Action | Observed Result | Trace / ID | Verdict |
|---|---|---|---|---|
| **B1: CMO Executive Chat** | `POST /api/v1/cmo/chat` (`"Prepare a product GTM campaign plan and check budget/CAC risks."`) | HTTP `200`, returned `answer`, `grounded_sources`, `suggested_actions`, `data_status`, `simulated` | — | **PASS (Non-Prod)** *(local grounding only; no live CXO/search)* |
| **B2: Budget Summary / ARTHA** | `GET /api/v1/dashboard/budget-summary` | HTTP `200`, `simulated=True`, explicit `simulation_notice` present | — | **PASS (Simulation Honesty `POD-03`)**; live `ARTHA` (`PROPOSED`) & CXO Suite (`UNKNOWN`) not exercised live |

### Journey C — Campaign Operations, Approval Hard-Stop & Replay Protection
| Check | Input / Action | Observed Result | Trace / ID | Verdict |
|---|---|---|---|---|
| **C1: Proposal Evaluation & Hard-Stop** | `POST /api/v1/proposals/evaluate` (`$30,000` LinkedIn campaign) | HTTP `200`, `status="AWAITING_APPROVAL"`, `approval=None` | `REQ-MKT-20261209-883575` / `TRC-20261209-EAA07D00` | **PASS (Non-Prod)** |
| **C2: Placeholder Reviewer Rejection** | `POST /api/v1/proposals/{id}/approve` (`"Prof_Evaluator"`) | HTTP `422` rejected placeholder reviewer identity | `REQ-MKT-20261209-883575` | **PASS (Non-Prod)** |
| **C3: Valid Human Approval** | `POST /api/v1/proposals/{id}/approve` (`"Pratik Bhuwad (CMO Product Owner)"`) | HTTP `200`, `status="APPROVED"`, `approval` recorded with timestamp & notes | `REQ-MKT-20261209-883575` | **PASS (Non-Prod)** |
| **C4: Replay Protection** | Second `POST /api/v1/proposals/{id}/approve` on finalized record | HTTP `409 Conflict` (`"Proposal ... has already been finalized with status 'APPROVED'."`) | `REQ-MKT-20261209-883575` | **PASS (Non-Prod)** |
| **C5: Workflow Executor Action** | Authorised external execution | Dry-run gate only (`src/evidence_rag/api/routes/contracts.py`); live contract/endpoint pending Rudra | — | **`UNKNOWN` / `BLOCKED`** |

---

## 2. Runtime & Benchmark Verification on `49d8fa1`

- **Full `pytest tests/` (verified locally):** **`243 passed in 13.16s`** (`0` failed, `0` skipped).
- **Closed Runtime Items (`VERIFIED NON-PRODUCTION`):** `POD-06` (`/query` `v1.1.1` + `validate_intelligence_output()`), `CMO-P1-14` (JWT `sub` binding), `GAP-22` (`--queries`/`--output` CLI flags), `cmo_ops.py` (`/api/v1/planning/campaigns`, `/content/briefs`, `/calendar/entries`, `/tasks`, `/cxo/exchange`), and fail-closed ecosystem adapters.
- **26Q Benchmark (`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/benchmark_26q_eval.json`) — ALL `POD-12` THRESHOLDS PASS:**
  - `abstention_accuracy = 1.0` (`13/13` PASS — `GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, `GAP-REP-02` fixed in `be9678a`/`49d8fa1`)
  - `mean_recall_at_4 = 0.9231` (`>= 90%` PASS), `status_accuracy = 0.9615`, `mrr = 0.8718`, `domain_isolation = 1.0` (PASS), `citation_validity_rate = 1.0` (PASS).

---

## 3. PO Decisions on Open Convergence Items

1. **Runtime & `POD-12` Closure:** `49d8fa1` (`be9678a`) closes `POD-06`, `CMO-P1-14`, `GAP-22`, and `POD-12` (`13/13` abstention, `243/243` tests) locally (`VERIFIED NON-PRODUCTION`).
2. **MDU Registration (`CMO-P1-10` / `BLK-004`):** Coordinating with **Hariom** & **Nupur** to submit/register `cmo.intelligence_output.v1.1.1`.
3. **Platform Owner Confirmations:** Confirmed **Nupur (`MDU`)**, **Prakash (`VAJRA`)**, **Ashmit (`ARTHA` / `MANTRA` / `YANTRA`)**, and **Rudra (`Workflow Executor`)** as recorded in `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/BIQOS_SYSTEM_INTEGRATION_MATRIX.csv`.
4. **MASTERDB `WorkflowRecord` Persistence:** **Option C** locked — keep local `records.json` for Phase 1; remote `NIYANTRAN` / `WorkflowRecord` persistence remains `BLOCKED` until Phase 2 schema approval.

---

## 4. Deployed Verification Run (`2026-12-15` — `https://cmo.blackholeinfiverse.com/` @ `fd8fdf3`)

Raw evidence packet: `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/deployed_po_acceptance_20261215.json`.

### Preflight & Ecosystem Status
| Check | Endpoint | Observed Result | Classification |
|---|---|---|---|
| **Health** | `GET /health` | HTTP `200`, `version="2.0.0"`, `kernel_status="READY"`, `masterdb_status="LOCAL_STORE_FALLBACK"` | `VERIFIED LIVE` (Runtime) |
| **Auth Session** | `GET /api/v1/auth/session` | HTTP `200`, `mode="development_session"`, `token="cmo-session-dev-token"` (`AUTH_STRICT_RS256=false`) | `VERIFIED NON-PRODUCTION` (Dev Auth) |
| **Integrations Status** | `GET /api/v1/integrations/status` | HTTP `200`: `tantra.strict_rs256=false`, `masterdb=LOCAL_STORE_FALLBACK`, `artha=ARTHA_UNCONNECTED`, `prana.configured=false`, `bucket/insightflow/vajra/cxo_suite/niyantran=BLOCKED_NOT_CONFIGURED`, `execution_enabled=false` | `BLOCKED` (Upstream Config) |

### Deployed Business Journeys (Expected vs. Actual)
| Journey / Check | Expected | Actual (Deployed) | Trace / ID | Verdict |
|---|---|---|---|---|
| **A1: Grounded Policy Query** (`POST /api/v1/query`) | HTTP `200`, `v1.1.1` `ANSWERED` with citations | **HTTP `500 Internal Server Error`** | — | **FAIL (`P0`)** |
| **A2: Live Market Query** (`POST /api/v1/query`) | HTTP `200`, live sourced research or `INSUFFICIENT_EVIDENCE` | **HTTP `500 Internal Server Error`** | — | **FAIL (`P0`)** |
| **A3–A4: Dashboard KPIs & Risks** (`GET /api/v1/dashboard/kpis`, `forecast-and-risks`) | HTTP `200` KPIs & risks | HTTP `200` returned | — | **PASS** |
| **B1: CMO Chat GTM** (`POST /api/v1/cmo/chat`) | HTTP `200` GTM plan & risks | HTTP `200` returned | — | **PASS** |
| **B2–B3: Budget Summary & ARTHA Status** | Live ARTHA or honest fallback/unconnected | HTTP `200` (`ARTHA_UNCONNECTED`, read-only fallback) | — | **PASS (Honest Fallback)**; Live `BLOCKED` |
| **B4: Campaign Planning** (`POST /api/v1/planning/campaigns`) | HTTP `201`, `AWAITING_APPROVAL` | HTTP `201`, `status="AWAITING_APPROVAL"` | `TRC-PLN-20261215-3A969406` | **PASS** |
| **B5: CXO Exchange** (`POST /api/v1/cxo/exchange` -> `CFO_ARTHA`) | Live CXO response or fail-closed `BLOCKED` | HTTP `200`, `status="BLOCKED"` (`CXO_SUITE` not configured) | `TRC-CXO-20261215-9EAE2D72` | **PASS (Fail-Closed)**; Live `BLOCKED` |
| **C0a: Content Brief** (`POST /api/v1/content/briefs`) | HTTP `201`, `DRAFT_AWAITING_APPROVAL`, `external_publishing_enabled=false` | HTTP `201`, `BRF-CMO-20261215-A4F19FE0`, `DRAFT_AWAITING_APPROVAL`, `external_publishing_enabled=false` | `TRC-BRF-20261215-7E58D5C5` | **PASS** |
| **C0b: Channel Schedule** (`POST /api/v1/calendar/entries`) | HTTP `201`, `PLANNED_AWAITING_APPROVAL`, `external_publishing_enabled=false` | HTTP `201`, `CAL-CMO-20261215-1B7F01ED`, `PLANNED_AWAITING_APPROVAL`, `external_publishing_enabled=false` | `TRC-CAL-20261215-EACFE831` | **PASS** |
| **C1: Proposal Evaluate** (`POST /api/v1/proposals/evaluate`) | HTTP `200`, `AWAITING_APPROVAL` | HTTP `200`, `status="AWAITING_APPROVAL"` | `TRC-20261215-718CA78A` | **PASS** |
| **C2: Placeholder Reviewer** (`POST /api/v1/proposals/{id}/approve`) | HTTP `422` rejected | HTTP `422` rejected (`"Prof_Evaluator"`) | `REQ-LIVE-20261215-072348` | **PASS** |
| **C3: Valid Human Approval** (`POST /api/v1/proposals/{id}/approve`) | HTTP `200`, `APPROVED` | HTTP `200`, `status="APPROVED"` | `TRC-20261215-718CA78A` | **PASS** |
| **C4: Replay Protection** (2nd `approve`) | HTTP `409 Conflict` | HTTP `409 Conflict` | `REQ-LIVE-20261215-072348` | **PASS** |
| **C5–C6: Execution Hard-Stop** (`/execution/status`, `/execution/execute`) | Disabled & blocked (`403`) | HTTP `200` `EXECUTION_DISABLED`; `POST /execute` -> HTTP `403` | — | **PASS** |

### Prioritised Defects (`2026-12-15` Deployed Run)
- **`P0` (`PO-DEP-01`):** Both `POST /api/v1/query` (grounded policy `A1` & live market `A2`) and `GET /api/v1/contracts/intelligence-output` return **HTTP `500 Internal Server Error`** on `https://cmo.blackholeinfiverse.com/` (blocking Journey A and `cmo.intelligence_output.v1.1.1` runtime verification). Assigned to **Rhugved** & **Rupam** (check VM logs / packaged contract schema path).
- **`P1` (`PO-DEP-02`):** Deployed VM runs in `development_session` mode (`AUTH_STRICT_RS256=false`, `is_tantra_verified=false`) and all external ecosystem integrations (`TANTRA`, `MASTERDB`, `ARTHA`, `PRANA`, `Bucket`, `InsightFlow`, `VAJRA`, `CXO_SUITE`, `NIYANTRAN`) report `BLOCKED_NOT_CONFIGURED` / `LOCAL_STORE_FALLBACK` / `ARTHA_UNCONNECTED`.
- **`P1` (`IND-SEC-01`):** Independent Tester confirmed that in `development_session` mode (`AUTH_STRICT_RS256=false`), any arbitrary or forged Bearer token (e.g., `Bearer invalid-mock-token-999` or an unsigned/invalid RS256 JWT) is accepted with `HTTP 200` on `GET /api/v1/auth/whoami` as `cmo-dev-caller`.
- **`P2` (`PO-DEF-02`):** Live online market/competitor research path remains unconfigured (`5` external domains have `0` corpus docs).

### Independent Tester Reproduction (`2026-12-15`)
- **Verdict:** **`NOT ACCEPTED` (`NO-GO` for Production Release)**
- **Submitted Deliverables:** `INDEPENDENT_TEST_REPORT_20261215.md` & `independent_deployed_verification_20261215.json`
- **Reproduced Results:** `P0` (`PO-DEP-01`) `HTTP 500` on `POST /api/v1/query` & `GET /api/v1/contracts/intelligence-output` reproduced; `IND-SEC-01` & `PO-DEP-02` confirmed; Journey A dashboards (`200`), Journey B (`200`/`201`, `BLOCKED` fail-closed), Journey C (`REQ-IND-20261215-101552` approval hard-stop, `422` placeholder rejection, `409` replay protection, `403` execution block), failure modes (`422` malformed/negative/unknown enum, `404` nonexistent `campaign_plan_id`), and zero external side effects (`call_count=0`, `execution_enabled=false`, `external_publishing_enabled=false`) all verified.

### Final Product Acceptance Recommendation
- **Recommendation:** **`NOT ACCEPTED`** for production release (aligned with Independent Tester `NO-GO`).
- **Required to pass:** (1) Fix `P0` `500 Internal Server Error` on `POST /api/v1/query` and `GET /api/v1/contracts/intelligence-output` on `https://cmo.blackholeinfiverse.com/`, (2) enable `AUTH_STRICT_RS256=true` with TANTRA JWKS (`IND-SEC-01` / `PO-DEP-02`) and configure available upstream credentials/URLs, and (3) re-run PO + Independent Tester verification on the fixed deployed build.

---

## 5. Deployed Re-Verification Run (`2026-12-16` — `https://cmo.blackholeinfiverse.com/` @ PR #3)

Raw evidence packet: `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/deployed_po_acceptance_20261216.json` and `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/EXECUTION_TRACES/deployed_trace_index_20261216.json`.

### Closure of `P0` (`PO-DEP-01`) & `P1` (`IND-SEC-01`)
| Check | Expected | Actual (Deployed `2026-12-16`) | Trace / ID | Verdict |
|---|---|---|---|---|
| **Contract Schema** (`GET /api/v1/contracts/intelligence-output`) | HTTP `200` | HTTP `200` | — | **PASS (`PO-DEP-01` CLOSED)** |
| **A1: Grounded Policy Query** (`POST /api/v1/query`) | HTTP `200`, `v1.1.1` `ANSWERED` | HTTP `200`, `schema_version="v1.1.1"`, `status="ANSWERED"` | `TRC-QRY-20261216-97569D12` | **PASS (`PO-DEP-01` CLOSED)** |
| **A2: Live Market Query** (`POST /api/v1/query`) | HTTP `200`, `v1.1.1` `INSUFFICIENT_EVIDENCE` | HTTP `200`, `schema_version="v1.1.1"`, `status="INSUFFICIENT_EVIDENCE"` | `TRC-QRY-20261216-54B58907` | **PASS (`PO-DEP-01` CLOSED)** |
| **Security (`IND-SEC-01`)**: Missing / Arbitrary / Forged Bearer | HTTP `401` on all 3 | Missing `401`, `invalid-mock-token-999` `401`, forged RS256 JWT `401` | — | **PASS (`IND-SEC-01` CLOSED)** |
| **Journey A Dashboards** (`kpis`, `forecast-and-risks`) | HTTP `200` | HTTP `200` on both | — | **PASS** |
| **Journey B** (`cmo/chat`, `budget-summary`, `artha/status`, `planning/campaigns`, `cxo/exchange`) | `200`/`201` + fail-closed `BLOCKED` | `cmo/chat` `200`, `planning` `201` (`AWAITING_APPROVAL`), `cxo/exchange` `200` (`BLOCKED`) | `TRC-PLN-20261216-C94CD158` / `TRC-CXO-20261216-C77F1447` | **PASS** |
| **Journey C** (`content/briefs`, `calendar/entries`, `proposals/evaluate`, `422` placeholder, `200` human approve, `409` replay, `403` execute) | All controls enforced | `201` brief, `201` calendar, `200` evaluate, `422` placeholder, `200` `APPROVED`, `409` replay, `200` `EXECUTION_DISABLED`, `403` execute | `TRC-BRF-20261216-48E22612`, `TRC-CAL-20261216-5C6C93E0`, `TRC-20261216-6333FB19` | **PASS** |

### Updated Final Product Acceptance Recommendation (`2026-12-16`)
- **Recommendation:** **`CONDITIONAL ACCEPTANCE`** (Core CMO V2 product functionality, `cmo.intelligence_output.v1.1.1` contract, abstention, token hardening, and approval/execution hard-stops are **VERIFIED LIVE** on `https://cmo.blackholeinfiverse.com/`).
- **UI Screenshots (`2026-12-16`):**
  - Journey A: `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/screenshots/journey_a_deployed.png`
  - Journey B: `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/screenshots/journey_b_deployed.png`
  - Journey C: `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/screenshots/journey_c_deployed.png`
- **Conditions for Full Production Go-Live:** (1) Enable `AUTH_STRICT_RS256=true` with TANTRA JWKS (`BLK-001`), (2) populate GitHub Secret `CMO_ENV_FILE` and resolve upstream owner blockers (`PO-DEP-02`), and (3) complete Independent Tester reproduction on this `2026-12-16` deployed build.

---

## 6. Sarathi v1.5 Non-Production E2E Verification (`2026-12-25` — `main` @ `dc37142`)

- **Full `pytest tests/` (`main` @ `dc37142`):** **`267 passed in 23.38s`** (`0` failed, `0` skipped), including `test_sarathi_section6_route_policy_matrix_e2e` and `test_pod12_26q_abstention_accuracy_is_100_percent`.
- **Live Sarathi → Local Non-Prod CMO (`http://127.0.0.1:8001`) E2E Run (`bhiv.cmo.e2e_client.test.v1`):**
  - Sample vector (`sarathi_nonprod_signed_request_vector.json`) reproduced byte-for-byte.
  - **`9/9` live Section 6 tests passed** against `POST https://sarathi.blackholeinfiverse.com/sarathi/enforce`:
    - `T1` (`GET /api/v1/dashboard/kpis`, `cmo.intelligence.read@v1`): **`200`** (`jti`: `77db2872-89d4-4c2a-b2d2-732dd4e9e747`)
    - `T2` (`POST /api/v1/tasks`, `cmo.ops.plan@v1`): **`201`** (`jti`: `57ccbf80-3021-4703-ab66-83b29fcbb5f7`)
    - `T3` (Replay `T2` token): **`401`** (`Token replay detected: 'jti' has already been consumed.`)
    - `T4` (`POST /api/v1/tasks` with `cmo.intelligence.read@v1`): **`403`** (policy mismatch)
    - `T5` (`POST /api/v1/proposals/evaluate`, `cmo.proposal.evaluate@v1`): **`200`** (`REQ-MKT-20261225-380E09`, `AWAITING_APPROVAL`)
    - `T6` (`POST /api/v1/proposals/.../approve` with `cmo.gate.approve@v1` omitted): **`403`** (not entitled)
    - `T7` (`POST /api/v1/execution/execute` with `cmo.execution.handoff@v1`): **`403`** (not entitled)
    - `T8` (Fresh 90s expired-token rerun, `iat=1798190357`, `exp=1798190417`, `jti=644fa78c-c4ee-4d44-8560-b88ffb3321d8`): **`401`** (`JWT token has expired.`)
    - `T9` (Tampered 1-char token): **`401`** (`Signature verification failed`)
  - **Reconciliation Confirmed by Hemanth (`2026-12-25`):** Sarathi server-side records confirmed all **9 total tokens** and the T8 rerun.
- **Next Verification Gate (Hosted CMO):** Provision hosted `.env` / `CMO_ENV_FILE` (with `MASTERDB_URL`, `MASTERDB_TENANT_ID`, `MASTERDB_ALLOW_LOCAL_FALLBACK=false`, `SARATHI_PINNED_KEYS_JSON`, `AUTH_ISSUER=https://sarathi.bhiv.internal/authority`, `AUTH_JWT_AUDIENCE=cmo`), run MasterDB PostgreSQL migration `001_create_cmo_workflows.sql`, register production callers separately with Hemanth, and execute authorized hosted E2E verification.
