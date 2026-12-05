# CMO API & Intelligence Contracts (`CMO_API_CONTRACTS.md`)

**Contract Authority:** Rupam Patne's versioned contracts (`cmo.intelligence_output.v1.1.1`) + CMO Agent V2 Runtime (`Path B`)  
**Schema Path:** `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`

---

## 1. Canonical Intelligence Output Contract (`cmo.intelligence_output.v1.1.1`)

- **Runtime Validator:** `src/evidence_rag/api/contract_validator.py` (`Draft202012Validator` + semantic invariants from `RULES.md`)
- **Required 16 Fields:**
  `schema_version` (`"v1.1.0"` or `"v1.1.1"`), `trace_id` (`^TRC-(QRY-)?[0-9]{8}-[A-F0-9]{8}$`), `status` (`ANSWERED | INSUFFICIENT_EVIDENCE | CONFLICT_DETECTED | INVALID_INPUT | ERROR`), `evidence_ids` (`{document_ids, chunk_ids}`), `observed_facts` (with `quote` and `char_offset {start, end, basis: "chunk"}`), `retrieved_evidence`, `provenance`, `freshness` (48h SLA), `confidence` (`null` on `INSUFFICIENT_EVIDENCE` / `ERROR` / `INVALID_INPUT`), `inference`, `assumptions`, `unknowns`, `risks` (`List[{id, risk, severity}]`), `recommendation`, `limitations`, `error`.
- **Optional Legacy Compatibility Fields (Pratik Option A Decision):** `query`, `answer`, `citations`, `evidence`, `timestamp`.

### Contract Inspection & Validation Endpoints
- `GET /api/v1/contracts/intelligence-output` — Returns schema metadata, supported `schema_version` values, and full Draft 2020-12 JSON Schema.
- `POST /api/v1/contracts/intelligence-output/validate` — Validates any JSON response payload against `cmo.intelligence_output.v1.1.1` and semantic null-confidence rules.

---

## 2. Core CMO API Surface (Mounted at `/` and `/api/v1`)

| Group | Method & Path | Auth Required | Notes |
|---|---|---|---|
| **Health & Auth** | `GET /health`, `GET /auth/session`, `GET /auth/whoami`, `POST /auth/token` | `/health` & `/auth/session` & `/auth/token` public; `/auth/whoami` Bearer JWT | Propagates RS256/HS256 verification and MASTERDB token negotiation. |
| **Knowledge QA** | `POST /query` | Bearer | Returns `cmo.intelligence_output.v1.1.1`-compatible `KnowledgeQueryResponse` with `trace_id`, `provenance`, `freshness`, `char_offset`. |
| **Proposals** | `POST /proposals/evaluate`, `POST /proposals/{id}/approve`, `POST /proposals/{id}/reject`, `POST /proposals/{id}/replay`, `GET /proposals`, `GET /proposals/{id}` | Bearer | Human-in-the-loop hard stop + immutable audit record + `PravahEvent` sync. |
| **MASTERDB** | `GET /masterdb/status`, `GET /masterdb/capability`, `POST /masterdb/retrieve`, `POST /masterdb/validate-records`, `GET /masterdb/pravah/ledger` | Bearer | Access-grant retrieval, SHA-256 digest verification, 5-pillar campaign validation, Pravah ledger inspection. |
| **ARTHA (Read-Only)** | `GET /artha/status`, `GET /artha/economics`, `GET /artha/resources/{resource}`, `POST /artha/write` | Bearer | `GET`-only by default (`ARTHA_UNCONNECTED` offline fallback); `/artha/write` returns `403` unless contract-approved. |
| **Command Center** | `GET /dashboard/kpis`, `GET /dashboard/strategy-progress`, `GET /dashboard/campaign-portfolio`, `GET /dashboard/budget-summary`, `GET /dashboard/forecast-and-risks`, `GET /governance/*`, `POST /cmo/chat` | Bearer | Fixture-backed dashboard routes explicitly labeled `X-CMO-Data-Status: SIMULATED` (`cmo_store.py`). |
| **Execution Safety** | `GET /execution/status`, `POST /execution/execute` | Bearer | Returns `403 EXECUTION_DISABLED` unless `CMO_EXECUTION_ENABLED=true`, matching contract ID, and `APPROVED` workflow record. |
