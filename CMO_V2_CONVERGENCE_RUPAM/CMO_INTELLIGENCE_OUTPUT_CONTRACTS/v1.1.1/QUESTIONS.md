Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 6136be3. Tests not run.

# Open Questions for `v1.1.1` (`UNKNOWN` / Pending Convergence)

1. **`schema_version` Emitted by `/query` (`Rhugved / Pratik`):** The 3 `/query` samples on `origin/feat/cmo-v2-convergence-po` (`6136be3`) emit `"schema_version": "v1.1.0"`. Should the API be updated to emit `"v1.1.1"` once `cmo.intelligence_output.v1.1.1` is accepted? (`v1.1.1` schema currently allows `["v1.1.0", "v1.1.1"]`.) Status: `UNKNOWN`.
2. **`char_offset` Basis (`Rhugved` — `OQ-04` / `CMO-P1-08`):** Confirm `basis: "chunk"` vs. `basis: "document"` in `evidence.py` / `POST /api/v1/query`. Status: `PROPOSED`.
3. **Freshness Shape Mismatch (`Pratik / Hariom / MDU`):** `cmo.intelligence_output.v1.1.1` mirrors `FreshnessValidator` / `FreshnessResult` (`src/evidence_rag/freshness.py`), whereas `docs/proposals/cmo_provenance_metadata.schema.json` uses per-document `{sla_hours, sla_status, freshness_state}`. Align before MDU submission? Status: `UNKNOWN`.
