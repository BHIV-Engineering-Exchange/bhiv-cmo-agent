Produced: 2026-12-08 (Day 1 convergence packet). Status vocabulary: VERIFIED LIVE, VERIFIED NON-PRODUCTION, SIMULATED, PROPOSED, BLOCKED, UNKNOWN.

# Known Gaps and Blockers

## 1. Registered Gaps (GAP-22 to GAP-25)

| ID | Description | Owner | Status | Notes / Source |
| --- | --- | --- | --- | --- |
| `GAP-22` | Benchmark commit/folder provenance `UNKNOWN` (14-query benchmark reported at `6136be3`, Python 3.11.9) | Rhugved | `VERIFIED NON-PRODUCTION` | Pending `git rev-parse HEAD` & `git remote -v` from historical `6136be3` folder (2026-12-07 audit). **Update 2026-12-10/11:** `219` at `1961bb5`; canonical commit updated through `e1b9388` -> `be9678a`; active repo `git remote -v` is `Rupam072006/evidence-grounded-rag.git` redirecting to `BHIV-Engineering-Exchange/bhiv-cmo-agent.git` (`GAP-32`). |
| `GAP-23` | MASTERDB schema mismatch: NIYANTRAN 5-field model vs CMO `WorkflowRecord` 16-field model | Kavy, Pratik | `BLOCKED` | PO Option C (2026-12-08): keep local `records.json` for Phase 1; defer 16-field remote persistence to Phase 2 |
| `GAP-24` | MASTERDB API format not yet verified via `/openapi.json` | Kavy, Rhugved | `BLOCKED` | Kavy confirmed REST flow (`GET /capabilities`, `GET /capabilities/{id}/contract`, `POST /capabilities/{id}/access`, `POST /capabilities/{id}/retrieve`) for `cap-cmo-marketing-intelligence` (2026-12-08) |
| `GAP-25` | `PRANA_API_KEY` not received for `x-prana-api-key` header | Rukkaiya | `BLOCKED` | `POST http://163.128.209.18:8103/prana/ingest` marked `APPLICABLE` on state transitions only (2026-12-08) |
| `GAP-26` | `requirements.lock` is stale (generated 2026-11-11, `numpy==2.4.6`, no `fastapi`, `uvicorn`, `PyJWT[crypto]`, `jsonschema`). `Dockerfile` and `.github/workflows/cicd.yml` install `numpy==1.26.4` and `requirements.txt`. Fix: regenerate or drop. Severity: Low. | Rhugved | `VERIFIED NON-PRODUCTION` | Confirmed by Pratik 2026-12-10 |
| `GAP-27` | `GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, `GAP-REP-02` previously returned `ANSWERED` (`0.6923` = `9/13` abstention accuracy in `20dee93`) | Rhugved / Rupam / Pratik | `VERIFIED NON-PRODUCTION` | **Closed locally in `be9678a` (`2026-12-11`):** fixed via word-boundary short-token matching in `retrieval.py` + consolidated `_should_abstain_unbacked_query()` in `generation.py`. Updated `benchmark_26q_eval.json` hits **`13/13` (`abstention_accuracy = 1.0`, `status_accuracy = 0.9615`)** (`ISO-01` abstains on `marketing_index` by domain isolation). |
| `GAP-28` | `logs/rag_system.log` is tracked in git and changes whenever the app runs. Severity: Low. | Rhugved | `VERIFIED NON-PRODUCTION` | `git ls-files logs` |
| `GAP-29` | `ArthaClient` and `MasterDBPersistenceAdapter` are tested only against `httpx.MockTransport` mocks. No live URL and no live trace ID. | Rhugved | `SIMULATED` | Pratik (2026-12-10) |
| `GAP-30` | `benchmark_26q_eval.json` `REPORTED` `abstention_accuracy=0.6923` (`9/13`, `recall=0.9231`); `GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, `GAP-REP-02` returned `ANSWERED`, `ISO-01` returned `INSUFFICIENT_EVIDENCE`. **Update (2026-12-11, `49d8fa1`):** Pratik `REPORTED` `243 passed in 13.16s` and `abstention_accuracy = 1.0` (`13/13 POD-12 PASS`, closed locally). | Rhugved / Pratik | `VERIFIED NON-PRODUCTION` | `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/ABSTENTION_FAILURE_ANALYSIS.md` |
| `GAP-31` | `BIQOS_SYSTEM_INTEGRATION_MATRIX.csv` and `CXO_INTEGRATION_MATRIX.csv` on `origin` mark mock-only rows (`PRANA`, `Bucket`, `InsightFlow`, `VAJRA`, `ARTHA`, `Workflow Executor`, `CXO Suite`) as `VERIFIED NON-PRODUCTION` instead of `SIMULATED` or `PROPOSED`. | Rhugved | `SIMULATED` | `origin/feat/cmo-v2-convergence-po` |
| `GAP-32` | `GAP-22`: Rhugved's `EOD_DAY3_RHUGVED.md` & `HANDOVER.md` list `Rupam072006/evidence-grounded-rag` as remote, which differs from `BHIV-Engineering-Exchange/bhiv-cmo-agent`: `UNKNOWN`. | Rhugved | `UNKNOWN` | `origin/feat/cmo-v2-convergence-po` |

