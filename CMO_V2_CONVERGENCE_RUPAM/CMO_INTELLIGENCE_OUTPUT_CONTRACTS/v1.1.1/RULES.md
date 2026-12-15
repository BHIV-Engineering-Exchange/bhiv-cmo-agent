Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 6136be3. Tests not run.

# CMO Intelligence Output Contract Rules (`v1.1.1`)

**Contract Status:** `PROPOSED` (built on `VERIFIED NON-PRODUCTION` kernel schemas and `PROPOSED` provenance schema; MDU registration `BLOCKED`, not registered).

---

## 1. Unknown, Null, and `RiskItem` Rules

1. **No Fabricated Metrics or Estimates:** Missing domains or unsupported channels (e.g., Linear TV per `DEFECT-SEMANTIC-001`) must never be estimated. Missing items go into `unknowns[]`, `recommendation` must be `null`, and `confidence` must be `null`.
2. **Confidence Rule (`CMO-P1-13`):** `confidence` is a `number` (`0.0`–`1.0`) when `status` is `ANSWERED`, and `null` when `status` is `INSUFFICIENT_EVIDENCE` or `ERROR`.
3. **Structured Risks (`RiskItem`):** `risks` is always an array of `{id, risk, severity}` (`HIGH`, `MEDIUM`, `LOW`), matching `RiskItem` in `src/evidence_rag/api/cmo_schemas.py` (L84–88). Use `[]` when there are none.
4. **Nullable Objects:** `recommendation` is `null` on `INSUFFICIENT_EVIDENCE` and `ERROR`; `error` is `null` unless `status` is `ERROR` or `INVALID_INPUT`; `freshness` may be `null` on `ERROR` or `INVALID_INPUT`.

---

## 2. Citation & `char_offset` Rules (`QA-014` / `CMO-P1-08`)

1. **Exact Quote & Offset:** When `status` is `ANSWERED`, every `observed_facts[].citation` must include a non-empty `quote` string and a `char_offset` object `{start, end, basis}` with `start >= 0`, `end > start`, and `basis` in `["chunk", "document"]`.
2. **`basis` Explanation (`PROPOSED`, pending Rhugved):** `Chunk.char_start` and `Chunk.char_end` in `src/evidence_rag/chunking.py` (L105–113) count offsets in the whole cleaned document by searching for the first 30 characters of the chunk, so document-level offsets can be approximate. The `basis` field lets Rhugved choose `"chunk"` (used in examples) or `"document"`.

---

## 3. Legacy Backward-Compatibility Fields (`Option A`, `2026-12-04`)

- The 5 legacy `KnowledgeQueryResponse` fields (`query`, `answer`, `citations`, `evidence`, `timestamp`) are **optional**, marked `"deprecated": true`, and kept solely for UI backward compatibility.
- New clients must read the canonical `v1.1.1` fields (`evidence_ids`, `observed_facts`, `retrieved_evidence`, etc.) and must not rely on the 5 deprecated fields.
- All other unapproved root properties remain forbidden (`additionalProperties: false`).

---

## 4. Conditional Rules (`if` / `then`)

1. **`ANSWERED`:** Requires non-empty `evidence_ids.document_ids` and `evidence_ids.chunk_ids`, non-empty `observed_facts` (each with non-empty `citation.quote` and `citation.char_offset`), and numeric `confidence`.
2. **`INSUFFICIENT_EVIDENCE`:** Requires empty `evidence_ids`, empty `observed_facts`, empty `retrieved_evidence`, `confidence: null`, and non-empty `unknowns`.
3. **`ERROR`:** Requires non-null `error` (`{error_code, detail}`) and `confidence: null`.


## v1.1.1 Frozen Contract Rules (MDU Review Clarifications)

- **A4 Enforcement Scope:** Status-specific `allOf` rules for `CONFLICT_DETECTED`, `INVALID_INPUT`, and `recommendation: null` (`INSUFFICIENT_EVIDENCE` / `ERROR`) are **documentation-only** in `v1.1.1`; schema-level enforcement requires a separately versioned revision after PO and MDU sign-off.
- **Citation Basis:** `"chunk"` is the **only** supported citation `basis` in `v1.1.1`.
- **Freshness Error Mapping:** Output `freshness.results[].status` values `MISSING_TIMESTAMP`, `INVALID_TIMESTAMP`, and `FUTURE_DATED` (retained in the frozen `v1.1.1` output schema) map to upstream `freshness_state: UNKNOWN` in the upstream provenance proposal, with diagnostic details preserved.
