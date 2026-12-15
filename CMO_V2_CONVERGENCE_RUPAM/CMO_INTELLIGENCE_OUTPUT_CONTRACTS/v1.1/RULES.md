Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ d4fc376 (code unchanged since ba11463; later commits add documents only). Tests not run.

# CMO Intelligence Output Contract Rules (`v1.1.0`)

**Contract Status:** `PROPOSED` (built on `VERIFIED NON-PRODUCTION` kernel schemas and `PROPOSED` provenance schema; MDU registration `BLOCKED`).

---

## 1. Unknown and Null Rules

1. **No Fabricated Metrics or Estimates:** Missing domains or unsupported channels (e.g., Linear TV per `DEFECT-SEMANTIC-001`) must never be estimated. Missing items go into `unknowns[]`, `recommendation` must be `null`, and `confidence` must be `null`.
2. **Confidence Rule (`CMO-P1-13`):**
   - `confidence` **must be a number** (`0.0`–`1.0`) when `status` is `ANSWERED`.
   - `confidence` **must be `null`** when `status` is `INSUFFICIENT_EVIDENCE` or `ERROR`.
3. **Structured Risks (`RiskItem`):** `risks` is always an array of `{id, risk, severity}` (`HIGH`, `MEDIUM`, `LOW`), matching `RiskItem` in `src/evidence_rag/api/cmo_schemas.py` (L84–88). Use `[]` when there are no risks.
4. **Nullable Objects:** `recommendation` is `null` on `INSUFFICIENT_EVIDENCE` and `ERROR`; `error` is `null` unless `status` is `ERROR` or `INVALID_INPUT`; `freshness` may be `null` on `ERROR` or `INVALID_INPUT`.

---

## 2. Citation & `char_offset` Rules (`QA-014` / `CMO-P1-08`)

1. **Exact Quote & Offset:** When `status` is `ANSWERED`, every `observed_facts[].citation` must include a non-empty `quote` string and a `char_offset` object `{start, end, basis}` with `start >= 0`, `end > start`, and `basis` in `["chunk", "document"]`.
2. **Why `basis` Exists (`PROPOSED`, pending Rhugved):**
   - In `src/evidence_rag/chunking.py` (lines 105–113), `Chunk.char_start` and `Chunk.char_end` count character offsets in the **whole cleaned document** (`cleaned_text`), and `char_start` is found by searching for the first 30 characters of the chunk (`cleaned_text.find(chunk_text[:30], search_cursor)`), so document-level offsets can be approximate.
   - Adding `basis: "chunk" | "document"` lets Rhugved choose whether runtime citations report offsets relative to `retrieved_evidence[].text` (`"chunk"`, used in `v1.1` examples) or relative to the cleaned document (`"document"`). This decision is `PROPOSED`, pending Rhugved (`OQ-04`).

---

## 3. Abstention & Conditional Rules (`if` / `then`)

1. **`ANSWERED`:** Requires `evidence_ids.document_ids` (non-empty), `evidence_ids.chunk_ids` (non-empty), `observed_facts` (non-empty, each with non-empty `citation.quote` and `citation.char_offset`), and numeric `confidence`.
2. **`INSUFFICIENT_EVIDENCE`:** Requires empty `evidence_ids` (`document_ids: []`, `chunk_ids: []`), empty `observed_facts` (`[]`), empty `retrieved_evidence` (`[]`), `confidence: null`, and non-empty `unknowns` (`minItems: 1`).
3. **`ERROR`:** Requires non-null `error` (`{error_code, detail}`) and `confidence: null`.

---

## 4. Field Mapping to Existing Code

| Contract Field (`v1.1.0`) | Existing Code Field / Source | File Path |
|---|---|---|
| `schema_version` | `"v1.1.0"` | *Not yet in `src/evidence_rag/` (`PROPOSED`)* |
| `trace_id` | `WorkflowRecord.trace_id` / `KnowledgeQueryResponse.trace_id` | `src/evidence_rag/workflow_schemas.py` (L88), `src/evidence_rag/api/schemas.py` (L38) |
| `status` | `ResponseStatus` / `WorkflowStatus` | `src/evidence_rag/schemas.py` (L7–14), `src/evidence_rag/workflow_schemas.py` (L10–20) |
| `evidence_ids` | `RAGResponse.source_document_ids`, `RAGResponse.source_chunk_ids` | `src/evidence_rag/schemas.py` (L92–93) |
| `observed_facts` | `RecommendationReport.verified_facts` (`VerifiedFact` + `Citation.quote` + `char_offset`) | `src/evidence_rag/workflow_schemas.py` (L38–52), `src/evidence_rag/schemas.py` (L61–67) |
| `retrieved_evidence` | `RAGResponse.evidence` / `KnowledgeQueryResponse.evidence` | `src/evidence_rag/schemas.py` (L91), `src/evidence_rag/api/schemas.py` (L37) |
| `provenance` | `DocumentMetadata` / `Document.content_hash` + `cmo_provenance_metadata.schema.json` | `src/evidence_rag/schemas.py` (L17–37), `docs/proposals/cmo_provenance_metadata.schema.json` |
| `freshness` | `FreshnessValidator.evaluate_manifest()` / `FreshnessResult` | `src/evidence_rag/freshness.py` (L18–36), `src/evidence_rag/workflow.py` (L230) |
| `confidence` | `RAGResponse.confidence` / `KnowledgeQueryResponse.confidence` *(nullable in v1.1)* | `src/evidence_rag/schemas.py` (L95), `src/evidence_rag/api/schemas.py` (L35) |
| `inference`, `assumptions`, `unknowns` | `RecommendationReport.inferences`, `assumptions`, `unknowns` | `src/evidence_rag/workflow_schemas.py` (L53–64) |
| `risks` | `List[RiskItem]` (`id`, `risk`, `severity`) | `src/evidence_rag/api/cmo_schemas.py` (L84–88) |
| `recommendation` | `RecommendationReport.summary`, `recommended_action` | `src/evidence_rag/workflow_schemas.py` (L48, L66–69) |
| `limitations` | `RAGResponse.limitations` | `src/evidence_rag/schemas.py` (L96) |
| `error` | `ErrorResponse` (`error_code`, `detail`) | `src/evidence_rag/api/schemas.py` (L70–74) |
