# VAJRA Integrity Evidence Index

- **Status:** `VERIFIED LIVE` (`2026-12-17`, confirmed end-to-end by Prakash)
- **Live Evidence JSON:** `evidence_packet/rupam/vajra_live_verification_20261217.json` (`1c82fa1`)
- **Reproducible Commands:** `evidence_packet/rupam/VAJRA_REPRO_COMMANDS.md` (`eae8f92`)
- **Verified Capabilities:**
  - `POST /api/v1/permission/check` (`TRC-VJR-CMO-PERM-01`) -> `200 ALLOW` (`perm-e58db626-41510c143aa3fc22`, `24h TTL` in-memory until persistence PR merges)
  - `POST /api/vajra/evidence/record` (`TRC-VJR-CMO-ANCHOR-01`) -> `200 OK` (anchored LF SHA-256 `9e57cd7a...`) + `409 Conflict` replay
  - `GET /api/tantra/chain-integrity` -> `200 OK` (`intact: true`)
  - `POST /api/vajra/provenance/retrieval` (`TRC-VJR-CMO-PROV-01`) -> `200 OK` + `409 Conflict` replay
- **Note:** `GET /api/tantra/verify` returns `409` (`found: true, on_chain: false`) for TruthStore-only anchors — confirmed expected by Prakash.
