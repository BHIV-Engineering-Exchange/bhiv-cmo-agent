# CMO Agent V2 — Day 2 Journey Verification & Product Defect Log

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-11` |
| **Version** | `1.0.0` |
| **Owner** | Pratik Bhuwad (Product Owner) |
| **Plan Reference** | Day 2 (`16:05–17:20`) — Run User Journeys & Record Product Defects by Severity |
| **Branch / Baseline** | `feat/cmo-v2-convergence-po` @ `93b01c1` |
| **Verification Status** | `VERIFIED NON-PRODUCTION` (Local isolated `.venv`, Python 3.11.9, `numpy==1.26.4`) |

---

## 1. Local User Journey & Acceptance Test Run (`VERIFIED NON-PRODUCTION`)

**Command Run:**
```powershell
.\.venv\Scripts\pytest.exe tests/functional/test_cmo_executive_command_center.py tests/functional/test_v2_linkedin_acceptance.py tests/functional/test_day3_scenarios.py tests/functional/test_api_endpoints.py tests/functional/test_artha_integration.py tests/functional/test_masterdb_runtime_e2e.py -v --tb=short
```

**Result:** **55 passed in 6.60s** (0 failed, 0 skipped)

| Suite | Scope Covered | Result |
|---|---|---|
| `tests/functional/test_cmo_executive_command_center.py` | Command Center KPIs, 5-Gate Governance queue, sign-off, `409` replay rejection, Omni-Search chat, auth | `16 passed` |
| `tests/functional/test_v2_linkedin_acceptance.py` | Governance hard-stop (`AC-4`), reviewer validation (`AC-5`), duplicate prevention (`AC-6`), CLI flow | `4 passed` |
| `tests/functional/test_day3_scenarios.py` | Grounded retrieval, abstention, conflict detection, prompt injection, empty corpus, fallback, approval boundary | `10 passed` |
| `tests/functional/test_api_endpoints.py` | `/health`, auth enforcement, `/query`, LinkedIn proposal halt, Linear TV abstention, approval/rejection, `409` replay, `MASTERDB` offline fallback | `15 passed` |
| `tests/functional/test_artha_integration.py` | `ARTHA` fail-closed write contracts, bearer auth, unreachable degradation to `UNKNOWN`, read-only enforcement | `5 passed` |
| `tests/functional/test_masterdb_runtime_e2e.py` | RS256 JWT verification, 5-pillar CMO validation, `MASTERDB` runtime/Pravah trace, timeout/tamper handling, `v1.1.1` contract checks | `5 passed` |

> **Honesty Note:** These 55 tests exercise `TestClient` / local fixtures (`VERIFIED NON-PRODUCTION`). They do **not** prove live deployed `BIQOS`, `TANTRA`, `MASTERDB`, `ARTHA`, `PRANA`, `Bucket`, or `Workflow Executor` connectivity.

---

## 2. Product & Contract Defects Logged by Severity

| Defect ID | Severity | Area / File | Observed Behaviour | Required Fix / Owner |
|---|---|---|---|---|
| **PO-DEF-01** | **High** | `src/evidence_rag/api/schemas.py` (`L34`), `src/evidence_rag/api/routes/query.py` (`L210, L279, L303`) | `/api/v1/query` still hardcodes `schema_version="v1.1.0"` instead of `"v1.1.1"`, and does not validate responses at runtime against `cmo.intelligence_output.v1.1.1.schema.json`. | Update `/query` to emit `"v1.1.1"` and enforce runtime schema validation (returning structured `error` + `confidence: null` on failure per `POD-06`). **Owner: Rhugved.** |
| **PO-DEF-02** | **High** | `src/evidence_rag/` (no live web search path) | No live web search integration exists, and local corpus has zero docs for the 5 convergence research topics (Market, Competitor, Product, Customer, Channel), causing Journeys A & B to return `INSUFFICIENT_EVIDENCE` on live research queries. | Confirm approved `BHIV`/`TANTRA`/`MANTRA`/`YANTRA` live research tool or mark `BLOCKED` with owner/ETA; ingest approved baseline docs if sanctioned. **Owner: Rhugved / Platform Owners.** |
| **PO-DEF-03** | **Medium** | `src/evidence_rag/api/routes/query.py` (`L288-L292`) | `POST /api/v1/query` hardcodes `inference=[]`, `assumptions=[]`, and `recommendation=None` even on `ANSWERED` responses, limiting Strategy & GTM workflow richness. | Populate structured `inference`, `assumptions`, and `recommendation` (or route Strategy/GTM workflows through a dedicated structured handler). **Owner: Rhugved / Rupam.** |
| **PO-DEF-04** | **Medium** | Ecosystem Integrations (`BIQOS_SYSTEM_INTEGRATION_MATRIX.csv`) | `MASTERDB` Dev URL, `TANTRA` Dev Sarathi URL & RS256 test token (`BLK-001`), `PRANA_API_KEY` (`GAP-25`), `Bucket` auth, `ARTHA` live owner, `InsightFlow`, and `Workflow Executor` remain `BLOCKED`/`UNKNOWN`. | Obtain Dev URLs/credentials from Kavy, Rukkaiya, Siddhesh, and CXO owners before Day 3 deployment verification. **Owner: Platform Owners / Pratik.** |
| **PO-DEF-05** | **Low** | Local Python Environment (`requirements.txt` / `.venv`) | System Python 3.11 with `NumPy 2.4.6` fails `scipy`/`sklearn` import (`_ARRAY_API not found`). Requires isolated `.venv` with `numpy==1.26.4` and cached/accessible `all-MiniLM-L6-v2` model. | Document `.venv` + `numpy==1.26.4` setup in `HANDOVER.md` and `CMO_DEPLOYMENT_GUIDE.md`. **Owner: Rhugved.** |
