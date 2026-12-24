# Ecosystem Integration Matrix (Status Vocabulary Enforced)

| System | Owner | Environment | Status | Trace / Evidence | Blocker / Next Action |
| --- | --- | --- | --- | --- | --- |
| **CMO Runtime** | Rhugved | `https://cmo.blackholeinfiverse.com/` | `VERIFIED LIVE` | `/health` `200`, `/api/v1/contracts/intelligence-output` `200` (`live_vm_runtime_evidence_20261217.json`) | Staging retest env for `TC-APP-03` & `TC-UX-01` |
| **VAJRA** | Prakash | `https://vajra.blackholeinfiverse.com` | `VERIFIED LIVE` | `TRC-VJR-CMO-PERM-01`, `TRC-VJR-CMO-ANCHOR-01`, `TRC-VJR-CMO-PROV-01` (`vajra_live_verification_20261217.json`) | In-memory `24h TTL` grant until persistence PR merges |
| **PRANA** | Rukkaiya | `http://163.128.209.18:8103/prana/ingest` | `VERIFIED LIVE` | `TRC-20261217-F6950BAF` (`124ms` async ACK, `VERIFIED_IN_PRANA_DB`) | None (`GAP-25` resolved `2026-12-17`) |
| **Bucket** | Siddhesh Narkar | `http://163.128.209.18:8012` | `VERIFIED LIVE` (Read) | `TRC-BKT-LIVE-VRF-01` (`GET /bucket/latest-hash` `200 OK`, `839490` artifacts) | `BKT-P1-04` key enforcement & index persistence (Siddhesh) |
| **InsightFlow** | Ishan | `http://163.128.209.18:8031/telemetry/ingest` | `VERIFIED LIVE` | `TRC-VM-INS-20261217-02` (`200 OK`, `ingested`, `call_count=3`) | None |
| **Workflow Executor (Niyantran)** | Rudra | `https://niyantran.blackholeinfiverse.com` | `VERIFIED LIVE` (Dry-Run) | `exec-cmo-dryrun-695f75a875` / `TRC-20261217-ED796A83` | `CMO_EXECUTION_ENABLED=false` stays gated OFF by policy |
| **MDU** | Nupur | `https://parakosha.blackholeinfiverse.com` | `REGISTERED (DRAFT)` | `BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001` (`fe54b84c-7204-44c3-b264-f0daa065ee0f`) | Registered as `DRAFT` (`2026-12-17`), approvals on record (PO + Sir), no promotion requested (not a blocker) |
| **TANTRA (`BLK-001`)** | Kavy / Alay | `tantra-sarathi:3001` (internal-only) | `BLOCKED` | `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/KNOWN_GAPS_AND_BLOCKERS.md` (`c0f28aa`) | Expose HTTPS JWKS, add `CMO_AGENT` to `TRUSTED_SERVICE_POLICIES`, align `EdDSA` + `RS256` |
| **MASTERDB (`BLK-002`)** | Kavy | `https://kosha.blackholeinfiverse.com` | `BLOCKED` | `evidence_packet/rupam/masterdb/retrieval_samples/README.md` | Token migration, tenant rules, `/openapi.json`, VM `MASTERDB_URL` |
| **ARTHA** | Ashmit | `https://artha.blackholeinfiverse.com` | `BLOCKED` | `88f2b69` (`/api/health` fix, `6/6` passed) | Sync new `ARTHA_API_TOKEN` to `CMO_ENV_FILE`; prod `MONGODB_URI` empty (`artha.rzneis7/artha` decision) |
| **CXO Suite** | CXO Owners | Local `CMOOpsStore` | `BLOCKED` | `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/CXO_INTEGRATION_MATRIX.csv` | Remote CXO receiver webhook URLs pending |
| **MANTRA / YANTRA / BIQOS** | Ashmit / TBD | `UNKNOWN` | `UNKNOWN` | `CMO_CAPABILITY_REGISTRY.md` | Not direct CMO integrations per Harsha; pending confirmation |
