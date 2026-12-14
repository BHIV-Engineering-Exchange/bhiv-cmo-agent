Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 6136be3. Tests not run.

# Changelog: Contract `v1.1.0` → `v1.1.1`

**Official Name:** `cmo.intelligence_output.v1.1.1` (`PROPOSED`; MDU registration `BLOCKED`, not registered)

| # | Field / Rule Changed | `v1.1.0` | `v1.1.1` | Reason |
|---|---|---|---|---|
| 1 | `$id` & `title` | `cmo.intelligence_output.v1.1` | `cmo.intelligence_output.v1.1.1` | Official contract name locked by Pratik decision (`2026-12-04`). |
| 2 | `schema_version` | `const: "v1.1.0"` | `enum: ["v1.1.0", "v1.1.1"]` | Live `/query` samples on `origin` (`6136be3`) emit `"v1.1.0"`. Open question for Rhugved & Pratik whether the API should emit `"v1.1.1"` (`QUESTIONS.md` #1). |
| 3 | 5 Optional Deprecated Legacy Fields | Not allowed (`additionalProperties: false`) | Added optional `query`, `answer`, `citations`, `evidence`, `timestamp`, each marked `"deprecated": true` | Pratik decision (`Option A`, `2026-12-04`): keep legacy `KnowledgeQueryResponse` fields for UI backward compatibility while forbidding other additional properties. |


## Compatibility & Sunset Notes

- **Five Deprecated Legacy Fields (`2026-12-31` Sunset):** `query`, `answer`, `citations`, `evidence`, `timestamp` are retained as optional, `"deprecated": true` fields in `v1.1.1` for UI backward compatibility, with a target sunset date of **2026-12-31** (removal in a future new contract version).
- **Frozen Schema SHA-256:** `8d985ba386e2f297296833d30e7b0b6323f8a7bb7847bcf803d25f5c846ab0cc` (disk) / `9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c` (LF / MDU review at `83a4ed7`).
- **A4 & Freshness Clarification:** A4 is documentation-only in `v1.1.1`; schema-level `allOf` enforcement requires a separately versioned revision after PO and MDU sign-off. Output `freshness.results[].status` values `MISSING_TIMESTAMP`, `INVALID_TIMESTAMP`, and `FUTURE_DATED` map to upstream `freshness_state: UNKNOWN` (diagnostics preserved).
