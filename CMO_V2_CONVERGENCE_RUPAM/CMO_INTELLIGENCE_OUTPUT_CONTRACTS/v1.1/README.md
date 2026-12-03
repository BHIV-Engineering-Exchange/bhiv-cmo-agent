Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ d4fc376 (code unchanged since ba11463; later commits add documents only). Tests not run.

# CMO Intelligence Output Contract (`v1.1.0`)

| Field | Value |
|---|---|
| **Schema Version** | `v1.1.0` |
| **Backlog Name** | `cmo.market_intelligence.v2 (v1.1)` *(in `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv`; canonical name to be confirmed with Pratik)* |
| **Implementation Status** | `PROPOSED` |
| **MDU Registration Status** | `BLOCKED` / **NOT REGISTERED** (`CMO-P1-10`, `BLK-004`) |

---

## Overview

Contract `v1.1.0` updates `v1.0.0` to satisfy Phase 1 backlog items `CMO-P1-08` (`QA-014` non-null citation `quote` and `char_offset`) and `CMO-P1-13` (`status`, `limitations`, and `confidence: null` on abstention/error), and aligns `risks` with `RiskItem` in `src/evidence_rag/api/cmo_schemas.py`.

## Files in `v1.1\`

- [intelligence_output.v1.1.schema.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/intelligence_output.v1.1.schema.json) — JSON Schema Draft 2020-12 with conditional `if`/`then` rules.
- [CHANGELOG_v1.0.0_to_v1.1.0.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/CHANGELOG_v1.0.0_to_v1.1.0.md) — Summary of all 5 changes and their impact on existing code.
- [RULES.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/RULES.md) — Null/abstention rules, `char_offset` basis explanation, and field mapping.
- [GAP_VS_CURRENT_API.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/GAP_VS_CURRENT_API.md) — Gaps between `v1.1.0` and `KnowledgeQueryResponse` / `evidence.py` / `pipeline.py`.
- [MDU_REGISTRATION_PACKAGE.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/MDU_REGISTRATION_PACKAGE.md) — `DRAFT` registration package and freshness schema comparison.
- [QUESTIONS.md](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/QUESTIONS.md) — Open convergence items (`char_offset` basis, canonical name, MDU submitter, freshness mismatch).
- [validate_examples_v1_1.py](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/validate_examples_v1_1.py) — Draft 2020-12 schema and invariant validator.
- `examples/`:
  - [answered.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/examples/answered.json)
  - [abstention.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/examples/abstention.json)
  - [error.json](file:///c:/Users/rupam/OneDrive/Desktop/BHIV%20CMO%20Agent/cmo_intelligence/work/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/examples/error.json)
