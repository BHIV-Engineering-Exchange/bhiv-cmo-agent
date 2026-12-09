# CMO Product Acceptance Report (`CMO_PRODUCT_ACCEPTANCE.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-12` |
| **Version** | `1.0.0` (Day 3 Verification Run) |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Branch / Baseline** | `feat/cmo-v2-convergence-po` @ `09ace26` (reconciled with Rupam's `PO-DEF-01` & `PO-DEF-06` fixes) |
| **Environment Exercised** | Local FastAPI `TestClient(create_app())` in isolated `.venv` (Python 3.11.9, `numpy==1.26.4`) — `VERIFIED NON-PRODUCTION` |
| **Current PO Verdict** | **`NOT ACCEPTED`** *(Day 3 19:00 IST gate — `PO-DEF-01` & `PO-DEF-06` now FIXED locally on `09ace26`, but `PO-DEF-02` live search, Rhugved on leave, zero `VERIFIED LIVE` integrations, and no deployed target remain release-blocking)* |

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

## 2. Abstention & Contract Fixes Verified on `09ace26` (`PO-DEF-06` & `PO-DEF-01`)

- **`PO-DEF-01` (`FIXED` on `09ace26`):** `src/evidence_rag/api/schemas.py` and `src/evidence_rag/api/routes/query.py` now emit `"schema_version": "v1.1.1"`.
- **`PO-DEF-06` (`FIXED` on `09ace26`):** `src/evidence_rag/generation.py` now enforces an abstention guard for unbacked live-research queries, returning `INSUFFICIENT_EVIDENCE` with `confidence: null` (`TRC-QRY-20261209-B2838FF0`).
- **Regression & Functional Re-Run on `09ace26`:** **`62 passed in 6.46s`** (`test_phase1_convergence_alignment.py` + all 6 functional journey suites).

---

## 3. PO Decisions on Open Convergence Items

1. **Rhugved's Blocked Items (On Leave 2–3 Days):** Keep **`BLOCKED`** for the 72-hour gate (`POD-06`, `CMO-P1-14`, `GAP-22`, deployment, live search path, `--queries`/`--output` flags) unless leadership assigns an interim runtime owner.
2. **Platform Owner Confirmations:** Confirmed **Nupur (`MDU`)**, **Prakash (`VAJRA`)**, **Ashmit (`ARTHA` / `MANTRA` / `YANTRA`)**, and **Rudra (`Workflow Executor`)** as recorded in `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/BIQOS_SYSTEM_INTEGRATION_MATRIX.csv`.
3. **MASTERDB `WorkflowRecord` Persistence:** **Option C** locked — keep local `records.json` for Phase 1; remote `NIYANTRAN` / `WorkflowRecord` persistence remains `BLOCKED` until Phase 2 schema approval.
