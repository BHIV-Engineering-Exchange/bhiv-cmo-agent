Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 6136be3. Tests not run.

# CMO Intelligence Output Contract (`v1.1.1`)

| Field | Value |
|---|---|
| **Official Contract Name** | `cmo.intelligence_output.v1.1.1` *(Pratik decision, Option A, `2026-12-04`)* |
| **Schema Version** | `v1.1.1` (`enum: ["v1.1.0", "v1.1.1"]` for `/query` compatibility) |
| **Implementation Status** | `PROPOSED` |
| **MDU Registration Status** | `BLOCKED`, not registered (`CMO-P1-10`, `BLK-004`) |

---

## Overview

`cmo.intelligence_output.v1.1.1` extends `v1.1.0` by adding the 5 legacy `KnowledgeQueryResponse` top-level fields (`query`, `answer`, `citations`, `evidence`, `timestamp`) as **optional** and **deprecated** properties (`Pratik decision, Option A, 2026-12-04`), while keeping `additionalProperties: false` for all other fields.

## Files in `v1.1.1\`

- [intelligence_output.v1.1.1.schema.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json) — JSON Schema Draft 2020-12.
- [CHANGELOG_v1.1.0_to_v1.1.1.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/CHANGELOG_v1.1.0_to_v1.1.1.md) — Summary of `v1.1.0` → `v1.1.1` changes.
- [RULES.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/RULES.md) — Null, abstention, citation, and deprecated-field rules.
- [MDU_REGISTRATION_PACKAGE.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/MDU_REGISTRATION_PACKAGE.md) — `DRAFT` registration package (`BLOCKED`, not registered).
- [QUESTIONS.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/QUESTIONS.md) — Open convergence items (`schema_version`, `char_offset` basis, freshness shape).
- [validate_examples_v1_1_1.py](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/validate_examples_v1_1_1.py) — Draft 2020-12 schema and invariant validator.
- `examples/`:
  - [answered.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/examples/answered.json) *(includes the 5 optional deprecated legacy fields)*
  - [abstention.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/examples/abstention.json)
  - [error.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/examples/error.json)

---

## Sample Values Notice (`SAMPLE`)

All illustrative values in `examples/answered.json`, `examples/abstention.json`, and `examples/error.json` — specifically the 5 deprecated legacy fields (`query`, `answer`, `citations`, `evidence`, `timestamp`), `trace_id`, `confidence`, `score`, `rank`, and `raw_similarity` — are **SAMPLE** values for schema testing only. They do not represent actual production data or confirmed real-world benchmark outputs.
