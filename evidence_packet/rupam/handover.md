# Rupam Patne — Intelligence & Integration Handover

## 1. What Any Engineer Can Reproduce Immediately
- **Canonical Contract:** `cmo.intelligence_output.v1.1.1` (`9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c`), enforced at runtime by `src/evidence_rag/api/contract_validator.py` and exposed at `GET /api/v1/contracts/intelligence-output`.
- **VAJRA Live Anchoring & Replay:** Reproducible via `evidence_packet/rupam/VAJRA_REPRO_COMMANDS.md` against `https://vajra.blackholeinfiverse.com` (requires `VAJRA_TANTRA_SECRET`; use fresh trace IDs without `test_probe_`).
- **Local Test Suite:** Run `NO_PROXY=127.0.0.1,localhost python -m pytest tests -v`.

## 2. Known Limitations
- **MDU Status:** Registered as `DRAFT` (`fe54b84c-7204-44c3-b264-f0daa065ee0f`); promotion beyond `DRAFT` requires governance authorization.
- **VAJRA Permissions:** `CMO_AGENT` grant (`perm-e58db626-41510c143aa3fc22`) is in-memory (`24h TTL`) until Prakash's persistence PR merges.
- **Live Online Search:** No live online market/competitor/customer/product search path is confirmed; 5 gap domains have 0 corpus documents.
- **TANTRA / MASTERDB / ARTHA:** Remain `BLOCKED` on external owner actions (see `defects_and_dependencies/dependency_owner_matrix.md`).

## 3. Next Owner / Support Contacts
- **Runtime / Deployment:** Rhugved
- **TANTRA & MASTERDB:** Kavy (and Alay for TANTRA repo)
- **MDU / Coordination:** Nupur
- **PO Acceptance:** Pratik Bhuwad
- **Independent QA:** Samsoorya (Parikshak)
