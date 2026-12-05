Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 6136be3. Tests not run.

# Changelog: Contract `v1.1.0` → `v1.1.1`

**Official Name:** `cmo.intelligence_output.v1.1.1` (`PROPOSED`; MDU registration `BLOCKED`, not registered)

| # | Field / Rule Changed | `v1.1.0` | `v1.1.1` | Reason |
|---|---|---|---|---|
| 1 | `$id` & `title` | `cmo.intelligence_output.v1.1` | `cmo.intelligence_output.v1.1.1` | Official contract name locked by Pratik decision (`2026-12-04`). |
| 2 | `schema_version` | `const: "v1.1.0"` | `enum: ["v1.1.0", "v1.1.1"]` | Live `/query` samples on `origin` (`6136be3`) emit `"v1.1.0"`. Open question for Rhugved & Pratik whether the API should emit `"v1.1.1"` (`QUESTIONS.md` #1). |
| 3 | 5 Optional Deprecated Legacy Fields | Not allowed (`additionalProperties: false`) | Added optional `query`, `answer`, `citations`, `evidence`, `timestamp`, each marked `"deprecated": true` | Pratik decision (`Option A`, `2026-12-04`): keep legacy `KnowledgeQueryResponse` fields for UI backward compatibility while forbidding other additional properties. |
