# CMO Domain Responsibility Map (`CMO_DOMAIN_RESPONSIBILITY_MAP.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-02` |
| **Version** | `2.0.0` |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Task Reference** | CMO Agent V2 \| Three-Owner Convergence Task — Task A (Deliverable 2) |
| **Canonical Runtime Path** | Path B: `CMO Kernel (src/evidence_rag/) → FastAPI → MASTERDB` |
| **Allowed Status Vocabulary** | `VERIFIED LIVE`, `VERIFIED NON-PRODUCTION`, `SIMULATED`, `PROPOSED`, `BLOCKED`, `UNKNOWN` |

---

## 1. Purpose & Boundary Rules

This document defines the explicit responsibilities, inputs, outputs, intelligence dependencies, authority boundaries, and current implementation status for every marketing domain managed by **CMO Agent V2**.

**Constitutional Non-Goals:**
- CMO owns marketing-domain intelligence, planning, proposal evaluation, governance preparation, and reporting.
- CMO **does not** own shared platform infrastructure (MASTERDB, MDU, TANTRA/VAJRA, ARTHA ledger, Workflow Executor, or BIQOS/CXO shell).
- No domain may execute external spend, publishing, vendor commitments, strategy overrides, or permission changes without human / **GC SHAKTI** approval routed through the authorized **Workflow Executor**.

---

## 2. Domain-by-Domain Responsibility Matrix

