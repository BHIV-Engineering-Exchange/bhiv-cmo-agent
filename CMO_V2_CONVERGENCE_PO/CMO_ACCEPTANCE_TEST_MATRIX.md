# CMO Acceptance Test Matrix (`CMO_ACCEPTANCE_TEST_MATRIX.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-07` |
| **Version** | `2.0.0` |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Task Reference** | CMO Agent V2 \| Three-Owner Convergence Task — Task A (Deliverable 7) |

---

## 1. Phase 1 Acceptance Test Matrix

| Test ID | Category | Scenario / User Journey | Input / Trigger | Expected System & API Behavior | Pass Criteria | Current Evidence / Status |
|---|---|---|---|---|---|---|
| **AT-01** | **User Journey (J2)** | $30,000 LinkedIn Campaign Evaluation (`REQ-MKT-2026-LI-01`) | `POST /api/v1/proposals/evaluate` with `$30,000` LinkedIn budget | Retrieves `DOC-MKT-001..003`, flags `$15,000` cap variance, emits `APPROVE_WITH_CONDITIONS`, halts at `AWAITING_APPROVAL` (`approval: null`). | Zero external calls; `trace_id` logged; citations valid. | `VERIFIED NON-PRODUCTION` *(local trace)* |
| **AT-02** | **Authority Boundary** | Invalid / Placeholder Reviewer Rejection | `POST /api/v1/proposals/{id}/approve` with `""` or `"Prof_Evaluator"` | Server rejects with HTTP `400` / `ValueError`. Record remains `AWAITING_APPROVAL`. | Zero state mutation; audit log records rejection. | `VERIFIED NON-PRODUCTION` |
| **AT-03** | **Authority Boundary** | Valid Human Approval + Replay Protection | Valid named reviewer + notes, followed by second approve/reject call | First call transitions to `APPROVED` with `trace_id`; second call returns HTTP `409 Conflict` (`Request already finalized`). | Immutable finalized state; Workflow Executor remains `BLOCKED`. | `VERIFIED NON-PRODUCTION` |
| **AT-04** | **Unknown / Null Handling** | Unsupported Channel Abstention (`DEFECT-SEMANTIC-001`) | Proposal or query requesting Linear TV metrics/spend | System abstains with `INSUFFICIENT_EVIDENCE`, `metrics: null`, `recommendation: null`. | Zero hallucinated numbers; non-approvable state. | `VERIFIED NON-PRODUCTION` |
| **AT-05** | **Evidence Display** | Citation Grounding & Quote Span (`QA-014`) | `POST /api/v1/query` or `S-14` Evidence Drawer | Displays `doc_id`, `chunk_id`, `char_offset`, freshness status, and non-null quote span. | No `quote: null` on supported claims; `escapeHtml()` applied. | `VERIFIED NON-PRODUCTION` *(`phase1_query_v1_1_answered.json`)* |
| **AT-06** | **Simulation Honesty** | Command Center KPIs & Offline Fallback (`CMO-P1-04`) | Load `S-01` (`GET /api/v1/dashboard/*`) or simulate API down | Fixture-backed KPIs display explicit `SIMULATED` badge; API failure surfaces `API_UNAVAILABLE` (never silent fake numbers). | Zero unlabelled simulated metrics. | `VERIFIED NON-PRODUCTION` *(`phase1_dashboard_simulated_traces.json`)* |
| **AT-07** | **Approval Routing (5-Gate)** | 5-Gate Queue Sign-Off (`S-15`) | `POST /api/v1/governance/decisions/{decision_id}/sign-off` across `BUDGET_GATE` / `STRATEGY_GATE` | Persists decision & `DecisionAuditEntry` to `decision_queue.json` with `trace_id`. | Audit trail preserved; invalid gate/decision rejected. | `VERIFIED NON-PRODUCTION` *(`phase1_pytest_raw_output.txt` 16/16 Command Center tests)* |
| **AT-08** | **Failure States** | Missing/Invalid Auth, Timeout, Unavailable Dependency | Request without TANTRA token, or MASTERDB unreachable | Auth fails closed (`401/403`); MASTERDB down fails over cleanly to `LOCAL_STORE_FALLBACK` with explicit status. | No unhandled 500s; no secret leakage. | `VERIFIED NON-PRODUCTION` *(Local)* / `BLOCKED` *(Prod)* |
| **AT-09** | **User Control** | AI Pause & Modal Accessibility (`S-16`) | Toggle **Pause AI**; press `Escape` on modal | AI recommendations suppressed (raw policy facts only); `Escape` closes modal and restores focus. | WCAG AA keyboard & focus compliance. | `SIMULATED` *(Needs E2E check)* |
