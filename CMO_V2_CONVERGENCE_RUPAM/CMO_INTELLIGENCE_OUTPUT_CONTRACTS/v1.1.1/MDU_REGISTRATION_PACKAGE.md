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
