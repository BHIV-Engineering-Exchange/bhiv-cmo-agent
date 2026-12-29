# Full-Spectrum Demo Script & Recording Link (Section 9)

- **Status:** `LIVE WALKTHROUGH VERIFIED (UNAUTHENTICATED / FAIL-CLOSED)` — Ready for 16:00 IST Live Demo
- **Demo Owners:** Pratik Bhuwad (PO), Rhugved (Runtime/UI), Rupam Patne (Intelligence)
- **Target URL:** `https://cmo.blackholeinfiverse.com` (verified post-deploy on `main` @ `4cccc22`)
- **Recording Link:** [cmo_v2_full_spectrum_16_module_live_demo.mp4](./cmo_v2_full_spectrum_16_module_live_demo.mp4) (`CMO_V2_FULL_SPECTRUM_COMPLETION/cmo_v2_full_spectrum_16_module_live_demo.mp4` on `main`)

## Post-Deploy Live Walkthrough Verification (`2026-12-29 16:01 IST`)
- **BIQOS Shell & P0 Security:** Topbar shows `BIQOS · CMO Executive Suite`. Unauthenticated load shows `Authentication Required: Missing Authorization header. An authoritative Bearer token is required.` Module 16 confirms `PUBLIC DEV TOKEN: REVOKED / DISABLED`, `CALLER BEARER TOKEN: Missing (401 Fail-Closed)`, `API HEALTH: OK`, and `WORKFLOW EXECUTOR: EXECUTION_DISABLED`.
- **All 16 Numbered Modules Live:** Verified all 16 modules (`1. Executive Command Center` through `16. Settings, Gov & Audit`) in the sidebar (`BIQOS / BHIV Suite (16 Areas)`).
- **Truthfulness & Honesty Labels:** Fixture-backed panels display `SIMULATED`; unconnected live metrics/CRM/telemetry display `UNKNOWN`; Niyantran Kendra linkage displays `BLOCKED` when unauthenticated/unavailable. Zero fake live numbers displayed.

> **Hard Demo Rule:** Run strictly against the frozen RC1 build with **no hidden mocks or manual data patching**. Any fixture-backed panel must be called out as `SIMULATED`, missing live metrics as `UNKNOWN`, and unavailable external integrations as `BLOCKED`. If any P0 security, abstention, data-integrity, or authority-boundary gate is open, label the session a **development walkthrough** rather than release acceptance.

---

## Step-by-Step Demo Walkthrough (Section 9)

### 1. Enter Through BIQOS / CXO Suite & Verify P0 Security
- **Action:** Open BIQOS / CXO Suite and navigate to CMO (`https://cmo.blackholeinfiverse.com`).
- **Show:**
  - CMO discoverable inside the shared BIQOS/CXO navigation (`BIQOS · CMO Executive Suite`), reusing shared identity and design system (no parallel shell).
  - Open **16. Settings, Governance & Audit** (or inspect `GET /api/v1/auth/session`) to confirm `token: null` and `mode: "tantra_auth_required"` (public `cmo-session-dev-token` is disabled/revoked).
  - Authenticate with a valid TANTRA Sarathi EdDSA Bearer token via **Configure TANTRA Token** (`AuthModal`).

### 2. Executive Command Center (`1. Executive Command Center`)
- **Action:** View **1. Executive Command Center** for `Q4-FY26`.
- **Show:**
  - All 6 KPI cards, Strategy Progress, Campaign Portfolio, Budget Allocation, and Revenue Forecast explicitly carry **`SIMULATED`** badges where fixture-backed (`cmo_store.py`), and **`UNKNOWN`** when live backend data is unavailable (never `0` or fake live numbers).
  - Live `ARTHA` read-only adapter status (`ARTHA_CONNECTED` or `BLOCKED` / `UNAVAILABLE`).

### 3. Strategy, Market/Customer/Competitor Intelligence, Provenance & Abstention
- **Action:** Open **2. Strategy & Objectives** and **3. Market Intelligence** (`POST /api/v1/query`).
- **Show:**
  - Run an answerable query (e.g., *"What is the maximum daily spend limit for Google Ads and LinkedIn?"*).
  - Point out strict `cmo.intelligence_output.v1.1.1` structure:
    - Separation of `verified_facts`, `inferences`, `assumptions`, `unknowns`, `confidence`, and `freshness`.
    - Exact `doc_id`, `chunk_id`, `char_offset`, quote span, and `trace_id`.
  - Run an unsupported query (e.g., *"What is our Q4 2027 semiconductor budget in Osaka?"* or Linear TV spend).
  - Confirm **100% abstention**: returns `INSUFFICIENT_EVIDENCE`, `confidence: null`, and zero hallucinated metrics.

