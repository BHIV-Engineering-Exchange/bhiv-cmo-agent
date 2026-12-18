# Deployed Runtime Environment & Endpoints

- **Deployed URL:** `https://cmo.blackholeinfiverse.com/`
- **Environment:** `production` (`cmo-agent-api-prod`, host port `8035 -> 8000`)
- **Contract Served:** `cmo.intelligence_output.v1.1.1` (`GET /api/v1/contracts/intelligence-output`, `POST /api/v1/query`)
- **`trace_id` Format:** `TRC-QRY-YYYYMMDD-<8_HEX_UPPER>` (e.g., `TRC-QRY-20261209-0F1288DF`)
- **Auth Posture:** `API_AUTH_ENABLED=true`, `AUTH_STRICT_RS256=false` (`development_session`, pending `BLK-001` TANTRA JWKS/token from Kavy)
- **Live Verification (`2026-12-17T05:19:23Z`):**
  - `GET /health` -> `200 OK` (`kernel_status: "READY"`, `persistence_status: "READY"`)
  - `GET /api/v1/contracts/intelligence-output` -> `200 OK` (`cmo.intelligence_output.v1.1.1`)
  - `GET /api/v1/contracts/intelligence-output` (unauthenticated) -> `401` (`Missing Authorization header.`)
- **Runtime Logs Location:** `docker logs cmo-agent-api-prod` and `/app/logs/cmo_service.log` (VM SSH access owned by Rhugved / Infra; direct VM log access for Rupam `BLOCKED` pending Infra).