## 2. Platform & Integration Blockers

| ID / System | Blocker | Owner | Status | Source / Date |
| --- | --- | --- | --- | --- |
| `BLK-001` / **TANTRA** | Deployed Dev Sarathi base URL `UNKNOWN` and non-production RS256 test token pending coordination (local JWKS `http://localhost:3001/.well-known/jwks.json` confirmed) | Kavy, Rhugved | `BLOCKED` | Kavy reply (2026-12-08); `src/evidence_rag/api/security.py` |
| `BLK-002` / **MASTERDB** | Dev base URL `UNKNOWN` (prod URL `https://kosha.blackholeinfiverse.com` recorded); remote `WorkflowRecord` persistence deferred to Phase 2 | Kavy, Rhugved | `BLOCKED` | Kavy reply & PO Option C (2026-12-08); `src/evidence_rag/api/masterdb_client.py` |
| `BLK-004` / `CMO-P1-10` / **MDU** | MDU registration of `cmo.intelligence_output.v1.1.1` not complete (MDU Spec v1 & Consumer Guide received; proposal under review; CMO reaches MDU through MASTERDB only) | Nupur, Harsha, Hariom, Pratik | `BLOCKED` | PO decision (2026-12-07); MDU owner Nupur confirmed (2026-12-09) |
| **Live Search Path** | No live online market/competitor/customer/product research path confirmed | Rhugved | `BLOCKED` | Asked 2026-12-07; 5 domains (Customer, Competitor, Product/GTM, Reputation, Opportunity/Threat) have 0 corpus docs |
| **Bucket** | Auth header/credentials `UNKNOWN` (`BucketClient` & `/integrations/bucket/artifact` wired locally; Artifact Envelope `v1.0.0` confirmed at `http://163.128.209.18:8012/docs`) | Siddhesh | `SIMULATED` (Live `BLOCKED`) | Siddhesh message (2026-12-08); `MockTransport` in `test_ecosystem_adapters.py` (`GAP-31`) |
| **InsightFlow** | Deployment URL & `X-Insight-Token` pending (`InsightFlowClient` & `/integrations/insightflow/telemetry` wired locally; `decision_id` correlation contract) | Vijay | `SIMULATED` (Live `BLOCKED`) | Vijay contract; `MockTransport` in `test_ecosystem_adapters.py` (`GAP-31`) |
| **Workflow Executor** | `TANTRA_EXECUTION_KEY` & Niyantran downstream CMO handlers pending (`NiyantranClient` wired in `contracts.py`; default `CMO_EXECUTION_ENABLED=false` returns `403`) | Rudra | `SIMULATED` (Live `BLOCKED`) | Rudra Niyantran contract (2026-12-10); `MockTransport` in `test_ecosystem_adapters.py` (`GAP-31`) |
| **ARTHA** | Base URL `https://artha.blackholeinfiverse.com/dashboard` & `viewer` JWT pattern confirmed, but scoped `viewer` token not yet exercised against live URL | Ashmit | `SIMULATED` (Live `BLOCKED`) | Update (2026-12-08); `MockTransport` in `test_artha_integration.py` (`GAP-31`) |
| **MANTRA / YANTRA / VAJRA** | Not direct CMO integrations per Harsha; `VajraClient` & `/integrations/vajra/permission-check` wired locally pending `VAJRA_CYBER_SECRET` / `VAJRA_TANTRA_SECRET` | Ashmit (MANTRA/YANTRA), Prakash (VAJRA) | `SIMULATED` / `UNKNOWN` | Harsha message (2026-12-07); `MockTransport` in `test_ecosystem_adapters.py` (`GAP-31`) |

