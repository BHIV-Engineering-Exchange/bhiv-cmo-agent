# CMO V2 — Sarathi Caller & `policy_reference` Entitlement Table

| Field | Value |
|---|---|
| **Document Path** | `CMO_V2_INDEPENDENT_ACCEPTANCE/cmo_sarathi_entitlement_table.md` |
| **CMO Entitlements Owner** | **Pratik Bhuwad** — CMO Product Owner |
| **Contract Reference** | `SARATHI_TOKEN_CONSUMER_CONTRACT.md` (v1.5) |
| **Target Audience (`aud`)** | `cmo` only *(reject `masterdb` and all other audiences)* |
| **Accepted Issuer (`iss`)** | `https://sarathi.bhiv.internal/authority` *(reject `tantra-sarathi`)* |
| **Accepted Algorithm** | `EdDSA` (`Ed25519`) only, pinned `kid` & `x` |

---

## 1. Governance & Identity Separation Rules

1. **System-to-System vs. Human Reviewer Identity:** Sarathi capability tokens carry **no user roles or reviewer identity**. They authorize which registered caller (`sarathi:evaluator_id`) may invoke which policy (`sarathi:policy_reference`) with `sarathi:verdict == "ALLOW"`.
2. **Human Approval Gate Requirement:** Any human gate approval (`/approve`, `/reject`, `/sign-off`) **must** independently verify the named human reviewer's identity from their separate **BIQOS user login**—never from the Sarathi token.
3. **Caller-Selected Policy Guard:** `sarathi:policy_reference` is chosen by the caller and **never** grants access on its own. CMO enforces that both `sarathi:evaluator_id` is in CMO's allowlist and that the caller is entitled to the `policy_reference` required by the target route.

---

## 2. Required `policy_reference` Names by CMO Route Group

| `policy_reference` | CMO Routes Covered | Allowed Actions | Human Login Also Required? |
|---|---|---|---|
| `cmo.intelligence.read@v1` | `POST /api/v1/query`, `POST /api/v1/cmo/chat`, `GET /api/v1/dashboard/*`, `GET /api/v1/contracts/*`, `GET /api/v1/masterdb/*` | Read-only intelligence retrieval, briefings, KPIs, and provenance inspection. | No (read-only) |
| `cmo.artha.read@v1` | `GET /api/v1/artha/*`, `GET /api/v1/dashboard/budget-summary` | Read-only financial & budget context from ARTHA (zero writes). | No (read-only) |
| `cmo.ops.plan@v1` | `/api/v1/cmo-ops/*` | Create/update internal GTM plans, calendars, briefs, and internal tasks. | No (internal draft/plan) |
| `cmo.proposal.evaluate@v1` | `POST /api/v1/proposals/evaluate` | Evaluate campaign proposals against policy caps; **must halt at `AWAITING_APPROVAL`**. | No (halted at gate) |
| `cmo.gate.approve@v1` | `POST /api/v1/proposals/{id}/approve`, `POST /api/v1/proposals/{id}/reject`, `POST /api/v1/governance/decisions/{id}/sign-off` | Submit human gate decision (`STRATEGY`, `BUDGET`, `BRAND_LEGAL`, `VENDOR_CONTRACT`, `EXECUTION`). | **YES — Named BIQOS human reviewer required** |
| `cmo.execution.handoff@v1` | `POST /api/v1/integrations/execute` (Workflow Executor handoff) | Hand off **already-approved** payload to Workflow Executor (blocked unless `APPROVED` + `EXECUTION_GATE` signed). | **YES — Prior `APPROVED` human record required** |

---

## 3. Registered Caller (`sarathi:evaluator_id`) Entitlement Matrix

| `sarathi:evaluator_id` | Environment | Allowed `policy_reference` Values | Purpose / Notes |
|---|---|---|---|
| `bhiv.cmo.e2e_client.test.v1` | **Non-Prod / E2E Test Only** (7-day test window) | `cmo.intelligence.read@v1`, `cmo.artha.read@v1`, `cmo.ops.plan@v1`, `cmo.proposal.evaluate@v1`, `cmo.gate.approve@v1` *(with separate test BIQOS reviewer identity)* | Authorized for Samsoorya / Rhugved E2E verification. **Zero production authority.** `cmo.execution.handoff@v1` remains `BLOCKED` unless explicitly enabled for Workflow Executor test. |
| `bhiv.biqos.bff.prod.v1` *(proposed)* | **Production** (register separately after E2E passes) | `cmo.intelligence.read@v1`, `cmo.artha.read@v1`, `cmo.ops.plan@v1`, `cmo.proposal.evaluate@v1`, `cmo.gate.approve@v1` | BIQOS BFF calling CMO on behalf of authenticated BIQOS users. |
| `bhiv.tantra.execution.prod.v1` *(if applicable)* | **Production** (register separately if needed) | `cmo.execution.handoff@v1` *(only if TANTRA/Workflow Executor calls back into CMO)* | Restricted to authorized execution handoff/status callbacks. |

---

## 4. CMO Runtime Verifier Alignment Checklist (For Rhugved)

Audit of [src/evidence_rag/api/security.py](../src/evidence_rag/api/security.py) and [src/evidence_rag/api/config.py](../src/evidence_rag/api/config.py) against `SARATHI_TOKEN_CONSUMER_CONTRACT.md` (v1.5) identified these items to fix before live E2E testing:

1. **Read `sarathi:`-prefixed claims:** Update [security.py](../src/evidence_rag/api/security.py) to read `sarathi:evaluator_id`, `sarathi:policy_reference`, `sarathi:verdict`, `sarathi:trace_id`, and `sarathi:execution_id` (currently reads without `sarathi:` prefix).
2. **Do not require `roles` on Sarathi tokens:** Remove the mandatory `roles` list requirement for Sarathi capability tokens; authorize via `sarathi:evaluator_id` + `sarathi:policy_reference` against Sections 2–3 above.
3. **Strict verdict match:** Enforce `sarathi:verdict == "ALLOW"` (case-sensitive exact match; do not accept `PASS`, `CERTIFIED`, or `APPROVED`).
4. **Pin `kid` & `x` in config:** Support pinned Ed25519 `(kid, x)` keys (`34c9360e7c217c451550d82a78a2321fbe219e4e8ca7abedbabd64428ec4b164` / `-n20blueFa_FLURCtxozlATby0PqafpgQy7b4cR-V8I`) in config rather than relying on JWKS as the source of trust.
5. **Enforce caller & policy table:** Reject any `sarathi:evaluator_id` not in Section 3 or any `sarathi:policy_reference` not permitted for that caller and route.
6. **Lifetime & leeway:** Enforce `exp - iat <= 60` seconds, `nbf == iat`, and clock leeway `<= 5` seconds for Sarathi tokens.
7. **Audit logging:** Log `sarathi:trace_id`, `sarathi:execution_id` (bounded/sanitized as untrusted text), `sub`, and `sarathi:evaluator_id` on every request.
8. **Issuer/audience cleanup:** Remove `tantra-sarathi` and `masterdb` from CMO's allowed defaults in [config.py](../src/evidence_rag/api/config.py); keep `AUTH_TANTRA_EDDSA_ONLY=true`.
