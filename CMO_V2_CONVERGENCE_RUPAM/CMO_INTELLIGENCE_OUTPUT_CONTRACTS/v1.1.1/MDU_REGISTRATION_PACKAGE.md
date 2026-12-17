Baseline audited: feat/cmo-v2-convergence-po @ 73b14c7 (MDU technical review CLOSED at 9aeea5a; frozen-hash & example validation tests passing).

# MDU Parakosha Schema Registration Package — `v1.1.1` (`BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001`)

> **REGISTERED IN MDU (`DRAFT`).** Registered on `2026-12-17 14:44 IST`; MDU technical review CLOSED (`9aeea5a`); PO sign-off GRANTED (Pratik Bhuwad).

- **MDU Schema Registration:** `REGISTERED` (`CMO-P1-10` — `2026-12-17 14:44 IST`)
- **Canonical ID:** `BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001`
- **Registry ID:** `fe54b84c-7204-44c3-b264-f0daa065ee0f`
- **Registered Status:** `DRAFT`
- **Registered Commit:** `48000fc`
- **Committed Schema SHA-256 (LF):** `9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c`
- **PO Approval Status:** **GRANTED** (Pratik Bhuwad, 2026-12-14)
- **Governance Approval:** **PENDING** (GC SHAKTI)
- **Sir's Pre-Registration Clearance:** **GRANTED** (2026-12-17)
- **Target Authority:** **MDU Parakosha** (`https://parakosha.blackholeinfiverse.com`)
- **Contract / Dataset:** `cmo.intelligence_output.v1.1.1` | `ds-cmo-marketing-001`
- **Submitters:** `Hariom Upadhyay` and `Pratik` (`CMO-P1-10`)
- **Schema Status:** `DRAFT` (Registered)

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
- **Provenance & Freshness Mapping (Output → Upstream):**
  - **Freshness Status Direction:** The frozen `v1.1.1` output schema retains `MISSING_TIMESTAMP`, `INVALID_TIMESTAMP`, and `FUTURE_DATED` in `freshness.results[].status` (it has no `UNKNOWN` enum). When mapping **from output to the upstream provenance schema**, those three states map to upstream `freshness_state: UNKNOWN`, with diagnostic details (`reason`, `timestamp_checked`, `requires_human_review`) preserved.
  - **13-Field Upstream Provenance vs. 8-Field Response Provenance:**
    - **Omitted in response (4 upstream fields):** `approved_purpose`, `retrieval_timestamp`, `effective_timestamp`, `quality_status` are intentionally omitted from the 8-field response `provenance` object (handled at ingestion/upstream).
    - **Type differences:** `rights` and `access_classification` are constrained **enums** upstream, and **free strings** in the `v1.1.1` response.
    - **Nullability:** `provenance_ref` is **required** upstream and **nullable** in the `v1.1.1` response.
    - **Policy/SLA alignment:** `policy_status` (response) corresponds to `sla_status` (upstream).
- **Role of `ds-cmo-marketing-001` & `cmo.market_intelligence.v2`:** `ds-cmo-marketing-001` identifies the source corpus/dataset; `cmo.market_intelligence.v2` is informational lineage only (not a runtime dependency).
- **Trace Correlation:** CMO `trace_id` travels in the `/query` JSON response body (`trace_id` field, format `TRC-...`)—`/query` does **not** set an `X-Trace-Id` HTTP response header. It is kept as a separate correlation reference alongside MDU's 32-character hexadecimal `X-Trace-Id` request header.
