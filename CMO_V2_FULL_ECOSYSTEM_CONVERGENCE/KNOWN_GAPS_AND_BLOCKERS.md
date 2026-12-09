Produced: 2026-12-08 (Day 1 convergence packet). Status vocabulary: VERIFIED LIVE, VERIFIED NON-PRODUCTION, SIMULATED, PROPOSED, BLOCKED, UNKNOWN.

# Known Gaps and Blockers

## 1. Registered Gaps (GAP-22 to GAP-25)

| ID | Description | Owner | Status | Notes / Source |
| --- | --- | --- | --- | --- |
| `GAP-22` | Benchmark commit/folder provenance `UNKNOWN` (14-query benchmark reported at `6136be3`, Python 3.11.9) | Rhugved | `UNKNOWN` | Pending `git rev-parse HEAD` & `git remote -v` from benchmark run folder (2026-12-07 audit) |
| `GAP-23` | MASTERDB schema mismatch: NIYANTRAN 5-field model vs CMO `WorkflowRecord` 16-field model | Kavy, Pratik | `BLOCKED` | PO Option C (2026-12-08): keep local `records.json` for Phase 1; defer 16-field remote persistence to Phase 2 |
| `GAP-24` | MASTERDB API format not yet verified via `/openapi.json` | Kavy, Rhugved | `BLOCKED` | Kavy confirmed REST flow (`GET /capabilities`, `GET /capabilities/{id}/contract`, `POST /capabilities/{id}/access`, `POST /capabilities/{id}/retrieve`) for `cap-cmo-marketing-intelligence` (2026-12-08) |
| `GAP-25` | `PRANA_API_KEY` not received for `x-prana-api-key` header | Rukkaiya | `BLOCKED` | `POST http://163.128.209.18:8103/prana/ingest` marked `APPLICABLE` on state transitions only (2026-12-08) |

## 2. Platform & Integration Blockers

| ID / System | Blocker | Owner | Status | Source / Date |
| --- | --- | --- | --- | --- |
| `BLK-001` / **TANTRA** | Deployed Dev Sarathi base URL `UNKNOWN` and non-production RS256 test token pending coordination (local JWKS `http://localhost:3001/.well-known/jwks.json` confirmed) | Kavy, Rhugved | `BLOCKED` | Kavy reply (2026-12-08); `src/evidence_rag/api/security.py` |
| `BLK-002` / **MASTERDB** | Dev base URL `UNKNOWN` (prod URL `https://kosha.blackholeinfiverse.com` recorded); remote `WorkflowRecord` persistence deferred to Phase 2 | Kavy, Rhugved | `BLOCKED` | Kavy reply & PO Option C (2026-12-08); `src/evidence_rag/api/masterdb_client.py` |
| `BLK-004` / `CMO-P1-10` / **MDU** | MDU registration of `cmo.intelligence_output.v1.1.1` not complete (MDU Spec v1 & Consumer Guide received; proposal under review; CMO reaches MDU through MASTERDB only) | Nupur, Harsha, Hariom, Pratik | `BLOCKED` | PO decision (2026-12-07); MDU owner Nupur confirmed (2026-12-09) |
| **Live Search Path** | No live online market/competitor/customer/product research path confirmed | Rhugved | `BLOCKED` | Asked 2026-12-07; 5 domains (Customer, Competitor, Product/GTM, Reputation, Opportunity/Threat) have 0 corpus docs |
| **Bucket** | Auth header/credentials `UNKNOWN` (Artifact Envelope `v1.0.0` confirmed at `http://163.128.209.18:8012/docs`) | Siddhesh | `UNKNOWN` | Siddhesh message (2026-12-08); asked 2026-12-07 |
| **InsightFlow** | No CMO contract held; auth `UNKNOWN` (MasterDB calls `PRAVAH_BHIV_INSIGHT_FLOW_BRIDGE` in `services/insightbridge_client.py`) | Vijay | `UNKNOWN` | Asked 2026-12-07; owner confirmed 2026-12-08 |
| **Workflow Executor** | Contract and live endpoint pending (CMO has dry-run gate only in `src/evidence_rag/api/routes/contracts.py`) | Rudra | `UNKNOWN` | Owner confirmed 2026-12-08 |
| **ARTHA** | Base URL `https://artha.blackholeinfiverse.com/dashboard` & `viewer` JWT pattern confirmed, but scoped `viewer` token not yet exercised; no call made yet; owner message and documents only | Ashmit | `PROPOSED` | Update (2026-12-08); `src/evidence_rag/api/artha_client.py` |
| **MANTRA / YANTRA / VAJRA** | Not direct CMO integrations per Harsha (VAJRA called from TANTRA runtime via `services/execution/vajra_client.js` or `POST /api/vajra/evidence/record` pending secret) | Ashmit (MANTRA/YANTRA), Prakash (VAJRA) | `UNKNOWN` | Harsha message (2026-12-07); owner update (2026-12-08) |

## 3. Code & Contract Gaps

| ID | Description | Owner | Status | Source |
| --- | --- | --- | --- | --- |
| `CMO-P1-14` | `reviewer_identity` / `signer_identity` validated from request body, not bound to JWT `sub` claim | Rhugved | `VERIFIED NON-PRODUCTION` | `src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py` |
| `POD-06` | `/query` still emits `schema_version="v1.1.0"` (4 hardcoded places) and does not run `validate_intelligence_output` at runtime | Rhugved | `PROPOSED` | `src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/routes/query.py` |

## 4. Pratik-Confirmed Owner / ETA Action Items (2026-12-08)

| Owner | Required Item | Status | ETA / Dependency |
| --- | --- | --- | --- |
| **Kavy** | MASTERDB Dev base URL (for `cap-cmo-marketing-intelligence` retrieval) + TANTRA Dev Sarathi base URL & non-prod RS256 test token (`BLK-001`) | `BLOCKED` | `UNKNOWN` |
| **Rukkaiya** | `PRANA_API_KEY` (`GAP-25`) for `http://163.128.209.18:8103/prana/ingest` | `BLOCKED` | `UNKNOWN` |
| **Siddhesh** | Bucket auth header/credentials for `http://163.128.209.18:8012` | `UNKNOWN` | `UNKNOWN` |
| **Rhugved** | Live search path confirmation, `/query` `v1.1.1` emission + runtime validation (`POD-06`), and `--queries` flag for the 12 abstention queries | `BLOCKED` | `UNKNOWN` (Rhugved on leave 2–3 days) |
| **ARTHA / InsightFlow / Workflow Executor / CXO owners** | Owner + ETA confirmation before Day 2 CXO integration (`13:35–15:05`) | `UNKNOWN` | `UNKNOWN` (need owner + ETA) |

