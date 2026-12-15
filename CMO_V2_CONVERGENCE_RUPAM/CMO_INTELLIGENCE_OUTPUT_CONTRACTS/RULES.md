Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 636a7bb, no code or data changes. Tests not run.

# CMO Intelligence Output Contract Rules (`v1.0.0`)

**Contract Status:** `PROPOSED` (built on existing `VERIFIED NON-PRODUCTION` kernel schemas and `PROPOSED` provenance schema).

---

## 1. Unknown and Null Rules

1. **No Fabricated Metrics or Estimates:** When a channel, domain, or metric is absent from the verified corpus (e.g., Linear TV benchmarks per `DEFECT-SEMANTIC-001`), numeric projections must not be guessed. Missing items must be listed explicitly in `unknowns[]` and `recommendation` must be `null`.
2. **Nullable Fields:**
   - `recommendation` **must be `null`** when `status` is `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, or `ERROR`.
   - `risks` **must be `null`** when `status` is `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, or `ERROR`.
   - `freshness` may be `null` only when `status` is `ERROR` or `INVALID_INPUT` (before corpus inspection).
   - `error` **must be `null`** when `status` is `ANSWERED`, `INSUFFICIENT_EVIDENCE`, or `CONFLICT_DETECTED`, and **must be non-null** (`{error_code, detail}`) when `status` is `ERROR` or `INVALID_INPUT`.
3. **Stale / Missing-Timestamp Propagation:** If `freshness.requires_human_review` is `true`, stale or non-fresh `document_id`s must be surfaced in `unknowns[]` (mirroring `src/evidence_rag/workflow.py` lines 364–366).

---

## 2. Abstention Rules

1. **Sufficiency Floor:** If `Retriever.assess_evidence_sufficiency()` (`src/evidence_rag/retrieval.py` line 181) returns `False` (top similarity < `0.20` or < 28% key term coverage) or `retrieved_evidence` is empty, `status` **must** be `INSUFFICIENT_EVIDENCE`.
2. **Unsupported Channel Guard (`DEFECT-SEMANTIC-001`):** Any query or proposal requesting performance projections for an unverified channel (e.g., Linear TV in `src/evidence_rag/workflow.py` lines 265–291 and `src/evidence_rag/generation.py` lines 74–75) **must** abstain with `status: "INSUFFICIENT_EVIDENCE"`, `recommendation: null`, `confidence: 0.0`, and explicit gap entries in `unknowns[]`.
3. **Conflict Handling:** When `ConflictDetector` (`src/evidence_rag/conflict_detection.py`) flags contradictory documents (e.g., `DOC-009`/`DOC-020`, `DOC-024`/`DOC-025`, `DOC-MKT-002`/`DOC-MKT-004`), `status` **must** be `CONFLICT_DETECTED` and the contradiction must be surfaced without silently picking one side.

---

## 3. Validation Rules

1. **Citation Integrity:** Every item in `observed_facts[]` must reference a `source_document_id` and `source_chunk_id` present in `retrieved_evidence[]` with `citation.is_valid == true` (enforced by `CitationValidator` in `src/evidence_rag/evidence.py`).
2. **Evidence ID Consistency:** Every `source_document_id` in `observed_facts[]` must appear in `evidence_ids.document_ids[]`, and every `source_chunk_id` must appear in `evidence_ids.chunk_ids[]`.
3. **Traceability:** `trace_id` is mandatory on every response, including `INSUFFICIENT_EVIDENCE`, `INVALID_INPUT`, and `ERROR`.
4. **Zero-Autonomy Boundary:** `recommendation` is advisory only; this contract confers zero permission to publish campaigns, mutate `ARTHA` ledgers, or trigger `Workflow Executor`.

---

## 4. Field-by-Field Mapping to Existing Code

| Contract Field (`v1.0.0`) | Existing Code Field / Source | File Path |
|---|---|---|
| `schema_version` | New contract metadata field (`"v1.0.0"`) | *Not yet in `src/evidence_rag/` (`PROPOSED`)* |
| `trace_id` | `WorkflowRecord.trace_id` / `KnowledgeQueryResponse.trace_id` | `src/evidence_rag/workflow_schemas.py` (L88), `src/evidence_rag/api/schemas.py` (L38) |
| `status` | `ResponseStatus` / `WorkflowStatus` (`ERROR` maps `INDEX_UNAVAILABLE`, `GENERATION_UNAVAILABLE`, `GENERATION_FAILED`) | `src/evidence_rag/schemas.py` (L7–14), `src/evidence_rag/workflow_schemas.py` (L10–20) |
| `evidence_ids` | `RAGResponse.source_document_ids`, `RAGResponse.source_chunk_ids` | `src/evidence_rag/schemas.py` (L92–93) |
| `observed_facts` | `RecommendationReport.verified_facts` (`List[VerifiedFact]`) | `src/evidence_rag/workflow_schemas.py` (L38–52) |
| `retrieved_evidence` | `RAGResponse.evidence`, `KnowledgeQueryResponse.evidence`, `WorkflowRecord.evidence_set` | `src/evidence_rag/schemas.py` (L91), `src/evidence_rag/api/schemas.py` (L37), `src/evidence_rag/workflow_schemas.py` (L90) |
| `provenance` | `DocumentMetadata` / `Document.content_hash` + `cmo_provenance_metadata.schema.json` | `src/evidence_rag/schemas.py` (L17–37), `docs/proposals/cmo_provenance_metadata.schema.json` |
| `freshness` | `FreshnessValidator.evaluate_manifest()` / `FreshnessResult` | `src/evidence_rag/freshness.py` (L18–36), `src/evidence_rag/workflow.py` (L230) |
| `confidence` | `RAGResponse.confidence` / `KnowledgeQueryResponse.confidence` | `src/evidence_rag/schemas.py` (L95), `src/evidence_rag/api/schemas.py` (L35) |
| `inference` | `RecommendationReport.inferences` | `src/evidence_rag/workflow_schemas.py` (L53–56) |
| `assumptions` | `RecommendationReport.assumptions` | `src/evidence_rag/workflow_schemas.py` (L57–60) |
| `unknowns` | `RecommendationReport.unknowns` | `src/evidence_rag/workflow_schemas.py` (L61–64) |
| `risks` | `RecommendationReport.risk_assessment` | `src/evidence_rag/workflow_schemas.py` (L65) |
| `recommendation` | `RecommendationReport.summary`, `RecommendationReport.recommended_action` | `src/evidence_rag/workflow_schemas.py` (L48, L66–69) |
| `limitations` | `RAGResponse.limitations` | `src/evidence_rag/schemas.py` (L96) |
| `error` | `ErrorResponse` (`error_code`, `detail`) | `src/evidence_rag/api/schemas.py` (L70–74) |

