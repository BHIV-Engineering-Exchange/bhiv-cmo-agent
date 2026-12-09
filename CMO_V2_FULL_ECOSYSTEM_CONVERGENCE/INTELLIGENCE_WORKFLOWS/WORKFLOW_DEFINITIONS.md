Produced: 2026-12-09. Status: PROPOSED draft. Not run. Not deployed. Baseline: 93b01c1.

# CMO Intelligence Workflow Definitions

All workflows map their outputs to `cmo.intelligence_output.v1.1.1` (`CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`):
- **Observed facts** -> `observed_facts`
- **Retrieved evidence (with evidence IDs)** -> `retrieved_evidence` + `evidence_ids`
- **Inferences (labelled)** -> `inference`
- **Assumptions (labelled)** -> `assumptions`
- **Unknowns** -> `unknowns`
- **Risks** -> `risks`
- **Recommendation** -> `recommendation`

---

## 1. Strategy and Objectives
- **Trigger:** Executive / CEO quarterly growth strategy request (Journey A) or strategy review.
- **Inputs:** `[to be filled from evidence: approved company/product context, budget constraints, and strategic horizon]`
- **Steps:**
  1. Retrieve approved marketing strategy, budget, and historical ROI benchmarks (`POST /api/v1/query` — `VERIFIED NON-PRODUCTION`).
  2. Check financial context via `ArthaClient` (`SIMULATED` in tests) and canonical records via `MasterDBPersistenceAdapter` (`SIMULATED` in tests).
  3. Separate observed facts from inferences, assumptions, unknowns, and risks; abstain (`INSUFFICIENT_EVIDENCE`, `confidence: null`) if evidence is missing.
  4. Route any material strategic/budget commitment to human approval (`POST /api/v1/proposals/{id}/approve` — `VERIFIED NON-PRODUCTION`).
- **Evidence Required:** `DOC-MKT-001`, `DOC-MKT-002`, `DOC-MKT-003`, `DOC-021`, `DOC-022` (plus `[to be filled from evidence: live market & financial context]`).
- **Outputs:** `Observed facts | Retrieved evidence | Inferences (labelled) | Assumptions (labelled) | Unknowns | Risks | Recommendation`.
- **Human Approval Points:** Any budget allocation, spend commitment, or policy change requires human approval; execution only via `Workflow Executor` (`UNKNOWN`).

---

## 2. Positioning
- **Trigger:** Product / brand positioning request (Journey B).
- **Inputs:** `[to be filled from evidence: target product capabilities, brand guidelines, and competitor landscape]`
- **Steps:**
  1. Query local corpus for brand safety/compliance (`POST /api/v1/query` — `VERIFIED NON-PRODUCTION`).
  2. Check for Customer, Competitor, and Product/GTM evidence (currently 0 corpus docs; live search `BLOCKED`).
  3. Because required positioning evidence is missing, return `INSUFFICIENT_EVIDENCE` with `confidence: null` and list all missing domains in `unknowns`.
- **Evidence Required:** `DOC-MKT-004` (brand safety/compliance only) + `[to be filled from evidence: Customer, Competitor, and Product/GTM corpus or live search]`.
- **Outputs:** `Observed facts | Retrieved evidence | Inferences (labelled) | Assumptions (labelled) | Unknowns | Risks | Recommendation`.
- **Human Approval Points:** Brand/legal-sensitive claims and external positioning statements require human approval (`BRAND_LEGAL_GATE`).

---

## 3. Ideal Customer Profile (ICP)
- **Trigger:** Audience / segmentation / ICP definition request (Journey B).
- **Inputs:** `[to be filled from evidence: customer segment data, win/loss notes, and CRM/NPS records]`
- **Steps:**
  1. Query local corpus (`POST /api/v1/query` — `VERIFIED NON-PRODUCTION`).
  2. Verify Customer domain coverage (0 corpus docs; dashboard `customer_nps` in `cmo_store.py` is `SIMULATED` and must not be used as real evidence).
  3. Return `INSUFFICIENT_EVIDENCE` with `confidence: null` until verified customer evidence is provided.
- **Evidence Required:** `[to be filled from evidence: verified Customer domain documents or live CRM/research feed]`.
- **Outputs:** `Observed facts | Retrieved evidence | Inferences (labelled) | Assumptions (labelled) | Unknowns | Risks | Recommendation`.
- **Human Approval Points:** None for read-only analysis; any downstream targeting/campaign launch requires human approval.

---

## 4. GTM Plan
- **Trigger:** Product GTM programme request (Journey B).
- **Inputs:** `[to be filled from evidence: verified product readiness, ICP, positioning, channel rules, and budget]`
- **Steps:**
  1. Retrieve channel rules and campaign proposal baselines (`POST /api/v1/query` — `VERIFIED NON-PRODUCTION`).
  2. Check Product/GTM and Competitor evidence (0 corpus docs; live search `BLOCKED`).
  3. Return `INSUFFICIENT_EVIDENCE` (`confidence: null`) for missing Product/GTM/Competitor inputs, or evaluate a specific channel proposal via `POST /api/v1/proposals/evaluate` (`VERIFIED NON-PRODUCTION`).
- **Evidence Required:** `DOC-021`, `DOC-MKT-004` + `[to be filled from evidence: Product readiness, ICP, Competitor, and CXO inputs]`.
- **Outputs:** `Observed facts | Retrieved evidence | Inferences (labelled) | Assumptions (labelled) | Unknowns | Risks | Recommendation`.
- **Human Approval Points:** Publishing, paid advertising, spend, and vendor commitments require human approval; real-world execution only via `Workflow Executor` (`UNKNOWN`).

---

## 5. Growth Plan
- **Trigger:** Funnel / demand-generation / growth-plan request (Journey A / C).
- **Inputs:** `[to be filled from evidence: historical funnel metrics, acquisition benchmarks, and approved budget]`
- **Steps:**
  1. Retrieve growth objectives, campaign proposals, and performance benchmarks (`POST /api/v1/query` — `VERIFIED NON-PRODUCTION`).
  2. Validate against `cmo.intelligence_output.v1.1.1` (`/contracts/intelligence-output/validate` — `VERIFIED NON-PRODUCTION`).
  3. Separate observed benchmark numbers from labelled inferences/assumptions; escalate spend/channel proposals to `POST /api/v1/proposals/evaluate` (`VERIFIED NON-PRODUCTION`).
- **Evidence Required:** `DOC-MKT-001`, `DOC-MKT-003`, `DOC-021`, `DOC-023` + `[to be filled from evidence: live funnel/ARTHA financial context]`.
- **Outputs:** `Observed facts | Retrieved evidence | Inferences (labelled) | Assumptions (labelled) | Unknowns | Risks | Recommendation`.
- **Human Approval Points:** Paid spend, channel expansion, and external campaign execution require human approval; execution only via `Workflow Executor` (`UNKNOWN`).
