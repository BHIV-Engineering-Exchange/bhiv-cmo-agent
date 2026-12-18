# Defect Register (Intelligence & Integration Scope)

| ID | Description | Severity | Owner | Status | Closure / Evidence |
| --- | --- | --- | --- | --- | --- |
| `PO-DEP-01` | HTTP 500 on `/api/v1/query` & `/api/v1/contracts/intelligence-output` due to missing `CMO_INTELLIGENCE_OUTPUT_CONTRACTS/` in Dockerfiles | P0 | Rhugved | `VERIFIED LIVE` (Closed) | `cd8a25b` / `954d6e2`; live `GET /api/v1/contracts/intelligence-output` -> `200 OK` |
| `IND-SEC-01` | Arbitrary/forged Bearer tokens accepted in non-strict mode | P1 | Rhugved | `VERIFIED LIVE` (Closed) | `cd8a25b` / `954d6e2`; `security.py` fails closed `401` |
| `GAP-25` | PRANA `POST /prana/ingest` sync timeout (`2.0s`) | P1 | Rukkaiya / Rhugved | `VERIFIED LIVE` (Closed) | `TRC-20261217-F6950BAF` (`124ms` async ACK + `VERIFIED_IN_PRANA_DB`) |
| `GAP-27` / `GAP-30` | 4 gap queries returned false-positive `ANSWERED` | P1 | Rhugved / Rupam / Pratik | `VERIFIED NON-PRODUCTION` (Closed) | `be9678a` / `49d8fa1`; 26Q `abstention_accuracy = 1.0` (`13/13`) |
| `POD-06` | `/query` `v1.1.1` emission & runtime validation | P1 | Rupam / Rhugved | `VERIFIED NON-PRODUCTION` (Closed) | `09ace26` & `5da638b` |
| `CMO-P1-14` | `reviewer_identity` bound to JWT `sub` when TANTRA verified | P1 | Rhugved | `VERIFIED NON-PRODUCTION` | `proposals.py`, `governance.py` |
| `BLK-001` | TANTRA public JWKS URL, `CMO_AGENT` in `TRUSTED_SERVICE_POLICIES`, RS256 token | P0/P1 | Kavy / Alay | `BLOCKED` | `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/KNOWN_GAPS_AND_BLOCKERS.md` (`c0f28aa`) |
| `BLK-002` / `GAP-24` | MASTERDB live endpoint/auth/tenant rules & `/openapi.json` | P1 | Kavy | `BLOCKED` | `KNOWN_GAPS_AND_BLOCKERS.md` |
| `PO-DEF-02` | Live online search path unconfirmed for 5 zero-doc gap domains | P1 | Rhugved | `BLOCKED` | `CMO_INTELLIGENCE_EVALUATION.md` |
