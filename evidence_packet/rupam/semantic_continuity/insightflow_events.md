# InsightFlow Semantic & Telemetry Continuity

- **Status:** `VERIFIED LIVE`
- **Owner:** Ishan (InsightFlow / InsightCore)
- **Endpoint:** `http://163.128.209.18:8031/telemetry/ingest` (`X-Insight-Token` header)
- **Correlation Mapping:**
  - CMO route `POST /api/v1/integrations/insightflow/telemetry` sets `X-Trace-Id = decision_id`.
  - `InsightFlowClient.ingest_decision_telemetry()` (`src/evidence_rag/api/ecosystem_clients.py`) sends `decision_id` as the correlation ID (`client_id="cmo-agent-v2"`) and auto-generates `"timestamp": _utc_now_iso()`.
- **Live Evidence (`2026-12-17`):**
  - Deployed VM `POST /api/v1/integrations/insightflow/telemetry` returned `HTTP 200 OK` (`{status: ingested, decision_id: TRC-VM-INS-20261217-02}`, `call_count=3`).
  - **Trace ID:** `TRC-VM-INS-20261217-02`
  - **Source Sample:** `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/live_vm_runtime_evidence_20261217.json`