### 4. Navigate All 16 Product Areas
- **Action:** Walk through all 16 sidebar items to prove working UI, backend behavior, provenance/status labels, and empty/error states (no static menu entries):
  1. `1. Executive Command Center`
  2. `2. Strategy & Objectives`
  3. `3. Market Intelligence`
  4. `4. Brand & Reputation`
  5. `5. Product Marketing & GTM`
  6. `6. Growth & Revenue Pipeline`
  7. `7. Customer Lifecycle & CX`
  8. `8. Portfolio & Campaign Cal` (create/list campaign or calendar entry via `/api/v1/planning/campaigns` & `/api/v1/calendar/entries`)
  9. `9. Budget, Forecast & ROI` (budget summary + read-only `ARTHA` economics)
  10. `10. Team & Agency Room` (internal tasks CRUD via `/api/v1/tasks`)
  11. `11. Content & Creative Studio` (grounded brief held at `DRAFT_AWAITING_APPROVAL` via `/api/v1/content/briefs`)
  12. `12. Performance & Experiments` (forecast + experiment readiness with non-causal attribution caveat)
  13. `13. Executive / Board Reporting` (board summary, risks, Cross-CXO dispatch, Niyantran Kendra linkage)
  14. `14. Decision & Approval Center` (5-gate queue, 7-state approval lifecycle, Workflow Executor hard-stop)
  15. `15. CMO Operating Plan` (quarterly priorities + operating calendar milestones)
  16. `16. Settings, Gov & Audit` (TANTRA P0 auth posture + live ecosystem integration status)

### 5. Run All Five Business Journeys (A–E)
- **Journey A — Growth Strategy:** `3. Market Intelligence` / `2. Strategy & Objectives` → retrieve grounded signals & policy → `9. Budget, Forecast & ROI` → `14. Decision & Approval Center` (source-linked plan, assumptions/unknowns, saved state, decision record).
- **Journey B — Product GTM:** `5. Product Marketing & GTM` → `8. Portfolio & Campaign Cal` → `11. Content & Creative Studio` → `10. Team & Agency Room` → `14. Decision & Approval Center` *(note `BLOCKED` status honestly if GTM corpus docs are still absent)*.
- **Journey C — Campaign Operations:** `11. Content & Creative Studio` brief → `5. Product Marketing & GTM` `$30,000` LinkedIn proposal evaluation (`POST /api/v1/proposals/evaluate`) → detects `$15,000` channel cap variance (`DOC-MKT-002`) → halts at `AWAITING_APPROVAL` (`approval: null`) with zero side effects → `14. Decision & Approval Center` → `Workflow Executor` boundary → outcomes/ROI.
- **Journey D — Brand / Customer:** `4. Brand & Reputation` & `7. Customer Lifecycle & CX` → demonstrate grounded policy retrieval and clean abstention/uncertainty trace where live CRM/brand corpus is absent (`BLOCKED`).
- **Journey E — Executive Management:** `13. Executive / Board Reporting` → portfolio, team/agency, budget, risks watchlist, Cross-CXO envelope (`cmo.cxo_exchange.v1`), and board decision tracking.

### 6. Approval Hard-Stop, Named Human Approval & Workflow Executor-Only Execution
- **Action:** In **5. Product Marketing & GTM** and **14. Decision & Approval Center**:
  - Show that evaluated proposals stop at `AWAITING_APPROVAL` (`approval: null`) with zero external API calls, spend, or ledger writes.
  - Show the enforced 7-state lifecycle: `DRAFT`, `IN_REVIEW`, `AWAITING_APPROVAL`, `APPROVED`, `REJECTED`, `EXPIRED`, `CANCELLED`.
  - Show **Workflow Executor** status (`CMO_EXECUTION_ENABLED=false` or dry-run `exec-cmo-dryrun-*`) as the sole authorised execution engine.

### 7. Niyantran Kendra & Pravah Linkage
- **Action:** Show **13. Executive / Board Reporting** and **16. Settings, Governance & Audit**.
- **Show:**
  - **Niyantran Kendra (Raj):** Executive linkage for CMO status, decisions, risks, and approvals.
  - **Pravah (Rayyan / Alay):** Runtime/deployment health, release commit/image tag, and DevOps linkage.

### 8. Bucket, VAJRA & MDU
- **Action:** In **16. Settings, Governance & Audit** (and `/api/v1/integrations/status` / `/api/v1/contracts/intelligence-output`):
  - **Bucket (Siddhesh Narkar):** Show existing evidence retrieval reference (`TRC-BKT-LIVE-VRF-01`).
  - **VAJRA:** Show SHA-256 canonical digest / hash anchoring verification (or `BLOCKED` if interface unavailable).
  - **MDU (Nupur / Alay):** Show `cmo.intelligence_output.v1.1.1` registered as `DRAFT` (`BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001`) with **no unauthorised promotion**.

### 9. Demonstrate Failure Behaviour (Mandatory Gate Proofs)
1. **Unsupported Query:** Query outside corpus → `INSUFFICIENT_EVIDENCE`, `confidence: null` (100% abstention).
2. **Unavailable `MASTERDB`:** When `MASTERDB` is unreachable/blocked, retrieval fails safely / abstains rather than silently serving stale local fallback on a claimed live path.
3. **Denied / Expired Access:** Unauthenticated or forged Bearer token, or caller without `cmo.gate.approve@v1`, fails closed with `HTTP 401` / `HTTP 403`.
4. **Invalid Reviewer & Idempotent Retry:** Blank/placeholder reviewer (`"Prof_Evaluator"`) rejected (`HTTP 400`); duplicate approval/sign-off on finalized record rejected (`HTTP 409 Conflict`).
