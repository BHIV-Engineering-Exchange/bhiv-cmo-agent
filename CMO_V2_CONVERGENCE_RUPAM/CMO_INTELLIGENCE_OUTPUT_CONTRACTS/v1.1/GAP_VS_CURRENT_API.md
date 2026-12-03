Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ d4fc376 (code unchanged since ba11463; later commits add documents only). Tests not run.

# Gap Analysis: `intelligence_output.v1.1` vs. Current Code & API

Compares `v1.1.0` (`PROPOSED`) against `KnowledgeQueryResponse` (`src/evidence_rag/api/schemas.py`), `POST /query` (`src/evidence_rag/api/routes/query.py`), `RAGPipeline.query()` (`src/evidence_rag/pipeline.py`), and `CitationValidator` (`src/evidence_rag/evidence.py`) (`VERIFIED NON-PRODUCTION`).

| `v1.1.0` Field / Rule | Current Code State | Exact Gap |
|---|---|---|
| `schema_version` (`"v1.1.0"`) | Absent in `KnowledgeQueryResponse` | No version field emitted (`CMO-P1-13`). |
| `status` | `RAGResponse.status` exists in `schemas.py`, dropped by `query.py` (L38–45) | `/query` returns HTTP 200 without `status` (`CMO-P1-13`). |
| `limitations` | `RAGResponse.limitations` exists in `schemas.py`, dropped by `query.py` (L38–45) | `/query` drops `limitations` (`CMO-P1-13`). |
| `freshness` | `FreshnessValidator` exists in `freshness.py`, not called by `RAGPipeline.query()` | `/query` has no `freshness` source (`GAP-15`). |
| `confidence` (`null` on abstention/error) | `pipeline.py` (L184) returns `confidence=0.0` on `INSUFFICIENT_EVIDENCE` | Must return `null` on `INSUFFICIENT_EVIDENCE` and `ERROR` (`CMO-P1-13`). |
| `observed_facts[].citation.quote` & `char_offset` | `evidence.py` (L35–41) creates `Citation` without `quote` (`None`) or `char_offset` | `QA-014` / `CMO-P1-08` open; `Chunk` has document-level `char_start`/`char_end` in `chunking.py`. |
| `risks` (`List[RiskItem]`) | `RiskItem` exists in `cmo_schemas.py` (L84–88), not in `KnowledgeQueryResponse` | `/query` has no `risks` field; `RecommendationReport.risk_assessment` is a `str`. |
| `provenance`, `inference`, `assumptions`, `unknowns`, `recommendation`, `error` | Absent in `KnowledgeQueryResponse` | Only `/proposals/evaluate` (`WorkflowRecord`) populates analysis fields; `/query` raises `HTTPException(500)` on error. |
