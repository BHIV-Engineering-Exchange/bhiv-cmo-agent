# Consolidated Convergence Integration Matrix (`evidence_packet/integration_matrix.md`)

| Field | Value |
|---|---|
| **Consolidated By** | Pratik Bhuwad (CMO Product Owner) |
| **Branch** | `feat/cmo-v2-convergence-po` |
| **Allowed Vocabulary** | `VERIFIED LIVE`, `VERIFIED NON-PRODUCTION`, `SIMULATED`, `PROPOSED`, `BLOCKED`, `UNKNOWN` |

---

## 1. Canonical Path B Integration Status (`CMO Kernel → FastAPI → MASTERDB`)

| Layer / Interface | Owner | Official Status | Concrete Evidence & Limitations |
|---|---|---|---|
| **CMO Kernel (`src/evidence_rag/`)** | Rupam / Rhugved | `VERIFIED NON-PRODUCTION` | Deterministic retrieval, abstention, freshness, conflict detection, `quote` + `char_offset` (`219 passed in 9.78s` in `phase1_pytest_raw_output.txt`). |
| **FastAPI Microservice (`src/evidence_rag/api/`)** | Rhugved | `VERIFIED NON-PRODUCTION` | `/health`, `/query` (`v1.1.1` validated `3/3`), `/proposals/*`, `/auth/session`, `/dashboard/*`, `/governance/*`, `/cmo/chat`. |
| **Executive Command Center (`cmo_store.py`)** | Rhugved / Pratik | `SIMULATED` | Fixture-backed KPIs/OKRs/Budget/Forecast explicitly badged `X-CMO-Data-Status: SIMULATED` (`phase1_dashboard_simulated_traces.json`). |
| **MASTERDB (Local / Testbed)** | Kavy / Rhugved | `VERIFIED NON-PRODUCTION` | `MasterDBPersistenceAdapter` falls back to local `RecordStore` when `MASTERDB_URL` is local/unreachable (`GAP-04`). |
| **MASTERDB (Production Render)** | Kavy / Platform Security | `BLOCKED` | Fails closed `401` pending TANTRA Sarathi RS256 token (`BLK-001`) and persistent `MASTERDB_DATABASE_URL` (`BLK-002`). |

---

## 2. Ecosystem 8-Boundary Convergence Summary

| System | Role | Status | Blocker / Next Action |
|---|---|---|---|
| **TMS / GC SHAKTI** | Strategy & Governance Authority | `PROPOSED` | Awaiting executive convergence sign-off; 5-Gate queue implemented locally (`SIMULATED` / `VERIFIED NON-PRODUCTION`). |
| **MDU Parakosha** | Canonical Schema Authority | `BLOCKED` | `CMO-P1-10` (`BLK-004`): Hariom + Pratik to submit `MDU_REGISTRATION_PACKAGE.md` (`v1.1.1`). |
| **MASTERDB** | Canonical Retrieval Substrate | `VERIFIED NON-PRODUCTION` (Local) / `BLOCKED` (Prod) | `CMO-P1-09` (`BLK-001`, `BLK-002`). |
| **TANTRA / VAJRA** | Auth, Identity & Permissions | `BLOCKED` | `CMO-P1-14` (`GAP-02`): `reviewer_identity` not yet bound to TANTRA JWT claims. |
| **ARTHA** | Financial Source of Truth (Read-Only) | `PROPOSED` | `cmo.artha_economics.v2` drafted; zero financial writes. |
| **Workflow Executor** | Real-World Execution Engine | `BLOCKED` *(Intentional)* | `BLK-006`: Real-world campaign activation/spend strictly disabled in Phase 1. |
| **Bucket / InsightFlow** | Evidence & Telemetry | `PROPOSED` | Local `trace_id` logs generated (`TRC-*`); live streaming connector pending (`BLK-008`). |
| **BIQOS / CXO Suite** | Shared Founder Workspace | `PROPOSED` | `index.html` aligned for `CMO-P1-04`; shared BIQOS route registration pending (`BLK-007`). |
