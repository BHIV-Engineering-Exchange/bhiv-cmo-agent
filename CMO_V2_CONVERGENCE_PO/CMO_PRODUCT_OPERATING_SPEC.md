# CMO Product Operating Specification (`CMO_PRODUCT_OPERATING_SPEC.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-01` |
| **Version** | `2.0.0` |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Task Reference** | CMO Agent V2 \| Three-Owner Convergence Task — Task A (Deliverable 1) |
| **Canonical Runtime Path** | Path B: `CMO Kernel (src/evidence_rag/) → FastAPI → MASTERDB` |
| **Status** | `PROPOSED` *(Product Spec ready for Midpoint Convergence with Rupam & Rhugved)* |

---

## 1. Product Vision & Executive Target

**CMO Agent V2** is an evidence-backed **AI Chief Marketing Officer operating system** inside the shared **BIQOS / CXO Suite** workspace. It is **not** a standalone campaign-prompting tool, and it is **not** an autonomous ad-buying bot.

It manages the marketing function end-to-end across strategy, intelligence, brand, product marketing, GTM, growth/pipeline, customer lifecycle, campaign portfolio, budget/ROI, team/agency operations, content, analytics, and executive reporting—strictly within delegated human authority.

---

## 2. Canonical 10-Step Operating Loop

Every CMO capability and workflow operates along this continuous closed loop:

1. **SENSE:** Ingest certified market, customer, campaign, and financial signals from MASTERDB (`cap-cmo-marketing-intelligence`) and ARTHA (read-only), tracking 48-hour freshness SLAs.
2. **DIAGNOSE:** Detect anomalies, policy conflicts (`DOC-009/020`, `DOC-024/025`), budget cap variances (`DOC-MKT-002`), and knowledge gaps (`INSUFFICIENT_EVIDENCE`).
3. **SET DIRECTION:** Align marketing OKRs and priorities with **TMS** strategic direction; propose quarterly/annual adjustments.
4. **PLAN:** Generate evidence-backed campaign proposals, GTM plans, and budget allocations separating **Observed Facts**, **Retrieved Evidence**, **Inferences**, **Assumptions**, **Unknowns**, and **Recommendations**.
5. **COORDINATE:** Sequence work across internal marketing teams, partner agencies, and content/creative workflows without exceeding capacity.
6. **GOVERN:** Route material decisions through the **5 Human Authority Gates** (`STRATEGY_GATE`, `BUDGET_GATE`, `BRAND_LEGAL_GATE`, `VENDOR_CONTRACT_GATE`, `EXECUTION_GATE`) and halt strictly at `AWAITING_APPROVAL`.
7. **EXECUTE (AUTHORISED):** Only after explicit human / **GC SHAKTI** sign-off, hand off authorized execution payloads to the **Workflow Executor** (currently `BLOCKED` / disabled in Phase 1).
8. **MEASURE:** Collect post-campaign outcomes (`cmo.campaign_outcome.v2`), preserving `null` for missing metrics and explicit non-causality disclaimers.
9. **LEARN:** Capture experiment results, rejection reasons, and retrieval accuracy feedback into auditable traces (`Bucket / InsightFlow`).
10. **REFORECAST:** Update pipeline projections, CAC/ROI models, and next-cycle recommendations.

---

## 3. Executive Operating Cadence

| Cadence | Primary Consumer | Trigger | Required CMO Outputs | Primary UI Surface |
|---|---|---|---|---|
| **Daily Briefing** | Founder / CMO Lead | Morning open or `/api/v1/dashboard/*` load | Top KPI deltas, urgent Decision Queue items, active Risk Watchlist alerts, today's top 3 AI recommendations with confidence & evidence links. | Executive Command Center (`Home`) |
| **Weekly Operating Review** | Marketing Lead / Team | Weekly sync | Active campaign portfolio health, pipeline velocity vs. monthly target, team/agency capacity utilization (`%`), pending approvals >48h. | Growth, GTM & Campaigns + Operations |
| **Monthly Performance & Strategy Review** | Founder / CXO / Finance | Month-end close | Actual vs. committed/spent budget (ARTHA-aligned), CAC & ROI trends, OKR initiative progress, A/B test learnings, reforecast adjustments. | Budget & ROI + Performance Reports |
| **Quarterly Planning** | Executive Leadership / TMS | Quarter boundary | Next-quarter OKR proposal, channel mix & budget envelope request, brand/GTM roadmap, vendor/agency retainer renewals (`STRATEGY_GATE`, `BUDGET_GATE`). | Strategy & OKRs + Governance |

---

## 4. Executive Command Center Specification (Home Workspace)

The Executive Command Center must answer **six core executive questions** on one glanceable screen without clutter or deceptive urgency:

1. **What is happening?**
   - Top KPI strip: Marketing Contribution to Revenue, Qualified Pipeline, Brand Health Index, CAC, Marketing ROI, Customer NPS.
   - Campaign Portfolio distribution & Budget Allocation/Burn summary.
   - **Truthfulness Rule:** Any metric not backed by live MASTERDB/ARTHA integration **must** display an explicit `SIMULATED` badge. Missing metrics must display `UNKNOWN` / `null` (never `0` or fabricated numbers).
2. **What matters?**
   - Strategy & OKRs overall progress (`%`) and initiative status (`COMPLETED`, `IN_PROGRESS`, `NEXT`, `AT_RISK`).
   - Revenue & Pipeline Forecast vs. Target.
3. **What are the risks & opportunities?**
   - Risk Watchlist with severity (`HIGH`, `MEDIUM`, `LOW`), evidence pointer, and owner.
   - Team & Agency Capacity utilization (`%`, headcount, agencies, active projects).
4. **What decisions need my approval?**
   - **5-Gate Decision Queue** showing pending items, requested impact, policy/cap variance flags, and one-click **Inspect Evidence → Approve / Reject** flow.
5. **What does the AI CMO recommend?**
   - **Prioritised Recommendations** (max 3–5) with confidence level, expected impact, cited sources, explicit unknowns, and a direct button to open the underlying proposal/evidence.
6. **What are the next actions?**
   - Clear, governed next steps (e.g., review `REQ-MKT-2026-LI-01`, resolve `INSUFFICIENT_EVIDENCE` gap, or inspect via **Omni-Search / CMO Assistant**).

---

## 5. Evidence, Unknowns & Anti-Simulation Standards

1. **Strict Separation of Epistemic Layers:** Every intelligence and recommendation payload must separate `observed_facts`, `retrieved_evidence` (with `doc_id`, `chunk_id`, `char_offset`), `inferences`, `assumptions`, `unknowns`, and `recommendation`.
2. **Certified Semantic Abstention:** When evidence is missing or covers an unsupported channel (e.g., Linear TV), the system **must** return `INSUFFICIENT_EVIDENCE` with `null` metrics and `recommendation: null`.
3. **No Silent Mock Fallbacks:** Frontend clients (`static/js/api.js`) must never silently substitute hardcoded numbers when an API call fails; they must surface an explicit `API_UNAVAILABLE` / `SIMULATED` state.
4. **User Control & Accessibility:** Every workspace must provide plain-language explanations, keyboard navigation (`Escape`, focus management), WCAG AA contrast, and a persistent **User Control Drawer** (*Pause AI*, *Mute*, *Inspect Provenance*, *Revoke Session*).
