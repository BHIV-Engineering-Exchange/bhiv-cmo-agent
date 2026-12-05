# CMO Workflow & State Contracts (`CMO_WORKFLOW_AND_STATE_CONTRACTS.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-04` |
| **Version** | `2.0.0` |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Task Reference** | CMO Agent V2 \| Three-Owner Convergence Task — Task A (Deliverable 4) |
| **Alignment** | `cmo_schemas.py`, `workflow_schemas.py`, `cmo.workflow_approval.v2` |

---

## 1. Purpose

Defines the canonical workflows, state machines, allowed transitions, server-side invariants, and failure/abstention states across all CMO domains so Rupam (intelligence contracts) and Rhugved (runtime/API) share one unambiguous behavioral contract.

---

## 2. Canonical Proposal & Governance State Machine (`cmo.workflow_approval.v2`)

### 2.1 States
- `DRAFT` — Initial user input before evaluation.
- `IN_REVIEW` — Active evaluation in `DecisionWorkflow.evaluate_proposal()`.
- `AWAITING_APPROVAL` — Evaluation complete; **mandatory hard stop** (`approval: null`).
- `INSUFFICIENT_EVIDENCE` — Certified abstention (e.g., Linear TV or missing corpus); `recommendation: null`. **Non-approvable.**
- `CONFLICT_DETECTED` — Explicit policy contradiction detected (`DOC-009/020`, `DOC-024/025`); requires resolution.
- `APPROVED` — Explicit named human approval recorded (with `trace_id` and notes). **Still triggers zero external execution while Workflow Executor is `BLOCKED`.**
- `REJECTED` — Explicit named human rejection recorded.
- `EXPIRED` — Approval window elapsed (>48h freshness SLA or cycle end).
- `CANCELLED` — Withdrawn by requester prior to final decision.

### 2.2 Allowed Transitions & Server-Side Invariants
| From State | To State | Trigger / Actor | Server-Side Guard |
|---|---|---|---|
| `DRAFT` | `IN_REVIEW` | `POST /api/v1/proposals/evaluate` | Input validation (`budget > 0`, non-empty title/proposal) |
| `IN_REVIEW` | `AWAITING_APPROVAL` | `DecisionWorkflow` | Grounded evidence retrieved; cap variances flagged; `approval` forced to `null` |
| `IN_REVIEW` | `INSUFFICIENT_EVIDENCE` | `DecisionWorkflow` | Missing/unsupported channel evidence; metrics forced to `null` |
| `IN_REVIEW` | `CONFLICT_DETECTED` | `DecisionWorkflow` | Contradictory policy pairs detected |
| `AWAITING_APPROVAL` | `APPROVED` / `REJECTED` | `POST /api/v1/proposals/{id}/approve` or `/reject` | Validated human reviewer identity (`QA-001`), non-empty notes, `trace_id` logged |
| `APPROVED` / `REJECTED` / `INSUFFICIENT_EVIDENCE` | *(Any decision)* | Replay attempt | **REJECTED (`409 Conflict` / `400 ValueError`)** — immutable finalized state (`QA-002`, `AC-6`) |

---

## 3. Domain Workflow Contracts

| Domain | Workflow Trigger | Core Steps (Operating Loop) | Output State / Artifact | Authority Gate |
|---|---|---|---|---|
| **Strategy & OKRs** | Quarterly review or TMS direction update | `SENSE` (OKRs/outcomes) → `DIAGNOSE` (drift) → `SET DIRECTION` (draft OKR change) → `GOVERN` | Strategy Change Proposal (`AWAITING_APPROVAL`) | `STRATEGY_GATE` (TMS / GC SHAKTI) |
| **Campaign Portfolio** | User submits campaign brief (`S-13`) | `PLAN` → `DIAGNOSE` (retrieve `DOC-MKT-001..003`, check caps) → `GOVERN` (halt) | `WorkflowRecord` (`AWAITING_APPROVAL` or `INSUFFICIENT_EVIDENCE`) | `BUDGET_GATE` / `EXECUTION_GATE` |
| **GTM & Product Launch** | Launch milestone created | `PLAN` (readiness checklist) → `COORDINATE` (cross-team tasks) → `GOVERN` | GTM Readiness Package (`DRAFT` → `AWAITING_APPROVAL`) | `BRAND_LEGAL_GATE` / `EXECUTION_GATE` |
| **Growth & Demand** | Funnel anomaly or weekly review | `SENSE` (leads/MQL/CAC) → `DIAGNOSE` → `PLAN` (experiment brief) → `REFORECAST` | Experiment Proposal (`PROPOSED` / `AWAITING_APPROVAL`) | `BUDGET_GATE` (if paid) |
| **Budget & ROI (ARTHA)** | Budget reallocation request or month-end | `SENSE` (ARTHA read-only) → `DIAGNOSE` (variance) → `GOVERN` | Budget Reallocation Proposal (**zero ARTHA writes**) | `BUDGET_GATE` |
| **Content & Creative** | Campaign brief approved for drafting | `PLAN` (draft copy) → `DIAGNOSE` (brand/compliance check) → `GOVERN` | Creative Asset (`DRAFT` → `AWAITING_APPROVAL`) | `BRAND_LEGAL_GATE` |
| **Team & Agency Ops** | Capacity >85% or new vendor request | `SENSE` (utilization) → `COORDINATE` (rebalance) → `GOVERN` | Vendor/Retainer Request (`AWAITING_APPROVAL`) | `VENDOR_CONTRACT_GATE` |
| **Performance & Reporting** | Campaign end or monthly close | `MEASURE` (`cmo.campaign_outcome.v2`, `null` on missing) → `LEARN` → `REFORECAST` | Board Report + Replay Trace (`Bucket / InsightFlow`) | Read-only (no external mutation) |

---

## 4. 5-Gate Decision Queue State Model (`cmo_schemas.py` / `decision_queue.json`)

For executive decisions surfaced on the Command Center (`/api/v1/governance/decision-queue` & `POST /api/v1/governance/decisions/{decision_id}/sign-off`):
- **States:** `PENDING` → `APPROVED` | `REJECTED` | `DEFERRED`
- **Gates:** `STRATEGY_GATE`, `BUDGET_GATE`, `BRAND_LEGAL_GATE`, `VENDOR_CONTRACT_GATE`, `EXECUTION_GATE`
- **Invariant:** Every transition appends an immutable `DecisionAuditEntry` with `actor`, `timestamp`, `decision`, `notes`, and `trace_id`.
