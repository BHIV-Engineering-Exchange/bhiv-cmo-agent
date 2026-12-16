Produced: 2026-12-08 (Day 1 convergence packet). Status vocabulary: VERIFIED LIVE, VERIFIED NON-PRODUCTION, SIMULATED, PROPOSED, BLOCKED, UNKNOWN.

# Known Gaps and Blockers

## 1. Registered Gaps (GAP-22 to GAP-25)

| ID | Description | Owner | Status | Notes / Source |
| --- | --- | --- | --- | --- |
| `GAP-22` | Benchmark commit/folder provenance `UNKNOWN` (14-query benchmark reported at `6136be3`, Python 3.11.9) | Rhugved | `VERIFIED NON-PRODUCTION` | Historical `6136be3` provenance updated through `1961bb5` -> `e1b9388` -> `be9678a`; `git remote -v` aligned directly to `https://github.com/BHIV-Engineering-Exchange/bhiv-cmo-agent.git` (`GAP-32`). |
| `GAP-23` | MASTERDB schema mismatch: NIYANTRAN 5-field model vs CMO `WorkflowRecord` 16-field model | Kavy, Pratik | `BLOCKED` | PO Option C (2026-12-08): keep local `records.json` for Phase 1; defer 16-field remote persistence to Phase 2 |
| `GAP-24` | MASTERDB API format not yet verified via `/openapi.json` | Kavy, Rhugved | `BLOCKED` | Kavy confirmed REST flow (`GET /capabilities`, `GET /capabilities/{id}/contract`, `POST /capabilities/{id}/access`, `POST /capabilities/{id}/retrieve`) for `cap-cmo-marketing-intelligence` (2026-12-08) |
| `GAP-25` | PRANA `POST /prana/ingest` synchronous forwarding timeout (`PRANA_API_KEY` fixed on `2026-12-14`, `401` resolved) | Rukkaiya | `BLOCKED` | Updated `25`-char `PRANA_API_KEY` authenticates and persists events in PRANA MongoDB (`GET /replay/TRC-20261214-A7F4BD31` -> `HTTP 200 VERIFIED_IN_PRANA_DB`, `submission_id=prana-d0bcc3bc8984`); however `POST /prana/ingest` synchronously awaits downstream Karma (`8102`) + Bucket (`8012`) forwarding (15s–20s+), causing client `TIMEOUT` at `PRANA_TIMEOUT_SECONDS=2.0`. Needs server-side async forwarding / fast ACK. |
| `GAP-26` | `requirements.lock` was stale (`2026-11-11`, omitted `fastapi`, `uvicorn`, `PyJWT[crypto]`, `jsonschema`) | Rhugved | `VERIFIED NON-PRODUCTION` | **Closed locally (2026-12-12):** regenerated `requirements.lock` from `.venv` Python `3.11.9` (`80` lines incl. `fastapi`, `uvicorn`, `PyJWT`, `cryptography`, `jsonschema`); Docker & CI still explicitly pin `numpy==1.26.4` + `requirements.txt`. |
| `GAP-27` | `GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, `GAP-REP-02` previously returned `ANSWERED` (`0.6923` = `9/13` abstention accuracy in `20dee93`) | Rhugved / Rupam / Pratik | `VERIFIED NON-PRODUCTION` | **Closed locally in `be9678a` (`2026-12-11`):** fixed via word-boundary short-token matching in `retrieval.py` + consolidated `_should_abstain_unbacked_query()` in `generation.py`. Updated `benchmark_26q_eval.json` hits **`13/13` (`abstention_accuracy = 1.0`, `status_accuracy = 1.0`, `mean_recall_at_4 = 1.0`, `mrr = 0.9487`)** (`ISO-01` routed to `default.yaml` `DOC-003` isolation index). |
| `GAP-28` | `logs/rag_system.log` was tracked in git and changed whenever the app ran | Rhugved | `VERIFIED NON-PRODUCTION` | **Closed locally (2026-12-12):** untracked via `git rm --cached logs/rag_system.log`; ignored via `.gitignore`. |
| `GAP-29` | `ArthaClient` and `MasterDBPersistenceAdapter` are tested only against `httpx.MockTransport` mocks. No live URL and no live trace ID. | Rhugved | `SIMULATED` | Pratik (2026-12-10) |
| `GAP-30` | `benchmark_26q_eval.json` `REPORTED` `abstention_accuracy=0.6923` (`9/13`, `recall=0.9231`); `GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, `GAP-REP-02` returned `ANSWERED`, `ISO-01` returned `INSUFFICIENT_EVIDENCE`. **Update (2026-12-11, `49d8fa1`):** Pratik `REPORTED` `243 passed in 13.16s` and `abstention_accuracy = 1.0` (`13/13 POD-12 PASS`, closed locally). | Rhugved / Pratik | `VERIFIED NON-PRODUCTION` | `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/ABSTENTION_FAILURE_ANALYSIS.md` |
| `GAP-31` | `BIQOS_SYSTEM_INTEGRATION_MATRIX.csv` and `CXO_INTEGRATION_MATRIX.csv` on `origin` mark mock-only rows (`PRANA`, `Bucket`, `InsightFlow`, `VAJRA`, `ARTHA`, `Workflow Executor`, `CXO Suite`) as `VERIFIED NON-PRODUCTION` instead of `SIMULATED` or `PROPOSED`. | Rhugved | `SIMULATED` | `origin/feat/cmo-v2-convergence-po` |
| `GAP-32` | `GAP-22`: legacy `Rupam072006/evidence-grounded-rag` URL differed in text vs `BHIV-Engineering-Exchange/bhiv-cmo-agent` | Rhugved | `VERIFIED NON-PRODUCTION` | **Closed locally (2026-12-12):** `git remote -v` verified as `https://github.com/BHIV-Engineering-Exchange/bhiv-cmo-agent.git` and active `HANDOVER.md` / `EOD_DAY3_RHUGVED.md` updated. |

