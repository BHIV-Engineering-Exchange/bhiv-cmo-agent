# CMO V2 — Five Business Journey Specs & Product Owner Acceptance Matrix

- **Owner:** Pratik Bhuwad (Product Owner)
- **Scope Reference:** *CMO V2 Full-Spectrum Completion & Ecosystem Integration* (Sections 3, 6, 10)
- **Independent Verifier:** Samsoorya (Independent QA)

---

## 1. Five End-to-End Business Journey Specs

| Journey | Required Flow | Required Pass Evidence | Current State & Day 2 Action Needed |
|---|---|---|---|
| **A — Growth strategy** | Signals → diagnosis → objectives → strategy → budget scenario → approval → measurement → reforecast | Source-linked plan, assumptions/unknowns, saved state, decision record | Currently partial (`VERIFIED NON-PRODUCTION` query + `SIMULATED` strategy). Need saved strategy/reforecast state + decision record. |
| **B — Product GTM** | Product → customer/competitor research → positioning → GTM → calendar → content → approval → report | Traceable launch plan, owners, milestones, and approval | Currently `BLOCKED` (**0 GTM docs** in corpus). Need GTM corpus/retrieval + end-to-end flow from positioning through content & approval. |
| **C — Campaign operations** | Brief → budget proposal → fact check → human approval → Workflow Executor → outcomes → ROI | No side effects before approval; idempotency and execution proof | Proposal hard-stop works (`VERIFIED NON-PRODUCTION`); need staging write (`TC-APP-03`), `Workflow Executor` proof, and outcomes/ROI step. |
| **D — Brand / customer** | Signals → diagnosis → risk → response recommendation → approval → outcome | Grounded insight, uncertainty, and outcome trace | Currently `BLOCKED` (**0 Brand/Customer docs** in corpus). Need brand/CX corpus + risk-to-response approval flow. |
| **E — Executive management** | Portfolio → team/agency → budget → risks → board report → decisions | Current source-backed report and decision tracking | Currently `SIMULATED`. Need source-backed (or `UNKNOWN`-labelled) board report + **Niyantran Kendra** decision tracking. |

---

## 2. Product Owner Acceptance Criteria Matrix (For Day 3 Sign-Off)

Every gate below must be **independently verified by Samsoorya** before Product Owner functional acceptance is signed:

| Gate / Criterion | What Product Owner Verifies | Pass Rule (Non-Negotiable) |
|---|---|---|
| **1. P0 Security & Auth** | Exposed non-expiring dev token is disabled/revoked; `TANTRA` auth + server-side role checks enforced. | Unauthenticated/forged calls return `401/403`; `/api/v1/auth/session` issues no dev token. |
| **2. 100% Abstention** | Unsupported/insufficient-evidence test set run independently by Samsoorya. | **100%** abstention (`INSUFFICIENT_EVIDENCE`, `confidence: null`, no hallucinated metrics). |
| **3. Live Retrieval & Provenance** | `MASTERDB` live retrieval with citations (`doc_id`, `chunk_id`, `char_offset`, freshness, trace ID). | Retrieval failure abstains/fails safely; **never** silently uses stale local fallback on a claimed live path. |
| **4. Data Honesty** | All 16 modules separate facts, evidence, inferences, assumptions, unknowns, confidence, and freshness. | Live KPIs have source owner + timestamp + lineage; fixtures say `SIMULATED`; missing data says `UNKNOWN` (not `0`). |
| **5. Authority & Approval Hard-Stop** | 7 approval states (`DRAFT`, `IN_REVIEW`, `AWAITING_APPROVAL`, `APPROVED`, `REJECTED`, `EXPIRED`, `CANCELLED`), named human reviewer required, replay blocked (`409`). | Zero external publish/spend/ledger writes before approval; only `Workflow Executor` executes with idempotency. |
| **6. Ecosystem & BIQOS Shell** | CMO discoverable inside **BIQOS / CXO Suite**; linked to **Niyantran Kendra** (Raj) & **Pravah** (Rayyan/Alay); `Bucket` + `VAJRA` SHA-256 verified. | Real authenticated request/response traces with contract version, timestamp, environment, and owner sign-off (or explicitly `BLOCKED`). |
| **7. 16 Areas & 5 Journeys** | Working UI, backend behavior, error/empty states, role checks, and acceptance tests across all 16 areas & Journeys A–E. | Zero static menu entries; mobile/accessibility checks (`TC-UX-01`) and staging write (`TC-APP-03`) closed. |
