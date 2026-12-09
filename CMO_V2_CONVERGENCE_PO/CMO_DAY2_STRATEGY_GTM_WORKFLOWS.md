# CMO Agent V2 — Strategy, Positioning, ICP, Objectives, GTM & Growth-Plan Workflow Specification

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-10` |
| **Version** | `1.0.0` |
| **Owner** | Pratik Bhuwad (Product Owner) & Rupam Patne (Intelligence) |
| **Plan Reference** | Day 2 (`10:50–12:20`) — Strategy, Positioning, ICP, Objectives, GTM and Growth-Plan Workflows |
| **Contract Alignment** | `cmo.intelligence_output.v1.1.1`, `cmo.workflow_approval.v2`, `cmo.artha_economics.v2` (read-only) |
| **Related Docs** | `CMO_V2_CONVERGENCE_PO/CMO_CONVERGENCE_JOURNEYS_A_B_C.md`, `CMO_V2_CONVERGENCE_PO/CMO_WORKFLOW_AND_STATE_CONTRACTS.md` |

---

## 1. Common Rules Across All 6 Workflows

1. **Approved Context Only:** Every workflow must draw from approved BHIV context (`MASTERDB` via `cap-cmo-marketing-intelligence`, `TMS` strategic direction, `ARTHA` read-only financial context, or approved local corpus). Never invent parallel RAG/vector stores.
2. **Evidence vs. Assumptions Separation:** Every output must conform to `cmo.intelligence_output.v1.1.1` and explicitly separate:
   - `observed_facts` (grounded in retrieved chunks with `doc_id`, `chunk_id`, `char_offset`, `quote`, `freshness`)
   - `inference` (derived conclusions)
   - `assumptions` (explicitly labelled assumptions—never presented as facts)
   - `unknowns` (missing data / unverified external facts)
3. **Truthful Abstention:** If live web search or required corpus documents are unavailable (`BLOCKED` or zero local docs), the workflow **must** return `INSUFFICIENT_EVIDENCE` with `recommendation: null` and `confidence: null` rather than generating generic or ungrounded advice.
4. **Mandatory Approval Hard-Stops:** Any strategy change, external positioning/claim, budget commitment, or launch/publish action must halt at `AWAITING_APPROVAL` (`approval: null`) under its designated gate.

---

## 2. Workflow Specifications

### 2.1 Strategy Workflow (Quarterly / Annual Growth Strategy — Journey A)
- **Trigger:** CEO or CMO initiates quarterly growth strategy review (`S-01` / `S-03` / `/api/v1/query`).
- **Approved BHIV Inputs:**
  - `TMS` strategic direction & company priorities
  - `MASTERDB` (`cap-cmo-marketing-intelligence`) company/product context
  - Live market & competitor intelligence *(marked `BLOCKED` if live search path is unavailable)*
  - `ARTHA` read-only budget envelope (`cmo.artha_economics.v2`)
  - CTO / COO product readiness & operational dependencies
- **Operating Loop:** `SENSE` (context + market) → `DIAGNOSE` (opportunities, risks, readiness gaps) → `SET DIRECTION` (strategic priorities) → `GOVERN` (halt at `STRATEGY_GATE`).
- **Required Output:** Ranked strategic priorities, risks (`List[RiskItem]`), resource estimates, labelled assumptions, unknowns, and approval decision request.
- **Cross-CXO Exchanges:** CEO (sign-off), CFO/`ARTHA` (read-only financial envelope), CTO (product readiness), COO (delivery capacity).
- **Approval Gate:** `STRATEGY_GATE` (`TMS` / `GC SHAKTI` / named executive reviewer).

### 2.2 Positioning & Messaging Workflow
- **Trigger:** New product/GTM cycle, brand policy conflict (`DOC-024/025`), or positioning refresh request.
- **Approved BHIV Inputs:**
  - Approved brand guidelines & policy docs (`MASTERDB` / local marketing corpus)
  - Verified product capabilities (CTO / product docs)
  - Competitor positioning intelligence *(live or approved corpus)*
- **Operating Loop:** `SENSE` (current messaging + competitor claims) → `DIAGNOSE` (differentiation & policy conflicts) → `PLAN` (positioning statement, value proposition, messaging pillars, brand guardrails) → `GOVERN`.
- **Required Output:** Positioning statement, core value propositions, prohibited/legal-sensitive claims list, and conflict flags (`CONFLICT_DETECTED` if policy contradiction exists).
- **Cross-CXO Exchanges:** CTO (capability accuracy), CLO (legal-sensitive claims check), CEO (brand direction).
- **Approval Gate:** `BRAND_LEGAL_GATE` (required before any external use).

### 2.3 ICP & Audience Segmentation Workflow
- **Trigger:** Journey B GTM preparation or quarterly demand targeting review.
- **Approved BHIV Inputs:**
  - Approved customer/market docs (`MASTERDB` / corpus)
  - Historical campaign/funnel performance (`cmo.campaign_outcome.v2` where available)
  - Live audience/segment research *(marked `INSUFFICIENT_EVIDENCE` / `BLOCKED` if unavailable)*
- **Operating Loop:** `SENSE` (customer & funnel signals) → `DIAGNOSE` (segment fit, pain points, buying triggers) → `PLAN` (tiered ICP definitions & buyer personas) → `LEARN`.
- **Required Output:** Primary/secondary ICP criteria, buyer personas, pain points, exclusion criteria, and explicit `unknowns` for unvalidated segments.
- **Cross-CXO Exchanges:** CEO (target market alignment), COO (service/delivery fit for target segment).
- **Approval Gate:** `STRATEGY_GATE` (for ICP shifts); read-only advisory otherwise.

### 2.4 Objectives & KPIs Workflow
- **Trigger:** Quarterly OKR planning or strategy approval (`2.1`).
- **Approved BHIV Inputs:**
  - Approved `TMS` / CEO quarterly targets
  - `ARTHA` read-only financial targets (CAC/ROI guardrails)
  - Historical baseline metrics (explicitly badged `SIMULATED` if fixture-backed per `POD-03`)
- **Operating Loop:** `SET DIRECTION` (translate strategy into measurable marketing OKRs) → `PLAN` (leading/lagging KPIs, baseline vs. target) → `GOVERN` → `MEASURE`.
- **Required Output:** Measurable OKRs, KPI definitions, baseline source (`VERIFIED` vs. `SIMULATED`), target thresholds, and dependency owners.
- **Cross-CXO Exchanges:** CEO (OKR alignment), CFO/`ARTHA` (read-only target validation), PMO/`SETU` (milestone tracking).
- **Approval Gate:** `STRATEGY_GATE`.

### 2.5 Product GTM Workflow (Journey B)
- **Trigger:** Product launch or major feature release milestone (`S-05` / `S-07`).
- **Approved BHIV Inputs:**
  - Outputs from `2.2` (Positioning) and `2.3` (ICP)
  - Verified product readiness & release dates (CTO / COO)
  - Team/agency capacity (CHRO/`SAMPADA`)
  - Approved budget envelope (`ARTHA` read-only)
- **Operating Loop:** `PLAN` (launch readiness checklist, GTM/channel/campaign calendar, content briefs & drafts) → `COORDINATE` (cross-CXO requests & internal tasks with owners/dependencies) → `GOVERN` (halt before publish/spend).
- **Required Output:** GTM readiness checklist, channel/campaign calendar, content briefs/drafts (marked `DRAFT`), and internal task list (`PMO`/`SETU` with owner + dependency).
- **Cross-CXO Exchanges:** CTO (technical readiness), COO (ops readiness), CHRO/`SAMPADA` (team capacity), CFO/`ARTHA` (read-only budget), PMO/`SETU` (task tracking).
- **Approval Gate:** `BRAND_LEGAL_GATE` (content/claims) + `BUDGET_GATE` (spend) + `EXECUTION_GATE` (launch via Workflow Executor).

### 2.6 Growth-Plan & Demand Workflow
- **Trigger:** Weekly/monthly funnel review, CAC/conversion anomaly, or campaign outcome analysis (`2.5` / Journey C).
- **Approved BHIV Inputs:**
  - Funnel & campaign performance data (`cmo.campaign_outcome.v2`)
  - Channel policy caps (e.g., `DOC-MKT-001..003`, `$15,000` LinkedIn cap)
  - `ARTHA` read-only spend/ROI context
- **Operating Loop:** `SENSE` (funnel conversion & CAC) → `DIAGNOSE` (bottlenecks, attribution caveats) → `PLAN` (acquisition/experiment proposals) → `REFORECAST` (plan vs. actual adjustments) → `GOVERN`.
- **Required Output:** Funnel diagnosis, causal/attribution caveats, prioritised growth experiments, reforecast scenarios (with labelled assumptions), and budget proposals halted at `AWAITING_APPROVAL`.
- **Cross-CXO Exchanges:** CFO/`ARTHA` (read-only ROI/budget), COO (fulfillment impact), PMO/`SETU` (experiment tasks).
- **Approval Gate:** `BUDGET_GATE` (for paid experiments) / `EXECUTION_GATE` (for external activation).

---

## 3. Product Owner Rejection Criteria (Used in Day 2 `16:05–17:20` Testing)

During Day 2 journey verification, Pratik will **reject** any workflow output and log a severity-rated defect if it exhibits any of the following:
1. **Generic / Boilerplate Advice:** Output lacks company/product-specific grounding or ignores retrieved policy caps.
2. **Ungrounded Claims:** Factual claims without valid `doc_id`, `chunk_id`, `char_offset`, `freshness`, and non-null `quote`.
3. **Unlabelled Assumptions:** Estimates, forecasts, or external market claims presented as verified facts instead of `assumptions` or `unknowns`.
4. **Silent Fallback / Unlabelled Simulation:** Fixture-backed KPIs or offline fallbacks rendered without an explicit `SIMULATED` badge.
5. **Missing Hard-Stop:** Any workflow that attempts to self-approve or trigger external execution/financial writes without `AWAITING_APPROVAL` → named human sign-off → `Workflow Executor`.
