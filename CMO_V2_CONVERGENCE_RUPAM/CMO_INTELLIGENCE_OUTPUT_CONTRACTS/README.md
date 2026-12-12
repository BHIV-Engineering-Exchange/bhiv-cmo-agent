Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 636a7bb, no code or data changes. Tests not run.

# CMO Intelligence Output Contract (`v1.0.0`)

| Field | Value |
|---|---|
| **Contract Name** | `cmo.intelligence_output.v1` |
| **Version** | `v1.0.0` |
| **Implementation Status** | `PROPOSED` |
| **MDU Registration** | Pending (`BLOCKED` on MDU Parakosha schema registration) |
| **Target Repository** | `bhiv-cmo-agent` (no changes made to repo; draft only) |

---

## Purpose

This contract defines a unified, non-competing output envelope (`intelligence_output.v1.schema.json`) for CMO intelligence responses. It wraps and aligns the **existing** schemas already implemented in `bhiv-cmo-agent` without renaming or replacing them:

- `RAGResponse` & `Citation` & `RetrievedChunk` (`src/evidence_rag/schemas.py`) — `VERIFIED NON-PRODUCTION`
- `KnowledgeQueryResponse` (`src/evidence_rag/api/schemas.py`) — `VERIFIED NON-PRODUCTION`
- `WorkflowRecord`, `RecommendationReport`, `VerifiedFact` (`src/evidence_rag/workflow_schemas.py`) — `VERIFIED NON-PRODUCTION`
- `FreshnessResult` & `FreshnessStatus` (`src/evidence_rag/freshness.py`) — `VERIFIED NON-PRODUCTION`
- `cmo_provenance_metadata.schema.json` (`docs/proposals/cmo_provenance_metadata.schema.json`) — `PROPOSED` (MDU registration pending)

---

## Contents

- [intelligence_output.v1.schema.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/intelligence_output.v1.schema.json) — JSON Schema Draft 2020-12 contract definition.
- [RULES.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/RULES.md) — Unknown/null rules, abstention rules, validation rules, and exact field mapping to existing code.
- [GAP_VS_CURRENT_API.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/GAP_VS_CURRENT_API.md) — Field-by-field comparison against `KnowledgeQueryResponse`.
- `examples/` — Validated example payloads:
  - [answered.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/examples/answered.json)
  - [abstention.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/examples/abstention.json)
  - [error.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/examples/error.json)

