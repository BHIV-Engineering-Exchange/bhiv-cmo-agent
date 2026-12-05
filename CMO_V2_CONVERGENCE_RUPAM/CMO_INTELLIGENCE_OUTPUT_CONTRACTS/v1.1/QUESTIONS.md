Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ d4fc376 (code unchanged since ba11463; later commits add documents only). Tests not run.

# Open Questions for `v1.1.0` (`UNKNOWN` / Pending Convergence)

1. **`char_offset` Basis (`Rhugved` — `OQ-04` / `CMO-P1-08`):** Should runtime `POST /api/v1/query` and `evidence.py` compute `char_offset` with `basis: "chunk"` (exact offset inside `retrieved_evidence[].text`) or `basis: "document"` (offset inside `cleaned_text` from `chunking.py`)? Status: `PROPOSED` / `UNKNOWN`.
2. **Canonical Contract Name (`Pratik`):** `CMO_V2_CONVERGENCE_PO/CMO_PRIORITISED_BACKLOG.csv` calls this contract `cmo.market_intelligence.v2 (v1.1)`, while the schema `$id` uses `cmo.intelligence_output.v1.1`. Which canonical name should be locked? Status: `UNKNOWN`.
3. **Who Submits the `v1.1` Addition to MDU (`Pratik / Hariom`):** `MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md` was submitted by Hariom Upadhyay for `cmo_provenance_metadata.schema.json`. Who owns submitting the `v1.1.0` output contract addition under `CMO-P1-10`? Status: `UNKNOWN`.
4. **Freshness Shape Mismatch (`Pratik / Hariom / MDU`):** `intelligence_output.v1.1.schema.json` mirrors `FreshnessValidator` / `FreshnessResult` (`src/evidence_rag/freshness.py`), whereas `docs/proposals/cmo_provenance_metadata.schema.json` uses `{sla_hours, sla_status, freshness_state}`. Should both coexist (response-level vs. per-document) or be aligned before MDU registration? Status: `UNKNOWN`.
