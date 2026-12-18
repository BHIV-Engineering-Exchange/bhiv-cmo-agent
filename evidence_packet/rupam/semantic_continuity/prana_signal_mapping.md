# PRANA Semantic & Signal Continuity

- **Status:** `VERIFIED LIVE` (`GAP-25` resolved `2026-12-17`)
- **Owner:** Rukkaiya
- **Endpoint:** `http://163.128.209.18:8103/prana/ingest` (`x-prana-api-key` header)
- **Signal Mapping:**
  - `PranaClient` (`src/evidence_rag/api/prana_client.py`) emits 6 transition-only lifecycle events (`source_system="cmo-agent-v2"`, `service="CMO_AGENT"`, `entity_id`, `trace_id`, `actor`, `timestamp`, `payload`).
  - Governance sign-off (`src/evidence_rag/api/routes/governance.py`) binds `entity_id=decision_id` and `trace_id=decision_id`.
- **Live Evidence (`2026-12-17`):**
  - Deployed VM `GET /api/v1/prana/status` reports `configured=true`.
  - Live `POST /prana/ingest` returned `HTTP 200 OK` (`124ms` server, `accepted=true`, `persisted=true`, `propagation_mode="async"`).
  - Immediate `GET /replay/TRC-20261217-F6950BAF` returned `HTTP 200 OK` (`VERIFIED_IN_PRANA_DB`).
  - **Trace ID:** `TRC-20261217-F6950BAF`
  - **Source Sample:** `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/live_vm_runtime_evidence_20261217.json`