| # | Domain | Core CMO Responsibility | Key Inputs & Intelligence Sources (Rupam / MASTERDB) | Key Outputs & UI Surface | Authority Boundary (Autonomous vs. Approval Required) | Current Repo Status (Evidence-Backed) |
|---|---|---|---|---|---|---|
| **1** | **Executive Command Center (Daily Briefing)** | Synthesize marketing health, surface what changed, highlight risks/opportunities, prioritize decisions, and recommend next actions. | Aggregated KPIs, OKRs, pipeline, budget, risk watchlist, 5-gate queue (`cmo_store.py`, MASTERDB). | Command Center Home view; Daily Briefing; Decision Queue; Omni-Search (`/api/v1/cmo/chat`). | **Autonomous:** Monitor, summarize, rank, recommend.<br>**Approval:** Any action in Decision Queue. | `SIMULATED` *(API routes in `dashboard.py`, `cmo_chat.py` serve static fixtures from `cmo_store.py`; UI in `static/` is uncommitted WIP)* |
| **2** | **Marketing Strategy & OKRs** | Track quarterly/annual marketing OKRs, align campaigns to TMS strategic direction, and propose strategy adjustments. | TMS strategic direction, quarterly OKRs, performance outcomes (`DOC-MKT-001`). | OKR progress tracker, alignment score, strategy change proposals. | **Autonomous:** Track OKRs, detect drift, draft proposals.<br>**Approval (`STRATEGY_GATE`):** Annual/quarterly strategy changes, major direction shifts (TMS / GC SHAKTI). | `SIMULATED` *(`/api/v1/dashboard/strategy-progress` returns fixture OKRs)* |
| **3** | **Market & Customer Intelligence** | Retrieve grounded market, customer, competitor, and opportunity/threat intelligence with strict provenance, freshness, and abstention. | MASTERDB (`cap-cmo-marketing-intelligence`), `data/marketing_corpus/`, `DOC-001`–`DOC-026`. | Cited intelligence briefs separating Observed Facts, Evidence, Inference, Assumptions, Unknowns. | **Autonomous:** Retrieve, cite, detect conflicts, abstain on `INSUFFICIENT_EVIDENCE`.<br>**Never:** Invent ungrounded metrics (`DEFECT-SEMANTIC-001`). | **Market:** `VERIFIED NON-PRODUCTION` *(policy/strategy docs)*<br>**Customer / Competitor:** `PROPOSED` *(Corpus GAP — no docs in manifest; dashboard values `SIMULATED`)* |
| **4** | **Brand & Positioning** | Monitor brand health, messaging consistency, and legal/compliance sensitivity across planned communications. | Brand guidelines, compliance policies (`DOC-MKT-004`, `DOC-024/025`), brand health metrics. | Brand Health Index, positioning brief, compliance flags. | **Autonomous:** Audit messaging against policy, flag conflicts.<br>**Approval (`BRAND_LEGAL_GATE`):** Brand changes, public comms, compliance-sensitive content. | `VERIFIED NON-PRODUCTION` *(Policy conflict checks for influencer rules)* / `SIMULATED` *(Brand Health Index)* |
| **5** | **Product Marketing & GTM Launch** | Plan product launch readiness, messaging, enablement, and GTM rollouts. | Product launch milestones, GTM playbooks, market intelligence. | Launch readiness checklist, GTM plan, enablement status. | **Autonomous:** Draft GTM plans, track readiness.<br>**Approval (`EXECUTION_GATE` / `BRAND_LEGAL_GATE`):** External launch comms & campaign activation. | `PROPOSED` *(UI module slot in `navigation.js`; no dedicated backend workflow yet)* |
| **6** | **Growth & Demand Pipeline** | Track leads, MQLs, qualified pipeline, CAC, and conversion funnel health; propose demand-gen optimizations. | Funnel metrics (leads, MQLs, SQLs), CAC/ROI benchmarks (`DOC-MKT-003`). | Pipeline funnel view, CAC trend, optimization recommendations. | **Autonomous:** Analyze funnel, forecast pipeline, draft experiments.<br>**Approval (`BUDGET_GATE` / `EXECUTION_GATE`):** Reallocating spend or launching paid experiments. | `SIMULATED` *(Top-level pipeline/CAC cards in `cmo_store.py`)* / `VERIFIED NON-PRODUCTION` *(Benchmark retrieval)* |
| **7** | **Customer Lifecycle & CX** | Monitor acquisition, onboarding, engagement, retention, NPS, and upsell/expansion programs. | NPS scores, retention cohorts, lifecycle campaign metrics. | Lifecycle stage health, NPS trend, retention playbooks. | **Autonomous:** Monitor cohorts, draft retention campaigns.<br>**Approval (`EXECUTION_GATE`):** Outbound customer lifecycle triggers. | `SIMULATED` *(NPS score `56` in `cmo_store.py`)* / `PROPOSED` *(Full lifecycle workflow)* |
| **8** | **Campaign Portfolio & Calendar** | Manage active campaign mix (Demand Gen, Brand, Product/GTM, Partner, Retention), evaluate new campaign proposals against policy caps. | Campaign proposals, `DOC-MKT-002` budget caps, `DOC-MKT-001` objectives. | Portfolio mix chart, proposal evaluation trace, 7-state approval lifecycle. | **Autonomous:** Evaluate proposals, flag cap variances, halt at `AWAITING_APPROVAL`.<br>**Approval (`EXECUTION_GATE` / `BUDGET_GATE`):** Any campaign approval or launch. | `VERIFIED NON-PRODUCTION` *(`/api/v1/proposals/evaluate`, `/approve`, `/reject`)* / `SIMULATED` *(Portfolio chart)* |
| **9** | **Budget, Forecast & ROI (ARTHA-Aligned)** | Track total budget, committed capital, actual spend, remaining headroom, and forecast ROI; enforce read-only ARTHA alignment. | `DOC-MKT-002` budget policies, ARTHA read-only economics (`cmo.artha_economics.v2`). | Budget burn summary, monthly forecast vs. target, ROI multiple. | **Autonomous:** Forecast, calculate variance, flag cap breaches.<br>**Approval (`BUDGET_GATE`):** Budget allocation/reallocation, large spend.<br>**Never:** Write to ARTHA ledger. | `SIMULATED` *(Budget summary in `cmo_store.py`)* / `PROPOSED` *(ARTHA live read-only contract)* |
| **10** | **Marketing Team & Agency Operations** | Track internal team capacity, agency bandwidth, active project load, and vendor contract readiness. | Team headcount, agency count, active project count, vendor onboarding status. | Capacity utilization gauge, agency allocation summary, vendor gate queue. | **Autonomous:** Monitor bandwidth, flag overload.<br>**Approval (`VENDOR_CONTRACT_GATE`):** Agency onboarding, retainers, commercial commitments. | `SIMULATED` *(Capacity `82%` in `cmo_store.py`)* / `PROPOSED` *(Vendor gate workflow)* |
| **11** | **Content & Creative Studio** | Coordinate AI-assisted content creation with brand guardrails, provenance tracking, and approval asset library. | Brand/compliance policies, campaign briefs, creative assets. | Drafted copy/assets, guardrail check status, approval queue items. | **Autonomous:** Draft content, run guardrail checks.<br>**Approval (`BRAND_LEGAL_GATE` / `EXECUTION_GATE`):** External publishing. | `PROPOSED` *(UI module slot in `navigation.js`; no content generation pipeline wired to Workflow Executor)* |
| **12** | **Analytics, Performance & Board Reports** | Compile campaign performance, A/B test insights, causal caveats (`null` for missing metrics), and executive board reports. | `cmo.campaign_outcome.v2`, evaluation traces, `freshness.py` checks. | Executive reports, experiment learnings, reforecast inputs. | **Autonomous:** Aggregate metrics, enforce `null` on missing data, disclaim non-causality.<br>**Never:** Fabricate missing outcomes. | `PROPOSED` *(Contract `cmo.campaign_outcome.v2` defined; live reporting pipeline pending)* |
| **13** | **Governance, Risks & Compliance (5-Gate)** | Operate the 5-Gate human authority model, risk watchlist, audit trail (`trace_id`), and user control drawer (Pause/Mute/Inspect/Revoke). | `decision_queue.json`, `record_store.py`, `governance.py`, `TANTRA/VAJRA` identity. | 5-Gate Decision Queue, Risk Watchlist, Audit Log, User Controls. | **Autonomous:** Log decisions, enforce hard stops, reject invalid/duplicate reviewers.<br>**Never:** Self-approve or bypass GC SHAKTI. | `VERIFIED NON-PRODUCTION` *(Proposal gate + `decision_queue.json` persistence in `governance.py`)* |

