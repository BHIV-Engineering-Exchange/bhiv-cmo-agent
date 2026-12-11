# CMO Product Acceptance Report (`CMO_PRODUCT_ACCEPTANCE.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-12` |
| **Version** | `1.0.0` (Day 3 Verification Run) |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Branch / Baseline** | `feat/cmo-v2-convergence-po` @ `93c7fad` (reconciled with Rhugved's `5da638b`, `20dee93`, `93c7fad`) |
| **Environment Exercised** | Local isolated `.venv` (Python 3.11.9, `numpy==1.26.4`, `NO_PROXY=127.0.0.1,localhost`) — `VERIFIED NON-PRODUCTION` |
| **Current PO Verdict** | **`NOT ACCEPTED`** *(Locally hardened `242/242` on `93c7fad`, but `26Q` abstention `69.23% < 100%` (`POD-12`), `PO-DEF-02` live search missing, zero `VERIFIED LIVE` integrations, no deployed target, and Independent Tester reproduction pending)* |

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

## 2. Runtime & Benchmark Verification on `93c7fad`

- **Full `pytest tests/` (verified locally):** **`242 passed in 13.69s`** (0 failed, 0 skipped).
- **Journeys A, B, C, Failure Suite & Phase 1 Alignment:** **`11 passed in 2.19s`** (`tests/functional/test_convergence_journeys_and_failure_suite.py` + `tests/regression/test_phase1_convergence_alignment.py`).
- **Closed Runtime Items (`VERIFIED NON-PRODUCTION`):** `POD-06` (`/query` `v1.1.1` + `validate_intelligence_output()`), `CMO-P1-14` (JWT `sub` binding), `GAP-22` (`--queries`/`--output` CLI flags), `cmo_ops.py` (`/api/v1/planning/campaigns`, `/content/briefs`, `/calendar/entries`, `/tasks`, `/cxo/exchange`), and fail-closed ecosystem adapters.
- **26Q Benchmark Finding (`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/benchmark_26q_eval.json`):**
  - `mean_recall_at_4=0.9231` (`>= 90%` PASS), `domain_isolation=1.0` (PASS), `citation_validity_rate=1.0` (PASS).
  - **`abstention_accuracy=0.6923` (`9/13`) — FAIL (`POD-12` requires `100%`):** `GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, and `GAP-REP-02` returned `ANSWERED` instead of `INSUFFICIENT_EVIDENCE`, and `ISO-01` returned `INSUFFICIENT_EVIDENCE` instead of `ANSWERED`.

---

## 3. PO Decisions on Open Convergence Items

1. **Runtime & Benchmark Follow-Up:** Rhugved's `93c7fad` closes `POD-06`, `CMO-P1-14`, and `GAP-22` locally; remaining code-level blocker is the `26Q` abstention gap (`69.23%` vs. `100%` `POD-12` gate).
2. **Platform Owner Confirmations:** Confirmed **Nupur (`MDU`)**, **Prakash (`VAJRA`)**, **Ashmit (`ARTHA` / `MANTRA` / `YANTRA`)**, and **Rudra (`Workflow Executor`)** as recorded in `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/BIQOS_SYSTEM_INTEGRATION_MATRIX.csv`.
3. **MASTERDB `WorkflowRecord` Persistence:** **Option C** locked — keep local `records.json` for Phase 1; remote `NIYANTRAN` / `WorkflowRecord` persistence remains `BLOCKED` until Phase 2 schema approval.
