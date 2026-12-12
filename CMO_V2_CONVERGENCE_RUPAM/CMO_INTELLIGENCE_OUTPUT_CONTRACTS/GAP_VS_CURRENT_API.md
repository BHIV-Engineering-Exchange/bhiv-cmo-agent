Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 636a7bb, no code or data changes. Tests not run.

# Gap Analysis: `intelligence_output.v1` vs. Current API (`KnowledgeQueryResponse`)

**Scope:** Compares `cmo.intelligence_output.v1` (`PROPOSED`) against the currently implemented `POST /query` endpoint (`src/evidence_rag/api/routes/query.py`) and `KnowledgeQueryResponse` (`src/evidence_rag/api/schemas.py`, `VERIFIED NON-PRODUCTION`).

---

## Summary of Missing Fields in `KnowledgeQueryResponse`

`KnowledgeQueryResponse` (`src/evidence_rag/api/schemas.py`, lines 31–39) currently exposes only 7 fields:
`query`, `answer`, `confidence`, `citations`, `evidence`, `trace_id`, `timestamp`.

When `POST /query` runs (`src/evidence_rag/api/routes/query.py`, lines 25–45), `workflow.ask_policy_question(req.query)` returns a full `RAGResponse` (`src/evidence_rag/schemas.py`, lines 86–99), but the route handler discards key governance and diagnostic fields.

| Required Contract Field | Present in `KnowledgeQueryResponse`? | Present in Kernel (`RAGResponse` / `WorkflowRecord` / `FreshnessResult`)? | Exact Gap |
|---|---|---|---|
| **`status`** | **No** | Yes (`RAGResponse.status`, `WorkflowRecord.status`) | `query.py` drops `response.status`; insufficient evidence still returns HTTP 200 with no explicit `INSUFFICIENT_EVIDENCE` status field. |
| **`limitations`** | **No** | Yes (`RAGResponse.limitations`) | `query.py` drops `response.limitations` (e.g., sufficiency floor or caveat messages). |
| **`freshness`** | **No** | Yes (`FreshnessValidator` in `freshness.py`, used in `workflow.py` L230) | `ask_policy_question()` / `POST /query` does not attach `FreshnessResult` or 48h SLA status. |
| **`schema_version`** | **No** | No | No explicit contract version string (`"v1.0.0"`) is emitted by `KnowledgeQueryResponse`. |
| **`observed_facts`** | **No** | Yes (`RecommendationReport.verified_facts` in `workflow_schemas.py`) | `KnowledgeQueryResponse` returns raw `answer` + `citations` rather than structured `VerifiedFact` items. |
| **`provenance`** | **No** | Partial (`DocumentMetadata`, `cmo_provenance_metadata.schema.json`) | API response omits document `content_hash`, `version`, `rights`, and `owner`. |
| **`inference`** | **No** | Yes (`RecommendationReport.inferences`) | Only populated in `/proposals/evaluate`, not `/query`. |
| **`assumptions`** | **No** | Yes (`RecommendationReport.assumptions`) | Only populated in `/proposals/evaluate`, not `/query`. |
| **`unknowns`** | **No** | Yes (`RecommendationReport.unknowns`) | Only populated in `/proposals/evaluate`, not `/query`. |
| **`risks`** | **No** | Yes (`RecommendationReport.risk_assessment`) | Only populated in `/proposals/evaluate`, not `/query`. |
| **`recommendation`** | **No** | Yes (`RecommendationReport.summary` / `recommended_action`) | Only populated in `/proposals/evaluate`, not `/query`. |
| **`error`** | **No** | Partial (`ErrorResponse` on HTTP 500) | `query.py` raises `HTTPException(500)` on exception instead of returning a structured `error` object inside the unified envelope. |

