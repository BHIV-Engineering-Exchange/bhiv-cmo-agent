Produced: 2026-12-09. Status: PROPOSED draft. Not run. Not deployed. Baseline: 93b01c1.

# Evidence Availability Matrix

> **Important:** Evidence that comes from synthetic or test documents supports a workflow test only, not a real business decision.

## 1. Domain & Corpus Availability

| CMO Domain | Corpus Documents | Rights / Access / Synthetic Notice (from Manifest) | Missing Evidence | Status |
| --- | --- | --- | --- | --- |
| **Market** | `DOC-MKT-001`, `DOC-MKT-003`, `DOC-021`, `DOC-022` | Synthetic demonstration / `SYNTHETIC TEST DATA` (doc headers); manifest rights `UNKNOWN` | Live market feed | `VERIFIED NON-PRODUCTION` |
| **Customer** | None | N/A | All customer/ICP/NPS corpus & live feed | `GAP` |
| **Competitor** | None | N/A | All competitor corpus & live search | `GAP` |
| **Brand** | `DOC-MKT-004` | `Synthetic demonstration compliance policy` (doc header); manifest rights `UNKNOWN` | Brand positioning & creative assets | `VERIFIED NON-PRODUCTION` |
| **Product** | None | N/A | All product readiness & capability docs | `GAP` |
| **GTM** | None | N/A | All GTM plan & launch docs | `GAP` |
| **Growth / Demand** | `DOC-021`, `DOC-023`, `DOC-MKT-001` | `SYNTHETIC TEST DATA` / synthetic demonstration (doc headers); manifest rights `UNKNOWN` | Live funnel & attribution data | `VERIFIED NON-PRODUCTION` |
| **Channel** | `DOC-MKT-002`, `DOC-MKT-003`, `DOC-MKT-004`, `DOC-022`–`DOC-026` | `SYNTHETIC TEST DATA` / synthetic demonstration (doc headers); manifest rights `UNKNOWN` | Live channel performance | `VERIFIED NON-PRODUCTION` |
| **Reputation** | None | N/A | All reputation/PR/sentiment data | `GAP` |
| **Opportunity / Threat** | None | N/A | All live opportunity/threat signals | `GAP` |

**Live Search Status:** `BLOCKED` (no live search path confirmed; all 5 `GAP` domains return `INSUFFICIENT_EVIDENCE` from the local corpus).

## 2. Code Path Availability

| Code Path / Component | Role | Status |
| --- | --- | --- |
| `src/evidence_rag/api/routes/query.py` (`POST /api/v1/query`) | Corpus Q&A & abstention | `VERIFIED NON-PRODUCTION` |
| `src/evidence_rag/api/routes/proposals.py` (`/proposals/evaluate`, `/approve`, `/reject`) | Proposal check & human gate | `VERIFIED NON-PRODUCTION` |
| `src/evidence_rag/api/routes/cmo_chat.py` (corpus-grounded path) | Policy RAG fallback | `VERIFIED NON-PRODUCTION` |
| `src/evidence_rag/api/routes/cmo_chat.py` (dashboard-metrics path) | Fixture-backed KPI chat | `SIMULATED` |
| `src/evidence_rag/api/routes/dashboard.py` & `governance.py` (`cmo_store.py`) | Executive dashboard & queue | `SIMULATED` |
| `src/evidence_rag/api/artha_client.py` (`ArthaClient`) | Financial read-only adapter | `SIMULATED` |
| `src/evidence_rag/api/masterdb_client.py` (`MasterDBPersistenceAdapter`) | Canonical retrieval/persistence adapter | `SIMULATED` |
| `src/evidence_rag/api/routes/contracts.py` (`/contracts/intelligence-output*`) | `v1.1.1` schema inspection & validation | `VERIFIED NON-PRODUCTION` |
| `src/evidence_rag/api/routes/contracts.py` (`/execution/execute`) | Dry-run execution gate | `UNKNOWN` |