---

## 3. Intelligence Domain Mapping (Alignment to Task B — Rupam)

All 10 intelligence domains audited by **Rupam Patne** map directly into the 13 CMO domains above (the remaining 3 PO domains — **Domain 1 Command Center**, **Domain 10 Team & Agency Ops**, and **Domain 13 Governance/5-Gate** — are operational/UX/governance layers rather than separate intelligence domains):
1. **Market** → Domain 3 (Market Intelligence) — `VERIFIED NON-PRODUCTION`
2. **Customer** → Domains 3 & 7 (Customer Intelligence & Lifecycle) — `GAP` / `SIMULATED`
3. **Competitor** → Domain 3 (Market Intelligence) — `GAP` / `SIMULATED`
4. **Brand** → Domain 4 (Brand & Positioning) — `PARTIAL` (`DOC-MKT-004` only; Brand Health `SIMULATED`)
5. **Product** → Domain 5 (Product Marketing & GTM Launch) — `GAP`
6. **GTM** → Domain 5 (Product Marketing & GTM Launch) — `GAP`
7. **Growth / Demand** → Domain 6 (Growth & Demand Pipeline) — `VERIFIED NON-PRODUCTION` (policies) / `SIMULATED` (KPIs)
8. **Channel** → Domain 8 (Campaign Portfolio & Calendar) — `VERIFIED NON-PRODUCTION`
9. **Reputation** → Domains 4 & 13 (Brand & Risks/Compliance) — `GAP`
10. **Opportunity / Threat Sensing** → Domains 1 & 13 (Command Center & Risk Watchlist) — `GAP` / `SIMULATED`
