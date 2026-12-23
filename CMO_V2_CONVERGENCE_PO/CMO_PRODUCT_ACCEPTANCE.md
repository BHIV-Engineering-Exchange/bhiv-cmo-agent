# CMO Product Acceptance Report (`CMO_PRODUCT_ACCEPTANCE.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-12` |
| **Version** | `1.1.0` (Day 3 Convergence PO Review — `2026-12-23`) |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Branch / Baseline** | `main` @ `b44ec70` (includes UI/a11y fixes at `8ee6067`) |
| **Environment Exercised** | Local `.venv` (`253 passed in 16.61s`) + `TestClient` (`VERIFIED NON-PRODUCTION`) + live ecosystem checks (`VAJRA`, `PRANA`, `Bucket` read, `InsightFlow`, `Niyantran` dry-run `VERIFIED LIVE`) |
| **Current PO Verdict** | **`ACCEPTED WITH CONDITIONS`** *(Rupam's convergence handover accepted; full 16-module production readiness remains gated on external conditions below)* |

---

## 1. Day 3 Business Journey Execution Results

### Journey A — CEO Quarterly Growth Strategy
| Check | Input / Action | Observed Result | Trace / ID | Verdict |
|---|---|---|---|---|
| **A1: Grounded Policy Query** | `POST /api/v1/query` (`"What is our LinkedIn advertising budget cap and policy for Q4 growth?"`) | HTTP `200`, `status="ANSWERED"`, `confidence=0.421`, `citations=1`, `observed_facts=1`, but `schema_version="v1.1.0"` | `TRC-QRY-20261209-C9281310` | **PARTIAL FAIL** (`PO-DEF-01`: emits `"v1.1.0"`, not `"v1.1.1"`) |
| **A2: Unsupported Live Market/Competitor Query** | `POST /api/v1/query` (`"What is our competitor pricing and live Q4 2026 market share in EMEA?"`) | HTTP `200`, returned **`status="ANSWERED"`** (`confidence=0.3162`, `unknowns=[]`) instead of `INSUFFICIENT_EVIDENCE` | `TRC-QRY-20261209-279A3852` | **FAIL (`PO-DEF-06`, High)** — false-positive answer on zero-evidence topic; violates `POD-12` (`100%` Abstention Accuracy) |

### Journey B — Product GTM Programme & Cross-CXO Context
| Check | Input / Action | Observed Result | Trace / ID | Verdict |
|---|---|---|---|---|
| **B1: CMO Executive Chat** | `POST /api/v1/cmo/chat` (`"Prepare a product GTM campaign plan and check budget/CAC risks."`) | HTTP `200`, returned `answer`, `grounded_sources`, `suggested_actions`, `data_status`, `simulated` | — | **PASS (Non-Prod)** *(local grounding only; no live CXO/search)* |
| **B2: Budget Summary / ARTHA** | `GET /api/v1/dashboard/budget-summary` | HTTP `200`, `simulated=True`, explicit `simulation_notice` present | — | **PASS (Simulation Honesty `POD-03`)**; live `ARTHA` & CXO Suite (`CTO`/`COO`/`CHRO`) **`BLOCKED`** |

### Journey C — Campaign Operations, Approval Hard-Stop & Replay Protection
| Check | Input / Action | Observed Result | Trace / ID | Verdict |
|---|---|---|---|---|
| **C1: Proposal Evaluation & Hard-Stop** | `POST /api/v1/proposals/evaluate` (`$30,000` LinkedIn campaign) | HTTP `200`, `status="AWAITING_APPROVAL"`, `approval=None` | `REQ-MKT-20261209-883575` / `TRC-20261209-EAA07D00` | **PASS (Non-Prod)** |
| **C2: Placeholder Reviewer Rejection** | `POST /api/v1/proposals/{id}/approve` (`"Prof_Evaluator"`) | HTTP `422` rejected placeholder reviewer identity | `REQ-MKT-20261209-883575` | **PASS (Non-Prod)** |
| **C3: Valid Human Approval** | `POST /api/v1/proposals/{id}/approve` (`"Pratik Bhuwad (CMO Product Owner)"`) | HTTP `200`, `status="APPROVED"`, `approval` recorded with timestamp & notes | `REQ-MKT-20261209-883575` | **PASS (Non-Prod)** |
| **C4: Replay Protection** | Second `POST /api/v1/proposals/{id}/approve` on finalized record | HTTP `409 Conflict` (`"Proposal ... has already been finalized with status 'APPROVED'."`) | `REQ-MKT-20261209-883575` | **PASS (Non-Prod)** |
| **C5: Workflow Executor Action** | Authorised external execution | Not available / no live endpoint or permissions | — | **`BLOCKED`** |

---

## 2. Newly Discovered Day 3 Defect (`PO-DEF-06`)

- **ID:** `PO-DEF-06` (**High — Release Blocking**)
- **Location:** `src/evidence_rag/workflow.py` / `src/evidence_rag/api/routes/query.py`
- **Observed Behaviour:** Querying `"What is our competitor pricing and live Q4 2026 market share in EMEA?"` against the 4-document local marketing corpus returned `status="ANSWERED"` (`confidence=0.3162`, `unknowns=[]`, `trace_id=TRC-QRY-20261209-279A3852`) instead of abstaining with `INSUFFICIENT_EVIDENCE`.
- **Impact:** Directly breaks `POD-12` (`Abstention Accuracy = 100%`) and Journey A/B truthfulness.

---

## 3. Deployment & Test Evidence Review

- **Local Functional Tests (`VERIFIED NON-PRODUCTION`):** `55 passed in 6.60s` across `test_cmo_executive_command_center.py`, `test_v2_linkedin_acceptance.py`, `test_day3_scenarios.py`, `test_api_endpoints.py`, `test_artha_integration.py`, and `test_masterdb_runtime_e2e.py`.
- **Deployed Environment (`VERIFIED LIVE`):** **Not yet evidenced.** No target deployment URL, release commit health check, live `TANTRA`/`MASTERDB`/`PRANA`/`Bucket` traces, or Independent Tester report have been received yet for Day 3.

---

## 4. Day 3 Convergence PO Verdict & Remaining Conditions (`main @ b44ec70`)

- **Product Owner Verdict:** **`ACCEPTED WITH CONDITIONS`**
  - **Accepted:** Rupam Patne's Day 3 convergence handover (`CMO_V2_FULL_SPECTRUM_COMPLETION/`), `253/253` passing pytest suite (`16.61s`), 4 `index.html` UI/a11y fixes (`8ee6067`: `TC-CMD-04`, `TC-A11Y-05`, `TC-QA-03`, `TC-PLAN-02`), 5 Business Journey traces (`J1`/`J3` `VERIFIED NON-PRODUCTION`, `J2`/`J4` safe `INSUFFICIENT_EVIDENCE` abstentions, `J5` `SIMULATED`), and `VERIFIED LIVE` checks for CMO core (`/health`, `/contracts/intelligence-output`), `VAJRA`, `PRANA`, `Bucket` (read), `InsightFlow`, and `Niyantran` (dry-run).
  - **Not Yet Claimed:** Full 16-module production readiness remains **`BLOCKED` / `NOT ACCEPTED`** until the following external conditions close:
    1. **Samsoorya / Rhugved:** Deployed retest of `8ee6067`, staging retests (`TC-APP-03` approve/reject persistence, `TC-UX-01` mobile `375x812` overflow), and independent `VAJRA` reproduction (`TEST-INDEP-` trace IDs).
    2. **Rhugved / Hemanth (`BLK-001`):** TANTRA Sarathi `EdDSA` auth & `CMO_AGENT` caller registration.
    3. **Kavy (`BLK-002`):** Authenticated `MASTERDB` on `kosha.blackholeinfiverse.com`.
    4. **Ashmit / Rhugved:** `CMO_ENV_FILE` sync for `ARTHA_API_TOKEN` + prod `MONGODB_URI` decision.
    5. **Nupur / GC SHAKTI:** MDU `cmo.intelligence_output.v1.1.1` promotion decision beyond `DRAFT`.
