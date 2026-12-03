Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ d4fc376 (code unchanged since ba11463; later commits add documents only). Tests not run.

# Changelog: Contract `v1.0.0` → `v1.1.0`

**Status:** `PROPOSED` (MDU registration `BLOCKED` / `NOT REGISTERED`)

| # | Field / Rule Changed | `v1.0.0` | `v1.1.0` | Reason (PO / Backlog) | Effect on Current Code (`bhiv-cmo-agent`) |
|---|---|---|---|---|---|
| 1 | `schema_version` | `const: "v1.0.0"` | `const: "v1.1.0"` | Version bump for Phase 1 convergence | `KnowledgeQueryResponse` (`src/evidence_rag/api/schemas.py`) currently emits no `schema_version` field. |
| 2 | `risks` | `string \| null` | Array of `RiskItem` objects (`id`, `risk`, `severity`: `HIGH` / `MEDIUM` / `LOW`); `[]` when none | Aligns with `RiskItem` in `src/evidence_rag/api/cmo_schemas.py` (L84–88) | `RecommendationReport.risk_assessment` (`workflow_schemas.py` L65) is a `str`; `/query` (`query.py`) currently emits no `risks` field. |
| 3 | `confidence` | `number` (`0.0`–`1.0`) | `number` (`0.0`–`1.0`) or `null` (`null` on `INSUFFICIENT_EVIDENCE` / `ERROR`; `number` on `ANSWERED`) | `CMO-P1-13` acceptance criteria (`CMO_PRIORITISED_BACKLOG.csv` L10) | `RAGPipeline.query()` (`src/evidence_rag/pipeline.py` L184) currently returns `confidence=0.0` on `INSUFFICIENT_EVIDENCE` instead of `null`. |
| 4 | `observed_facts[].citation` | `quote` optional/nullable; no `char_offset` | Non-empty `quote` + `char_offset` (`{start, end, basis: "chunk" \| "document"}`) required on `ANSWERED` | `QA-014`, `CMO-P1-08`, `AT-05`, `OQ-04` | `CitationValidator.extract_citations()` (`src/evidence_rag/evidence.py` L35–41) builds `Citation` without `quote` (defaults to `None`) and without `char_offset`. |
| 5 | Conditional `if`/`then` rules | None | Draft 2020-12 `allOf` enforcing `ANSWERED`, `INSUFFICIENT_EVIDENCE`, and `ERROR` invariants | Prevents abstentions/errors from masquerading as normal answers (`CMO-P1-13`) | `POST /api/v1/query` (`src/evidence_rag/api/routes/query.py` L38–45) currently drops `status` and `limitations` from `RAGResponse`. |
