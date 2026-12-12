# Deployment Proof & Environment Status (`DEPLOYMENT_PROOF`)

**Status:** `BLOCKED` (Live/Staging Cloud Deployment; CI VM deployment is restricted to `main` branch only) | `VERIFIED NON-PRODUCTION` (Static Compose Config Validation, In-Process Probe & Live Local Uvicorn TCP Probe)  
**Formal PO Acceptance Verdict:** `NOT ACCEPTED` until deployed target, live integration traces, and Independent Tester sign-off are complete (`VERIFIED NON-PRODUCTION` complete with `13/13` POD-12 abstention and `26/26` 26Q status accuracy)  
**Branch / Release Candidate Commit:** `feat/cmo-v2-convergence-po` at `e7fe7d2` (plus Step 2 probe docs)  
**Owner:** Rhugved (Runtime / Integration)

---

## 1. Deployment Truth Statement
Per Convergence Plan Section 8 (*"Local test is not staging. Staging is not production"*):
- **Live / Staging VM Deployment:** `BLOCKED` — No remote target VM/cloud environment or CI/CD production secrets (`DOCKER_USERNAME`, `DOCKER_PASSWORD`, `VM_IP`, `VM_USERNAME`, `VM_PASSWORD`, `VM_PORT`, `AUTH_JWT_PUBLIC_KEY`, `PRANA_API_KEY`, `TANTRA_EXECUTION_KEY`, etc.) have been provisioned in this session.
- **Local Docker Daemon:** Docker Engine daemon is not running on this Windows workstation (`docker info` returned `open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`), so container image build/runtime execution is recorded honestly as not exercised here.

---

## 2. Verified Deployment Configuration & Artifacts
1. **Docker Compose Validation (Raw Log:** `docker_compose_validation_output.txt` **):**
   - `docker compose config --quiet` -> **`compose_dev_exit=0`** (`docker-compose.yml`)
   - `docker compose -f docker-compose.production.template.yml config --quiet` -> **`compose_prod_exit=0`** (`docker-compose.production.template.yml`)
2. **Live Local Uvicorn TCP Health Probe (Raw Log:** `local_uvicorn_health_probe.txt` **):**
   - Started `uvicorn evidence_rag.api.app:app --host 127.0.0.1 --port 8019` and probed live HTTP endpoints before clean process stop:
     - `GET http://127.0.0.1:8019/health` -> `200 OK` (`kernel_status="READY"`, `persistence_status="READY"`)
     - `GET http://127.0.0.1:8019/api/v1/health` -> `200 OK` (`version="2.0.0"`, `path="Path B"`)
3. **In-Process Application Health & Integration Status Probe:**
   - Verified via FastAPI `TestClient(create_app())` in `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/00_health_and_integrations_status.json`:
     - `GET /api/v1/health` -> `200 OK`
     - `GET /api/v1/integrations/status` -> `200 OK` (reporting fail-closed unconfigured posture for external dependencies and `execution_enabled=false` for Niyantran).
4. **CI/CD & Rollback Automation Assets in Repo:**
   - Pipeline & automated SSH rollback job: `.github/workflows/cicd.yml` (`Run isolated Python 3.11.9 pytest suite`, `Validate production deployment`, `Build production images`, `Deploy to remote production VM via SSH`, and `Rollback on deployment failure` polling `http://127.0.0.1:8035/health` against `docs/RELEASE_HISTORY.md`).
   - Container images & scripts: `Dockerfile`, `Dockerfile.prod`, `scripts/deploy.sh`, `scripts/healthcheck.sh`, and `CMO_DEPLOYMENT_GUIDE.md`.

---

## 3. Runbook & Rollback Summary
- **Local Bare-Metal Start (Windows `.venv`):**
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn evidence_rag.api.app:app --host 127.0.0.1 --port 8001
  ```
- **Containerized Staging Launch (Linux / Docker host):**
  ```bash
  cp .env.example .env   # populate secrets safely; keep CMO_EXECUTION_ENABLED=false until authorized
  bash scripts/deploy.sh
  ```
- **Rollback Procedure:**
  - Automated CI rollback in `.github/workflows/cicd.yml` extracts `LAST_HEALTHY_TAG` from `docs/RELEASE_HISTORY.md`, regenerates `docker-compose.production.yml`, runs `docker compose -f docker-compose.production.yml up -d --remove-orphans`, verifies `cmo-agent-api-prod` health and `http://127.0.0.1:8035/health`, and appends `ROLLBACK_SUCCESS` / `ROLLBACK_FAILED`.
  - Manual local git rollback: `git checkout <known-good-sha>` or `docker compose -f docker-compose.production.yml down` followed by redeploying the previous `IMG_TAG`.
