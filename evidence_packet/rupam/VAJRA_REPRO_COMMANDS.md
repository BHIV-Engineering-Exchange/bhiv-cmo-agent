# VAJRA Live Verification — Reproducible Commands

- **Target Host:** `https://vajra.blackholeinfiverse.com`
- **Source Evidence:** `evidence_packet/rupam/vajra_live_verification_20261217.json` (captured at commit `1c82fa1`)
- **Anchored Canonical Hash (LF):** `9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c` (`cmo.intelligence_output.v1.1.1`, commit `48000fc`)
- **Auth:** Set `VAJRA_TANTRA_SECRET` in your environment (never commit or paste secrets).
- **Note for Independent Reproduction:** `TRC-VJR-CMO-ANCHOR-01` and `TRC-VJR-CMO-PROV-01` are already anchored in TruthStore and will return `409 Conflict` if reused. Replace `<NEW_TRACE_ID>` with a fresh unique trace ID (do **not** prefix with `test_probe_`).

## 1. Permission Check (`CMO_AGENT`)
```bash
curl -s -X POST "https://vajra.blackholeinfiverse.com/api/v1/permission/check" \
  -H "Authorization: Bearer $VAJRA_TANTRA_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "actor": "CMO_AGENT",
    "action": "POST /publish",
    "resource": "campaign",
    "trace_id": "TRC-VJR-CMO-PERM-01"
  }'
```
Expected: `HTTP 200` (`allowed: true`, `state: "GRANT"`).

## 2. Evidence Anchoring & Duplicate Replay (`POST /api/vajra/evidence/record`)
Run twice with the same `<NEW_TRACE_ID>` (e.g., `TRC-VJR-SAM-ANCHOR-01`):
```bash
curl -i -X POST "https://vajra.blackholeinfiverse.com/api/vajra/evidence/record" \
  -H "Authorization: Bearer $VAJRA_TANTRA_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "trace_id": "<NEW_TRACE_ID>",
    "actor": "CMO_AGENT",
    "contract_id": "cmo.intelligence_output.v1.1.1",
    "canonical_id": "BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001",
    "digest": "sha256:9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c",
    "commit": "48000fc"
  }'
```
Expected: First call `HTTP 200` (`stored: true`); second call `HTTP 409` (`duplicate: true`).

## 3. TruthStore Verification & Chain Integrity
```bash
# Verify record presence (returns HTTP 409 with found:true, on_chain:false for TruthStore-only anchors)
curl -i "https://vajra.blackholeinfiverse.com/api/tantra/verify?trace_id=TRC-VJR-CMO-ANCHOR-01" \
  -H "Authorization: Bearer $VAJRA_TANTRA_SECRET"

# Verify TruthStore chain integrity (tamper detection)
curl -i "https://vajra.blackholeinfiverse.com/api/tantra/chain-integrity" \
  -H "Authorization: Bearer $VAJRA_TANTRA_SECRET"
```
Expected on `/api/tantra/chain-integrity`: `HTTP 200` (`intact: true`).

## 4. Provenance Retrieval & Duplicate Replay (`POST /api/vajra/provenance/retrieval`)
Run twice with the same `<NEW_PROV_TRACE_ID>` (e.g., `TRC-VJR-SAM-PROV-01`):
```bash
curl -i -X POST "https://vajra.blackholeinfiverse.com/api/vajra/provenance/retrieval" \
  -H "Authorization: Bearer $VAJRA_TANTRA_SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "trace_id": "<NEW_PROV_TRACE_ID>",
    "actor_id": "CMO_AGENT",
    "capability_id": "cap-cmo-marketing-intelligence",
    "dataset_id": "ds-cmo-marketing-001",
    "content_digest": "sha256:9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c"
  }'
```
Expected: First call `HTTP 200`; second call `HTTP 409` (`duplicate: true`).
