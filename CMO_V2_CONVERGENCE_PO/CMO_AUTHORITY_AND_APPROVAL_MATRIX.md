# CMO Authority & Approval Matrix (`CMO_AUTHORITY_AND_APPROVAL_MATRIX.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-05` |
| **Version** | `2.0.0` |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Task Reference** | CMO Agent V2 \| Three-Owner Convergence Task — Task A (Deliverable 5) |
| **Governance Authority** | GC SHAKTI (Legitimacy & Policy), TMS (Strategy), TANTRA/VAJRA (Identity & Permissions) |

---

## 1. Three-Tier Authority Model

| Tier | Authority Level | Definition | Examples |
|---|---|---|---|
| **Tier 1** | **Autonomous (Monitor / Analyse / Prepare / Coordinate)** | CMO may execute read-only retrieval, analysis, forecasting, drafting, conflict detection, and internal coordination without prior approval. Zero external side effects. | Retrieve from MASTERDB/corpus, compute KPIs/forecasts, detect `$15k` LinkedIn cap variance, draft campaign proposals, flag `INSUFFICIENT_EVIDENCE`, rank recommendations. |
| **Tier 2** | **Human / GC SHAKTI Approval Required (5 Gates)** | CMO prepares the evidence-backed recommendation and **must halt** at `AWAITING_APPROVAL` / `PENDING` until an authenticated human reviewer signs off via the designated Gate. | Strategy shifts (`STRATEGY_GATE`), budget reallocations (`BUDGET_GATE`), brand/legal comms (`BRAND_LEGAL_GATE`), agency contracts (`VENDOR_CONTRACT_GATE`), campaign launch (`EXECUTION_GATE`). |
| **Tier 3** | **Never Autonomous (Hard Constitutional Prohibition)** | Actions the AI CMO may **never** perform autonomously under any condition. | Direct ad publishing/spend, ARTHA financial writes, MDU unregistered schema creation, TANTRA/VAJRA permission changes, GC SHAKTI bypass, self-approving proposals, fabricating missing metrics. |

---

## 2. The 5 Human Authority Gates

| Gate ID | Scope & Trigger | Required Approver(s) | Server-Side Enforcement | Current Status |
|---|---|---|---|---|
| **`STRATEGY_GATE`** | Annual/quarterly strategy changes, OKR shifts, major direction changes. | Founder / CXO + TMS Alignment | Halts in `decision_queue.json`; requires named reviewer + notes. | `VERIFIED NON-PRODUCTION` *(Queue)* / `PROPOSED` *(TMS)* |
| **`BUDGET_GATE`** | Budget allocation, channel cap exceptions (e.g., `>$15k` LinkedIn), reallocations, large spend. | CMO Lead / Finance (ARTHA-aligned) | `DecisionWorkflow` flags `DOC-MKT-002` variance; halts at `AWAITING_APPROVAL`. | `VERIFIED NON-PRODUCTION` |
| **`BRAND_LEGAL_GATE`** | Brand positioning changes, public communications, compliance/influencer-restricted content (`DOC-024/025`). | Brand / Legal Reviewer | Conflict detection halts on `CONFLICT_DETECTED`; requires explicit sign-off. | `VERIFIED NON-PRODUCTION` |
| **`VENDOR_CONTRACT_GATE`** | Agency onboarding, retainers, vendor commercial commitments. | Procurement / CMO Lead + Finance | Queued in 5-Gate Decision Queue; zero external PO generation. | `PROPOSED` |
| **`EXECUTION_GATE`** | Any real-world campaign execution (ad activation, external publishing, spend). | Authorized Human + **Workflow Executor** | **Hard-stopped:** Workflow Executor seam is `BLOCKED` in Phase 1; zero outbound calls. | `BLOCKED` *(Intentional Gate)* |

---

## 3. Ecosystem Authority Boundaries

| System | CMO Access | Hard Prohibition |
|---|---|---|
| **TMS** | Read direction; propose strategy updates | Cannot override company strategy |
| **GC SHAKTI** | Submit for governance approval | Cannot bypass policy or legitimacy checks |
| **MDU** | Consume registered schemas | Cannot mint unregistered schemas |
| **MASTERDB** | Read/write via approved Path B adapter | Cannot create parallel RAG/vector stores |
| **TANTRA / VAJRA** | Verify caller JWT/identity | Cannot alter permissions or bypass auth |
| **ARTHA** | Read-only (`GET`) economics | Cannot write or mutate financial ledgers |
| **Workflow Executor** | Hand off `APPROVED` payload (future) | Cannot execute real-world actions directly |
| **Bucket / InsightFlow** | Emit `trace_id` & audit logs | Cannot suppress or alter audit trails |
