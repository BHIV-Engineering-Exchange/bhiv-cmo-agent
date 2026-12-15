# CMO Runtime Deployment Guide (`CMO_DEPLOYMENT_GUIDE.md`)

**Deployment Posture:** Containerized FastAPI Path B Microservice (`python:3.11.9-slim`, non-root user `cmo`, port `8000`)  
**Important Notice:** No live cloud VM/Render deployment is claimed from this workspace; this guide documents verified Docker/Compose configuration and local staging launch procedures.

---

## 1. Prerequisites & Configuration

1. Copy `.env.example` to `.env` (never commit `.env` or private keys):
   - **Authentication:** Set `API_AUTH_ENABLED=true`. For staging/production TANTRA tokens, set `AUTH_STRICT_RS256=true` and supply `AUTH_JWT_PUBLIC_KEY` (or mount PEM file and set `AUTH_JWT_PUBLIC_KEY_PATH`).
   - **MASTERDB Connectivity:** Point `MASTERDB_URL` to a running `bhiv-masterdb-ingestion-certification-service` instance (e.g. `http://host.docker.internal:8000` or shared Docker network `http://masterdb:8000`). Optionally configure `MASTERDB_ACTOR`, `MASTERDB_PASSWORD` (runtime env/secret), or `MASTERDB_BEARER_TOKEN`.
   - **ARTHA Read-Only Finance:** Set `ARTHA_URL` if running BHIV ARTHA; keep `ARTHA_READ_ONLY=true` and `ARTHA_WRITE_CONTRACT_APPROVED=false`.
   - **Execution Guardrails:** Keep `CMO_EXECUTION_ENABLED=false` and `CMO_EXECUTION_APPROVED_CONTRACT_ID=` blank so real-world publishing/spending stays disabled.

---

## 2. Docker & Docker Compose Execution

### Build & Validate
```bash
docker compose config
docker compose build cmo-api
docker compose up -d cmo-api
```

- `cmo-api` exposes container port `8000` mapped to host port `8001` (`http://127.0.0.1:8001`).
- Persistent named volumes:
  - `cmo_records` -> `/app/data/workflow_records`
  - `cmo_governance` -> `/app/data/governance`
  - `cmo_logs` -> `/app/logs`
- Healthcheck probes `http://127.0.0.1:8000/health` every 15s (`cmo` non-root user).
- Unlike the legacy mock stub, `docker-compose.yml` no longer runs an inline `cmo-masterdb-mock` server; it connects to an authentic external/networked MASTERDB container via `MASTERDB_URL`.

### Production Compose Template & CI/CD
- `.github/workflows/cicd.yml` validates `docker-compose.production.template.yml` and runs the full `pytest tests/` gate inside `python:3.11.9-slim`.
- Production image build & VM SSH deployment execute strictly on `main` pushes with CI secrets (`DOCKER_USERNAME`, `DOCKER_PASSWORD`, `CMO_ENV_FILE`).

---

## 3. Local Bare-Metal Run (Windows / Linux Virtualenv)

```bash
python -m pip install -r requirements.txt
pip install --no-deps -e .
uvicorn evidence_rag.api.app:app --host 0.0.0.0 --port 8001
```

Verify runtime readiness:
```bash
curl -f http://127.0.0.1:8001/health
```
