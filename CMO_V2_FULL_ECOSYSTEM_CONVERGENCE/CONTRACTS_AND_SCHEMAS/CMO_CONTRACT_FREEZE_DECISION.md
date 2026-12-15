Produced: 2026-12-07 Day 1 convergence. Status: PROPOSED. MDU registration: BLOCKED (CMO-P1-10).

# CMO Contract Freeze Decision

## 1. Selected contract
- **Name:** `cmo.intelligence_output.v1.1.1` (Source: `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`)
- **Schema file:** `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`
- **Selected by:** Pratik Bhuwad (Product Owner), 2026-12-07 (Source: PO confirmation, 2026-12-07)
- **Validation evidence:** `validate_examples_v1_1_1.py` 3/3 passed; `validate_phase1_samples_v1_1_1.py` 3/3 `/query` samples passed, 1 dashboard trace `SHAPE UNCLEAR` (Source: `validation_output_v1_1_1.txt`, `validation_output_phase4_v1_1_1.txt`, 2026-12-07).
- **Status:** `PROPOSED`. MDU registration `BLOCKED` (`CMO-P1-10`, `BLK-004`) (Source: 2026-12-07 convergence status).

## 2. Version history
| Version | Summary | Source |
| --- | --- | --- |
| `v1.0.0` | 17 fields, `risks` string or null, `confidence` non-null, no `char_offset`. | `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.0.0/` |
| `v1.1.0` | `risks` as `RiskItem` list, `confidence` number or null, citation `quote` and `char_offset`, conditional rules. Failed real `/query` samples because 5 legacy fields present and `additionalProperties` was `false`. | `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1/` |
| `v1.1.1` | Adds 5 legacy fields (`query`, `answer`, `citations`, `evidence`, `timestamp`) as optional and deprecated. `schema_version` accepts enum `["v1.1.0","v1.1.1"]` during transition. | `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json` |

## 3. Pratik's confirmed decisions (2026-12-07)
- **`schema_version`:** Rhugved to change `/query` to emit `"v1.1.1"`. Schema accepts both `["v1.1.0","v1.1.1"]` during transition (Source: Pratik Bhuwad decision, 2026-12-07; `intelligence_output.v1.1.1.schema.json`).
- **Runtime validation:** `/query` must validate every response against `v1.1.1` at runtime. On failure return structured error with `confidence` `null` (`POD-06`). Implementation: Rhugved (Source: Pratik Bhuwad decision, 2026-12-07).
- **Deprecation date:** 5 legacy fields stay through Phase 1 (7-9 Dec 2026). Removed Phase 2 (target 31 Dec 2026) (Source: Pratik Bhuwad decision, 2026-12-07).
- **Pass/fail thresholds (`POD-12`):** Abstention Accuracy 100%, Mean Recall@4 >= 90%, Citation Structural Validity 100%, Domain Isolation (`ISO-02`) 100% (Source: Pratik Bhuwad decision, 2026-12-07).
- **MDU submitters:** Hariom Upadhyay and Pratik Bhuwad (`CMO-P1-10`) (Source: Pratik Bhuwad decision, 2026-12-07).

## 4. Migration notes
- **`v1.0.0` to `v1.1.0`:** `risks` becomes a list, `confidence` nullable, richer citations (Source: `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/`).
- **`v1.1.0` to `v1.1.1`:** 5 legacy fields (`query`, `answer`, `citations`, `evidence`, `timestamp`) return as optional and deprecated. No breaking change (Source: `CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json`).
- **`v1.1.1` to next:** Remove 5 legacy fields (target Phase 2, 31 Dec 2026) (Source: Pratik Bhuwad decision, 2026-12-07).

## 5. Open items
- **Rhugved:** Change emitted `schema_version` to `v1.1.1` in `/query` (4 hardcoded places in `src/evidence_rag/api/schemas.py` and `src/evidence_rag/api/routes/query.py`) (Source: `src/evidence_rag/api/schemas.py`, `src/evidence_rag/api/routes/query.py`). Update: done in `09ace26` (`PO-DEF-01`). Runtime validation (`POD-06`) remains open.
- **Rhugved:** Add runtime `v1.1.1` validation to `/query` (`POD-06`) (Source: Pratik Bhuwad decision, 2026-12-07; `src/evidence_rag/api/routes/query.py`).
- **Hariom and Pratik:** Submit `v1.1.1` to MDU (`CMO-P1-10`, `BLK-004`) (Source: Pratik Bhuwad decision, 2026-12-07).
- **Rhugved:** Confirm `git rev-parse HEAD` and `git remote -v` from benchmark run folder (`GAP-22`) (Source: 2026-12-07 audit).
- **Rhugved:** Add `--queries` / `--output` flags to benchmark script (Source: 2026-12-07 audit).

## 6. What this document does NOT claim
- MDU registration is not complete (`BLOCKED`).
- Tests were not run in production: Rupam's clean-venv runs (`VERIFIED NON-PRODUCTION`, Python 3.11.9) showed `228 passed, 1 failed` at `42ba949` (`229/229` with `NO_PROXY`) and `218 passed, 1 failed` at `1961bb5` (same proxy issue).
- The API does not yet emit `v1.1.1` (`src/evidence_rag/api/schemas.py` and `src/evidence_rag/api/routes/query.py` still emit `"v1.1.0"`).
- This is not a deployment record.
