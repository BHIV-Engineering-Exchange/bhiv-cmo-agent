# CMO–MasterDB Remote Persistence Test Report

- **Date:** 2026-12-23
- **Environment:** Isolated local test environment (SQLite + ASGI `TestClient` + ephemeral Ed25519 keypair)

## 1. CMO Agent Test Suite (`bhiv-cmo-agent`)

- **Command:** `python -m pytest -q` (Python 3.13.6)
- **Result:** **263 passed, 0 failed** in 48.01s
- **Lint / Compile / Diff / Schema:**
  - `flake8 --max-line-length=150` on all changed files: **0 errors**
  - `python -m compileall -q src/ tests/`: **0 errors**
  - `git diff --check`: **0 errors**
  - `CMO_WORKFLOW_RECORD_SCHEMA.json` & `CMO_MASTERDB_PROPOSED_OPENAPI.yaml` parse validation: **PASS** (`SCHEMA_AND_OPENAPI_VALID`)
- **Frontend Build (`frontend/`):**
  - `npm ci`: **PASS** (115 packages, 0 vulnerabilities)
  - `npm run build` (`vite v6.4.6`): **PASS** (35 modules transformed, built in 737ms)

## 2. MasterDB Test Suite (`masterdb-cmo-wt`)

- **Full Suite (`python -m pytest -q`, Python 3.12.7):** **1234 passed, 10 skipped, 2 errors** in 808.00s.
  - Both setup errors (`test_cmo_workflows_auth_tenant_entitlement_and_validation`, `test_cmo_openapi_and_ready_check`) were caused by `monkeypatch.setattr(main.app.state, "cmo_service", svc)` missing `raising=False`.
- **Post-Fix Verification (`tests/test_central_data_platform_api.py tests/test_cmo_workflows_persistence.py`):** **37 passed** in 20.24s.
- **PostgreSQL Integration:** Local `001_create_cmo_workflows.sql` / `001_rollback_cmo_workflows.sql` prepared; live PostgreSQL execution deferred pending authorized database provisioning.
- **Lint / Compile / Diff:**
  - `flake8 --max-line-length=150 api/cmo.py services/cmo/ tests/test_cmo_workflows_persistence.py`: **0 errors**
  - `python -m compileall -q api/ services/ tests/`: **0 errors**
  - `git diff --check`: **0 errors**

## 3. Isolated Local End-to-End Verification

Executed `run_local_e2e.py` connecting CMO `MasterDBPersistenceAdapter` (`ENVIRONMENT=production`, `MASTERDB_ALLOW_LOCAL_FALLBACK=false`) to MasterDB FastAPI `main.app` backed by `CmoWorkflowService(sqlite://...)` and ephemeral Ed25519 keys:

1. Ephemeral Ed25519 JWT minted (`iss=https://sarathi.bhiv.internal/authority`, `aud=masterdb`, `sub=CMO_AGENT`) and verified with `EdDSA`.
2. `GET /ready` -> **200 OK**.
3. `POST /pravah/events` (`INGESTION_REQUESTED`) -> **201 Created** (`REGISTERED -> INGESTED`).
4. `adapter.save_record(record)` -> `POST /cmo/workflows` (**201 Created**, `version=1`) + `POST /pravah/events` (`VALIDATION_COMPLETED`, `INGESTED -> VALIDATED`).
5. `adapter.get_remote_workflow(req_id)` -> `GET /cmo/workflows/{req_id}` (**200 OK**).
6. `adapter.update_remote_workflow(record)` -> `PATCH /cmo/workflows/{req_id}` (**200 OK**, `version=2`, `status=APPROVED`, 2-entry audit history preserved).
7. Cross-tenant `GET /cmo/workflows/{req_id}` with `X-Tenant-ID: tenant:unauthorized` -> **403 Forbidden**.
8. Duplicate `POST /cmo/workflows` with same `Idempotency-Key` -> **201 Created** then **200 OK**.
9. Result: `ISOLATED_LOCAL_E2E_PASS REQ-E2E-971516f5`.

## 4. Not Yet Executed (External Dependencies)

- Live production/staging PostgreSQL persistence tests against `https://kosha.blackholeinfiverse.com`.
- Live Sarathi-issued EdDSA token verification against production `/cmo/workflows`.