## 2. Platform & Integration Blockers

| ID / System | Blocker | Owner | Status | Source / Date |
| --- | --- | --- | --- | --- |
| `BLK-001` / **TANTRA** | Deployed Dev Sarathi base URL `UNKNOWN` and non-production RS256 test token pending coordination (local JWKS `http://localhost:3001/.well-known/jwks.json` confirmed) | Kavy, Rhugved | `BLOCKED` | Kavy reply (2026-12-08); `src/evidence_rag/api/security.py` |
| `BLK-002` / **MASTERDB** | Dev base URL `UNKNOWN` (prod URL `https://kosha.blackholeinfiverse.com` recorded); remote `WorkflowRecord` persistence deferred to Phase 2 | Kavy, Rhugved | `BLOCKED` | Kavy reply & PO Option C (2026-12-08); `src/evidence_rag/api/masterdb_client.py` |
| `BLK-004` / `CMO-P1-10` / **MDU** | MDU registration of `cmo.intelligence_output.v1.1.1` not complete (MDU Spec v1 & Consumer Guide received; proposal under review; CMO reaches MDU through MASTERDB only) | Nupur, Harsha, Hariom, Pratik | `BLOCKED` | PO decision (2026-12-07); MDU owner Nupur confirmed (2026-12-09) |
| **Live Search Path** | No live online market/competitor/customer/product research path confirmed | Rhugved | `BLOCKED` | Asked 2026-12-07; 5 domains (Customer, Competitor, Product/GTM, Reputation, Opportunity/Threat) have 0 corpus docs |
| **Bucket** | Historical `2026-12-12` `GET /bucket/latest-hash` returned `HTTP 200 OK` (`artifact_count=801831`, `TRC-BKT-LIVE-02`); `2026-12-14` live `POST /bucket/artifact` (`TRC-BKT-LIVE-D56E76` / `TRC-20261214-A7F4BD31`) and PRANA internal forwarding hit **`TIMEOUT`** (`Read timed out` after `3s`–`5s`) | Siddhesh | `BLOCKED` (Read verified `2026-12-12`; `2026-12-14` write `TIMEOUT`) | `live_prana_and_bucket_probes.json`, `live_runtime_workflow_e2e.json` |
| **InsightFlow** | Deployment URL & `X-Insight-Token` pending (`InsightFlowClient` & `/integrations/insightflow/telemetry` wired locally; `decision_id` correlation contract) | Vijay | `SIMULATED` (Live `BLOCKED`) | Vijay contract; `MockTransport` in `test_ecosystem_adapters.py` (`GAP-31`) |
| **Workflow Executor** | `TANTRA_EXECUTION_KEY` & `NIYANTRAN_TENANT_ID=ten-bhiv-core` set in local `.env`; live dispatch stays gated OFF (`CMO_EXECUTION_ENABLED=false`) awaiting PO contract ID & Rudra handler confirmation | Rudra, Pratik | `SIMULATED` (Live `BLOCKED`) | Rudra Niyantran contract (2026-12-10); `src/evidence_rag/api/routes/contracts.py` |
| **ARTHA** | Live `GET https://artha.blackholeinfiverse.com/api/v1/ledger/summary` reached with `ARTHA_API_TOKEN`, returning `HTTP 401 ("User not found", trace TRC-20261212-b9abf239)`; `ArthaClient` updated to strip `/dashboard` and reject HTML SPA fallbacks | Ashmit | `BLOCKED` | Live probe `2026-12-12` (`live_vajra_and_artha_probes.json`); needs active ARTHA DB user mapped to token |
| **MANTRA / YANTRA / VAJRA** | Live **VAJRA** exercised (`POST /api/governance/canonical-digest` -> `HTTP 200 OK` `TRC-VJR-LIVE-DIG-01`; `POST /api/v1/permission/check` -> `HTTP 403 DENY` `TRC-VJR-LIVE-CHK-01`); `MANTRA`/`YANTRA` not direct CMO integrations per Harsha | Ashmit (MANTRA/YANTRA), Prakash (VAJRA) | `VERIFIED LIVE` (**VAJRA**) / `UNKNOWN` | Live probe `2026-12-12` (`live_vajra_and_artha_probes.json`); actor `CMO_AGENT` permission grant pending Prakash |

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
| **Rukkaiya** | Fix PRANA `POST /prana/ingest` synchronous forwarding latency (`GAP-25`: key fixed on `2026-12-14` & MongoDB persistence proven via `/replay`, but ingest blocks >15s awaiting Karma/Bucket forwards) | `BLOCKED` | `UNKNOWN` |
| **Siddhesh** | Bucket auth header/credentials for `http://163.128.209.18:8012` | `UNKNOWN` | `UNKNOWN` |
| **Rhugved** | Local runtime items (`POD-06`, `CMO-P1-14`, `--queries`/`--output` eval flags, JWKS, PRANA/Bucket/InsightFlow/VAJRA/Niyantran adapters, Journeys A/B/C, evidence packet) completed as `VERIFIED NON-PRODUCTION`; live search path remains unconfigured (`BLOCKED`) | `VERIFIED NON-PRODUCTION` (Live search `BLOCKED`) | Local work completed 2026-12-10; live upstream calls await owner keys/URLs |
| **ARTHA / InsightFlow / Workflow Executor / CXO owners** | Owner + ETA confirmation before Day 2 CXO integration (`13:35–15:05`) | `UNKNOWN` | `UNKNOWN` (need owner + ETA) |

