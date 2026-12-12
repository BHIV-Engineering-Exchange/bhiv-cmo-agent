Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 6136be3. Tests not run.

# MDU Parakosha Schema Registration Package — `DRAFT` (`v1.1.1`)

> **DRAFT ONLY — DO NOT SUBMIT.** Formatted after `evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md`.

- **MDU Schema Registration:** `BLOCKED` (**NOT REGISTERED** — `CMO-P1-10`, `BLK-004`)
- **PO Approval Status:** **PO approval pending** (Pratik Bhuwad)
- **Governance Approval:** **NOT RECEIVED**
- **Target Authority:** **MDU Parakosha** (`https://parakosha.blackholeinfiverse.com`)
- **Contract / Dataset:** `cmo.intelligence_output.v1.1.1` | `ds-cmo-marketing-001`
- **Submitters:** `Hariom Upadhyay` and `Pratik` (`CMO-P1-10`)
- **Schema Status:** `PROPOSED`

---

## 1. Schema Artifacts (Draft)
- **Schema File:** `intelligence_output.v1.1.1.schema.json` (`$id: cmo.intelligence_output.v1.1.1`, JSON Schema Draft 2020-12)
- **Example Payloads:** `examples/answered.json`, `examples/abstention.json`, `examples/error.json`
- **Upstream Provenance Schema Referenced:** `docs/proposals/cmo_provenance_metadata.schema.json`

---

## 2. Freshness Shape Comparison: `v1.1.1` Schema vs. MDU Request (`cmo_provenance_metadata.schema.json`)

| Aspect | `intelligence_output.v1.1.1.schema.json` (`freshness`) | MDU Request (`cmo_provenance_metadata.schema.json`) | Difference |
|---|---|---|---|
| **Level** | Response-level summary object (`object \| null`) | Per-document property inside each provenance record | Response-level vs. per-document |
| **Top-level Required Fields** | `sla_hours`, `policy_status`, `requires_human_review`, `results` | `sla_hours`, `sla_status`, `freshness_state` | Different field names (`policy_status` vs. `sla_status`; `results[]` vs. `freshness_state`) |
| **Status Field & Enum** | `results[].status`: `FRESH`, `STALE`, `EXEMPT_STATIC_BENCHMARK`, `MISSING_TIMESTAMP`, `INVALID_TIMESTAMP`, `FUTURE_DATED` | `freshness.freshness_state`: `FRESH`, `STALE`, `EXEMPT_STATIC_BENCHMARK`, `UNKNOWN` | `v1.1.1` follows `FreshnessStatus` in `freshness.py`; MDU proposal uses `UNKNOWN` |
| **Policy Status Enum** | `policy_status`: `string` | `sla_status`: `enum ["PROPOSED", "RATIFIED"]` | Field name differs |
| **Human Review & Age** | `requires_human_review`, `age_hours`, `max_age_hours`, `timestamp_checked`, `reason` | Not present in `freshness` object | `v1.1.1` includes full `FreshnessResult` diagnostics from `src/evidence_rag/freshness.py` |


---

## MDU Review Clarifications (v1.1.1 Frozen Contract)

- **Frozen Schema SHA-256:**
  - Disk (CRLF): `8d985ba386e2f297296833d30e7b0b6323f8a7bb7847bcf803d25f5c846ab0cc`
  - LF / MDU Review (`83a4ed7`): `9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c`
- **A4 (Documentation-Only in v1.1.1):** Status-specific `allOf` enforcement (`CONFLICT_DETECTED`, `INVALID_INPUT`, and `recommendation: null` on `INSUFFICIENT_EVIDENCE`/`ERROR`) is **documentation-only** in `v1.1.1`. Schema-level enforcement requires a separately versioned revision after PO and MDU sign-off.
- **Citation Basis:** `"chunk"` is the **only** supported citation `basis` in `v1.1.1`.
- **Provenance & Freshness Mapping:** Upstream timestamp error states `MISSING_TIMESTAMP`, `INVALID_TIMESTAMP`, and `FUTURE_DATED` map to `UNKNOWN` in the output `freshness` status, with diagnostic details (`reason`, `timestamp_checked`, `requires_human_review`) preserved.
- **Role of `ds-cmo-marketing-001` & `cmo.market_intelligence.v2`:** `ds-cmo-marketing-001` identifies the source corpus/dataset; `cmo.market_intelligence.v2` is informational lineage only (not a runtime dependency).
- **Trace Correlation:** CMO `trace_id` is passed as a separate correlation reference rather than replacing MDU `X-Trace-Id`.