## 3. Code & Contract Gaps

| ID | Description | Owner | Status | Source |
| --- | --- | --- | --- | --- |
| `CMO-P1-14` | `reviewer_identity` / `signer_identity` bound to JWT `sub` when TANTRA RS256/JWKS token verified; dev fallback explicitly flags `identity_bound=false` | Rhugved | `VERIFIED NON-PRODUCTION` | `src/evidence_rag/api/routes/proposals.py`, `src/evidence_rag/api/routes/governance.py`, `tests/functional/test_convergence_runtime_items.py` |
| `POD-06` | `/query` emits `schema_version="v1.1.1"` (`09ace26` `PO-DEF-01`) and runs `validate_intelligence_output` at runtime (`5da638b`, returning structured error + `confidence: null` on failure) | Rhugved | `VERIFIED NON-PRODUCTION` | `src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/routes/query.py`, `tests/functional/test_convergence_runtime_items.py`, `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/journey_a_01_query_answered_v1_1_1.json` |

## Situation notes
- `09ace26` (authored by `RupamPatne07` while Rhugved was on leave) reviewed and confirmed by Rhugved on 2026-12-11 (`schemas.py`, `query.py`, `generation.py`, `test_phase1_convergence_alignment.py`); integrated cleanly with `5da638b` and `be9678a`.
- External mock-only integration rows updated to `SIMULATED` / `BLOCKED` in integration matrices per Status Vocabulary (`GAP-31`).

## 4. Pratik-Confirmed Owner / ETA Action Items (2026-12-08)

| Owner | Required Item | Status | ETA / Dependency |
| --- | --- | --- | --- |
| **Kavy** | MASTERDB Dev base URL (for `cap-cmo-marketing-intelligence` retrieval) + TANTRA Dev Sarathi base URL & non-prod RS256 test token (`BLK-001`) | `BLOCKED` | `UNKNOWN` |
| **Rukkaiya** | `PRANA_API_KEY` (`GAP-25`) for `http://163.128.209.18:8103/prana/ingest` | `BLOCKED` | `UNKNOWN` |
| **Siddhesh** | Bucket auth header/credentials for `http://163.128.209.18:8012` | `UNKNOWN` | `UNKNOWN` |
| **Rhugved** | Local runtime items (`POD-06`, `CMO-P1-14`, `--queries`/`--output` eval flags, JWKS, PRANA/Bucket/InsightFlow/VAJRA/Niyantran adapters, Journeys A/B/C, evidence packet) completed as `VERIFIED NON-PRODUCTION`; live search path remains unconfigured (`BLOCKED`) | `VERIFIED NON-PRODUCTION` (Live search `BLOCKED`) | Local work completed 2026-12-10; live upstream calls await owner keys/URLs |
| **ARTHA / InsightFlow / Workflow Executor / CXO owners** | Owner + ETA confirmation before Day 2 CXO integration (`13:35–15:05`) | `UNKNOWN` | `UNKNOWN` (need owner + ETA) |

