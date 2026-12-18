# MASTERDB Retrieval Samples (`BLOCKED` — `BLK-002`, `GAP-24`)

- **Status:** `BLOCKED`
- **Owner:** Kavy (MASTERDB)
- **Endpoint:** Prod `https://kosha.blackholeinfiverse.com` (reachable); Dev URL `UNKNOWN`; VM `MASTERDB_URL` still `http://127.0.0.1:8000` (`LOCAL_STORE_FALLBACK`).
- **Capability:** `cap-cmo-marketing-intelligence`
- **Local Adapter Evidence (`SIMULATED` / `VERIFIED NON-PRODUCTION`):**
  - `src/evidence_rag/api/masterdb_client.py`
  - `tests/functional/test_masterdb_runtime_e2e.py`
  - `CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/API_REQUEST_RESPONSE_SAMPLES/ecosystem_integration_samples.json` (`TRC-MDB-20261210-284EF8A5`)
- **Action Pending Kavy:** Confirm tenant rules, complete token migration, provide Dev/Staging credentials, and confirm `/openapi.json` for `GET /capabilities`, `GET /capabilities/{id}/contract`, `POST /capabilities/{id}/access`, `POST /capabilities/{id}/retrieve`.
