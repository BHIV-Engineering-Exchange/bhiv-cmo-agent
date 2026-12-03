Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ d4fc376 (code unchanged since ba11463; later commits add documents only). Tests not run.

# MDU Parakosha Schema Registration Package — `DRAFT` (`v1.1.0`)

> **DRAFT ONLY — DO NOT SUBMIT.** Formatted after `evidence_packet/hariom_v2/pending_gates/MDU_PARAKOSHA_SCHEMA_REGISTRATION_REQUEST.md`.

- **MDU Schema Registration:** `BLOCKED` / **NOT REGISTERED** (`CMO-P1-10`, `BLK-004`)
- **PO Approval Status:** **PO approval pending** (Pratik Bhuwad)
- **Governance Approval:** **NOT RECEIVED**
- **Target Authority:** **MDU Parakosha** (`https://parakosha.blackholeinfiverse.com`)
- **Contract / Dataset:** `cmo.market_intelligence.v2 (v1.1)` *(canonical name to be confirmed with Pratik)* | `ds-cmo-marketing-001`
- **Schema Status:** `PROPOSED`

---

## 1. Schema Artifacts (Draft)
- **Schema File:** `intelligence_output.v1.1.schema.json` (`$id: https://bhiv.internal/schemas/proposals/cmo.intelligence_output.v1.1.schema.json`, JSON Schema Draft 2020-12)
- **Example Payloads:** `examples/answered.json`, `examples/abstention.json`, `examples/error.json`
- **Upstream Provenance Schema Referenced:** `docs/proposals/cmo_provenance_metadata.schema.json`

---

## 2. Freshness Shape Comparison: `v1.1.0` Schema vs. MDU Request (`cmo_provenance_metadata.schema.json`)

| Aspect | `intelligence_output.v1.1.schema.json` (`freshness`) | MDU Request (`cmo_provenance_metadata.schema.json`) | Difference |
|---|---|---|---|
| **Level** | Response-level summary object (`object \| null`) | Per-document property inside each provenance record | Response-level vs. per-document |
| **Top-level Required Fields** | `sla_hours`, `policy_status`, `requires_human_review`, `results` | `sla_hours`, `sla_status`, `freshness_state` | Different field names (`policy_status` vs. `sla_status`; `results[]` vs. `freshness_state`) |
| **Status Field & Enum** | `results[].status`: `FRESH`, `STALE`, `EXEMPT_STATIC_BENCHMARK`, `MISSING_TIMESTAMP`, `INVALID_TIMESTAMP`, `FUTURE_DATED` | `freshness.freshness_state`: `FRESH`, `STALE`, `EXEMPT_STATIC_BENCHMARK`, `UNKNOWN` | `v1.1.0` follows `FreshnessStatus` in `freshness.py` (includes `MISSING_TIMESTAMP`, `INVALID_TIMESTAMP`, `FUTURE_DATED`); MDU proposal uses `UNKNOWN` |
| **Policy Status Enum** | `policy_status`: `string` (e.g., `"RATIFIED"`) | `sla_status`: `enum ["PROPOSED", "RATIFIED"]` | Field name differs (`policy_status` vs. `sla_status`) |
| **Human Review & Age** | `requires_human_review` (`bool`), `age_hours` (`number \| null`), `max_age_hours`, `timestamp_checked`, `reason` | Not present in `freshness` object | `v1.1.0` includes full `FreshnessResult` diagnostics from `src/evidence_rag/freshness.py` |

*(Differences listed without modifying either schema; alignment to be resolved before MDU submission.)*
