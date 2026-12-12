# CMO Screen & User Journey Specification (`CMO_SCREEN_AND_USER_JOURNEY_SPEC.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-03` |
| **Version** | `2.0.0` |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Task Reference** | CMO Agent V2 \| Three-Owner Convergence Task — Task A (Deliverable 3) |
| **Supersedes / Extends** | `CMO_V2_EOD_CONVERGENCE/05_UX/UX_FLOWS_AND_WALKTHROUGH.md` (5-screen FTU prototype) |

---

## 1. UX Design Principles & Non-Negotiables

1. **Progressive Disclosure:** Surface executive summaries first; reveal supporting evidence, chunk citations, raw JSON/trace IDs, and policy details on demand.
2. **Plain Language:** Every recommendation, risk, and gate prompt must explain *why* in clear business language—never raw model jargon or opaque codes alone.
3. **Accessibility (WCAG 2.1 AA):** Full keyboard navigation (`Tab`, `Enter`, `Escape` on modals), focus restoration on modal close, semantic headings, and `escapeHtml()` XSS protection on all user-supplied fields (`QA-005`).
4. **User Control & Anti-Manipulation:** Zero addictive loops, streaks, fake urgency, or covert tracking. Persistent **User Control Drawer** (*Pause AI*, *Mute Notifications*, *Inspect Provenance*, *Revoke Session*).
5. **Truthful Simulation Labeling:** Any screen or card backed by `cmo_store.py` fixtures or offline fallbacks **must** render an explicit `SIMULATED` badge.

---

## 2. The 16-Screen Blueprint (Mapped to 5 Consolidated BIQOS Workspaces)