## 5. Deployed VM Verification Blockers (`2026-12-15` -> Remediated `2026-12-16` Pending `main` Redeploy)

| ID / System | Blocker / Defect | Owner | Status | Source / Evidence |
| --- | --- | --- | --- | --- |
| `PO-DEP-01` (`P0`) | `POST /api/v1/query` and `GET /api/v1/contracts/intelligence-output` returned `HTTP 500 Internal Server Error` on `https://cmo.blackholeinfiverse.com/` (`fd8fdf3`) because `Dockerfile` / `Dockerfile.prod` omitted `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/` | Rhugved, Rupam | `VERIFIED NON-PRODUCTION` (Fixed in `Dockerfile`, `Dockerfile.prod`, `contract_validator.py`, `query.py`, `contracts.py`; pending merge to `main` CI rebuild/deploy) | `test_po_dep_01_dockerfiles_copy_frozen_contracts_and_missing_schema_fails_cleanly`, `CMO_RUNTIME_REPORT.md` |
| `PO-DEP-02` (`P1`) | Deployed VM `GET /api/v1/integrations/status` reports `tantra.strict_rs256=false`, `masterdb=LOCAL_STORE_FALLBACK`, `artha=ARTHA_UNCONNECTED`, `prana.configured=false`, and `bucket`/`insightflow`/`vajra`/`cxo_suite`/`workflow_executor_niyantran` all `BLOCKED_NOT_CONFIGURED` because `.github/workflows/cicd.yml` injects `.env` exclusively from GitHub Secret `CMO_ENV_FILE` | Rhugved, Kavy, Infra / PO, Platform Owners | `BLOCKED` (`docker-compose.yml` updated; requires Repo Admin update of `CMO_ENV_FILE` with available keys + pending owner URLs/keys `BLK-001`, `BLK-002`, `InsightFlow`, `CXO_ENDPOINTS_JSON`) | `deployed_po_acceptance_20261215.json`, `independent_deployed_verification_20261215.json`, `CMO_RUNTIME_REPORT.md` |
| `IND-SEC-01` (`P1`) | In `development_session` mode (`AUTH_STRICT_RS256=false`), arbitrary opaque strings (`invalid-mock-token-999`) and forged RS256 JWTs returned `HTTP 200` on `GET /api/v1/auth/whoami` | Rhugved, Kavy | `VERIFIED NON-PRODUCTION` (Code fixed in `security.py`: arbitrary strings & unverified/forged JWTs now fail closed with `HTTP 401`; enabling `AUTH_STRICT_RS256=true` on VM remains `BLOCKED` pending `BLK-001` TANTRA `AUTH_JWKS_URL` + `CMO_ENV_FILE` update) | `test_ind_sec_01_rejects_arbitrary_and_forged_bearer_tokens_in_non_strict_mode`, `INDEPENDENT_TEST_REPORT_20261215.md` |


