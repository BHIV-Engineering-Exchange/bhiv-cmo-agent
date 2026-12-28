# CMO V2 — 16-Module Gap Map (Product Owner Baseline)

- **Owner:** Pratik Bhuwad (Product Owner)
- **Scope Reference:** *CMO V2 Full-Spectrum Completion & Ecosystem Integration* (Section 2)
- **Status Vocabulary:** `VERIFIED LIVE`, `VERIFIED NON-PRODUCTION`, `SIMULATED`, `PROPOSED`, `BLOCKED`, `UNKNOWN`
- **Codebase Inspected:** `frontend/src/components/Sidebar.jsx`, `frontend/src/App.jsx`, `src/evidence_rag/api/routes/`

---

## Summary
Currently, `frontend/src/components/Sidebar.jsx` exposes **11 UI modules** (6 executive + 5 operations), whereas the CMO V2 Full-Spectrum scope requires **16 distinct product areas**, each with working UI, backend behavior, real or explicitly labelled data source, provenance, role checks, error/empty states, and an acceptance test.

---

## 16-Module Gap Map

| # | Required Product Area | What Exists in Code | Current Status | Key Gaps to Close |
|---|---|---|---|---|
| **1** | **Executive Command Center** | `command-center` in `frontend/src/App.jsx`; `/api/v1/dashboard/kpis` | `SIMULATED` | KPIs are `cmo_store.py` fixtures; needs real source-backed metrics or explicit `UNKNOWN` for missing ones, plus **BIQOS shared shell** discovery. |
| **2** | **Strategy & Objectives** | `strategy-okrs` in `frontend/src/App.jsx`; `/api/v1/dashboard/strategy-progress` + `/api/v1/query` | `SIMULATED` | Strategic initiatives are fixtures; needs persisted OKR/strategy state + reforecasting loop. |
| **3** | **Market Intelligence** | `market-intel` in `frontend/src/App.jsx`; `/api/v1/query` (`v1.1.1`) | `VERIFIED NON-PRODUCTION` (local) / `BLOCKED` (live) | `MASTERDB` (`BLK-002`) and live online search (`PO-DEF-02`) are `BLOCKED`; currently queries 4 local corpus docs (20 chunks). |
| **4** | **Brand & Reputation** | `brand-positioning` in `frontend/src/App.jsx` (`GroundedQueryPanel`) | `BLOCKED` | **0 Brand docs** in corpus (abstains cleanly); missing reputation/crisis signal feed and response-recommendation workflow. |
| **5** | **Product Marketing & GTM** | `gtm-launch` in `frontend/src/App.jsx` (`ProposalWorkflow`, `/api/v1/proposals/*`) | `BLOCKED` (GTM corpus) / `VERIFIED NON-PRODUCTION` (proposals) | **0 GTM docs** in corpus; UI currently only runs campaign proposal evaluation, not full product/positioning/GTM milestone planning. |
| **6** | **Growth & Revenue Pipeline** | **No dedicated module** (only 1 KPI card on Command Center) | `PROPOSED` / Missing | Needs dedicated UI view, backend endpoints, and real/labelled pipeline source + empty/error states. |
| **7** | **Customer Lifecycle & CX** | `customer-cx` in `frontend/src/App.jsx` (`GroundedQueryPanel`) | `BLOCKED` | **0 Customer docs** in corpus; live CRM retention/expansion cohorts are not connected. |
| **8** | **Portfolio & Campaign Calendar** | `campaigns-calendar` in `frontend/src/App.jsx`; `/api/v1/planning/campaigns`, `/api/v1/calendar/entries` | `VERIFIED NON-PRODUCTION` (CRUD) / `SIMULATED` (portfolio) | CRUD works via `cmo_ops.py`; portfolio summary is simulated; needs role checks and acceptance test coverage. |
| **9** | **Budget, Forecast & ROI** | `budget-roi` in `frontend/src/App.jsx`; `/api/v1/dashboard/budget-summary`, `/api/v1/artha/*` | `SIMULATED` (budget) / `BLOCKED` (ARTHA prod) | `ARTHA` prod DB empty & `ARTHA_API_TOKEN` sync pending (`ARTHA-DB-01`); forecast chart is simulated. |
| **10** | **Team & Agency Operating Room** | `team-agencies` in `frontend/src/App.jsx`; `/api/v1/tasks` | `VERIFIED NON-PRODUCTION` (tasks) / `SIMULATED` (capacity) | Task CRUD works; team/agency capacity numbers are simulated. |
| **11** | **Content & Creative Studio** | `content-studio` in `frontend/src/App.jsx`; `/api/v1/content/briefs` | `VERIFIED NON-PRODUCTION` | Briefs hold at `DRAFT_AWAITING_APPROVAL`; needs full 7-state approval lifecycle & `Workflow Executor` linkage. |
| **12** | **Performance & Experiments** | **No dedicated module** (forecast/risks live under Command Center & `analytics-approvals`) | `PROPOSED` / Missing | Needs dedicated UI + backend behavior for experiment tracking, attribution caveats, and campaign outcomes. |
| **13** | **Executive / Board Reporting** | Merged inside `analytics-approvals` in `frontend/src/App.jsx` | `SIMULATED` / Partial | Needs dedicated Board Reporting view + **Niyantran Kendra** linkage (Raj) for executive visibility. |
| **14** | **Decision & Approval Center** | Merged inside `analytics-approvals` + `/api/v1/governance/*` + `/api/v1/proposals/*` | `VERIFIED NON-PRODUCTION` | Staging live approve/reject write (`TC-APP-03`) still open; needs unified 7-state lifecycle (`DRAFT`, `IN_REVIEW`, `AWAITING_APPROVAL`, `APPROVED`, `REJECTED`, `EXPIRED`, `CANCELLED`). |
| **15** | **CMO Operating Plan & Calendar** | **No dedicated module** (only channel `campaigns-calendar` exists) | `PROPOSED` / Missing | Needs dedicated CMO-level operating plan & governance calendar view + backend endpoints. |
| **16** | **Settings, Governance & Audit** | **No dedicated module** (only `AuthModal` + `/api/v1/integrations/status` inside `analytics-approvals`) | `PROPOSED` / Partial | Needs dedicated module showing `TANTRA` auth, `VAJRA` SHA-256 verification, **Pravah** runtime/deployment linkage (Rayyan/Alay), `MDU` status (`DRAFT`), `Bucket` refs, `InsightFlow`/`PRANA`, and audit logs. |