In [navigation.js](file:///c:/Pratik_Bhuwad/CMO_Agent/evidence-grounded-rag-main/src/evidence_rag/api/static/js/navigation.js), the UI consolidates modules into **5 Power Workspaces** inside the shared BIQOS / CXO Suite shell. Below is the complete **16-Screen Blueprint** reconciling the 12 domain modules with the 4 governance/evidence/control screens:

| Screen # | Screen Name | Consolidated Workspace Hub | Primary Purpose | Phase 1 Scope |
|---|---|---|---|---|
| **S-01** | **Executive Command Center (Home)** | `Home` | 6-question daily briefing: KPIs, Strategy, Portfolio, Budget, Forecast/Risks, AI Recommendations, Decision Queue. | **Phase 1 (Core)** |
| **S-02** | **Strategy & Objectives (OKRs)** | `Strategy & Intelligence` | Quarterly/annual OKR progress, initiative health, TMS alignment, strategy change proposals. | Phase 2 |
| **S-03** | **Market Intelligence & Voice** | `Strategy & Intelligence` | Grounded Q&A / intelligence search (`/api/v1/query`), competitor/market briefs, freshness & citation viewer. | **Phase 1 (Core)** |
| **S-04** | **Brand & Positioning** | `Strategy & Intelligence` | Brand Health Index, messaging guardrails, policy conflict alerts (`DOC-024/025`). | Phase 2 |
| **S-05** | **GTM & Product Launch** | `Growth, GTM & Campaigns` | Launch readiness checklist, GTM milestones, enablement tracking. | Phase 2 |
| **S-06** | **Growth & Demand Pipeline** | `Growth, GTM & Campaigns` | Funnel conversion (Leads → MQL → SQL → Pipeline), CAC trends, demand-gen experiments. | Phase 2 |
| **S-07** | **Campaign Portfolio & Calendar** | `Growth, GTM & Campaigns` | Active campaign mix, timeline, and new campaign proposal intake. | **Phase 1 (Core)** |
| **S-08** | **Budget, Forecast & ROI** | `Budget & Operations` | Total/committed/spent/remaining budget, monthly pipeline forecast, ARTHA read-only alignment. | Phase 2 |
| **S-09** | **Marketing Team & Agency Ops** | `Budget & Operations` | Team headcount, agency capacity utilization, active project load, vendor gate items. | Phase 2 |
| **S-10** | **Customer Lifecycle & CX** | `Content & Governance` | Acquisition, onboarding, retention cohorts, NPS (`56`), expansion playbooks. | Phase 2 |
| **S-11** | **Content & Creative Studio** | `Content & Governance` | AI-assisted copy/creative drafts, brand guardrail checks, asset approval queue. | Phase 2 |
| **S-12** | **Performance & Board Reports** | `Content & Governance` | Campaign outcomes (`cmo.campaign_outcome.v2`), A/B learnings, causal caveats, board exports. | Phase 2 |
| **S-13** | **Guided Proposal Intake (FTU Flow)** | `Growth, GTM & Campaigns` | Plain-language goal selection & campaign proposal submission (`POST /api/v1/proposals/evaluate`) with Back/Cancel. | **Phase 1 (Core)** |
| **S-14** | **Evidence, Unknowns & Citation Drawer** | Global Modal / Drawer | Inspect `observed_facts`, `retrieved_evidence` (`doc_id`, `chunk_id`, `char_offset`), `unknowns`, `INSUFFICIENT_EVIDENCE`, and `trace_id`. | **Phase 1 (Core)** |
| **S-15** | **5-Gate Human Approval & Audit Queue** | `Content & Governance` / Modal | Review pending decisions across all 5 gates; enforce named reviewer + notes (`POST /api/v1/proposals/{id}/approve` or `/api/v1/governance/decisions/{decision_id}/sign-off`); reject `409` replays. | **Phase 1 (Core)** |
| **S-16** | **User Control & AI Pause Drawer** | Global Drawer / Topbar | Pause AI recommendations (showing raw policy facts only), mute alerts, inspect active permissions, revoke session. | **Phase 1 (Core)** |

---

## 3. Core Phase 1 User Journeys

### Journey 1: Executive Daily Briefing & Omni-Search (`S-01` → `S-14`)
1. User opens **Executive Command Center (`S-01`)** inside BIQOS/CXO Suite.
2. System fetches `/api/v1/dashboard/*` and `/api/v1/governance/decision-queue` (displaying `SIMULATED` badge on fixture-backed KPIs; never silent fallback).
3. User asks a question in **Omni-Search (`/api/v1/cmo/chat`)** or **Market Intelligence (`S-03`, `/api/v1/query`)**.
4. System returns answer with cited `doc_id`/`chunk_id` or `INSUFFICIENT_EVIDENCE` if unsupported (e.g., Linear TV).
5. User clicks any citation to open **Evidence Drawer (`S-14`)** showing source provenance, freshness, and `trace_id`.

### Journey 2: Guided Campaign Proposal Evaluation & Hard Stop (`S-13` → `S-14` → `S-15`)
1. User opens **Guided Proposal Intake (`S-13`)**, enters campaign title, channel (e.g., LinkedIn), budget (e.g., `$30,000`), and rationale (`budget > 0` validated client & server-side).
2. System calls `POST /api/v1/proposals/evaluate`.
3. Backend retrieves `DOC-MKT-001`, `DOC-MKT-002`, `DOC-MKT-003`, flags the `$15,000` LinkedIn cap variance, emits `APPROVE_WITH_CONDITIONS`, and **halts strictly at `AWAITING_APPROVAL` (`approval: null`)** with zero external side effects.
4. User inspects facts, policy warnings, and unknowns in **Evidence Drawer (`S-14`)**.

### Journey 3: Governed Human Approval & Replay Protection (`S-15`)
1. Authorized reviewer opens **5-Gate Approval Queue (`S-15`)**.
2. Reviewer enters explicit full name (blank or `Prof_Evaluator` rejected with `400/ValueError`) and decision notes (min 5 chars) via `POST /api/v1/proposals/{id}/approve` or `POST /api/v1/governance/decisions/{decision_id}/sign-off`.
3. System records decision (`APPROVED` or `REJECTED`) with `trace_id`; Workflow Executor remains `BLOCKED` (zero live ad spend).
4. Re-submitting a decision on a finalized record returns `409 Conflict` (`Request already finalized`).

### Journey 4: AI Pause & User Control (`S-16`)
1. User opens **User Control Drawer (`S-16`)** and toggles **Pause AI**.
2. System suppresses automated recommendations across `S-01` and `S-13`, displaying raw retrieved policy facts and unknowns only until resumed.
