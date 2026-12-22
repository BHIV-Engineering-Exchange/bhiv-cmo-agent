# Five End-to-End Business Journey Results (Day 2 Executed — `2026-12-22`)

- **Environment:** Local FastAPI `TestClient` (`main` @ `7d82abe`, `NO_PROXY=127.0.0.1,localhost`)
- **Raw Evidence:** `CMO_V2_FULL_SPECTRUM_COMPLETION/security_and_authority_tests/day2_verification_results.json`

| Journey | Name | Status | Day 2 Trace / Observed Result |
| --- | --- | --- | --- |
| **1** | **Company Growth Strategy** | `VERIFIED NON-PRODUCTION` | `POST /api/v1/query` → `200 OK` (`ANSWERED`, `2` citations, `TRC-QRY-20261222-79207C21`); `GET /api/v1/dashboard/strategy-progress` → `200 OK` (`SIMULATED FIXTURE DATA`). |
| **2** | **Product Launch & GTM** | `BLOCKED` (0 GTM docs) | `POST /api/v1/query` → `200 OK` (`INSUFFICIENT_EVIDENCE`, `confidence: null`, `TRC-QRY-20261222-8ECA5F00`). Safely abstains; GTM/product docs absent from corpus. |
| **3** | **Campaign Planning, Approval & Measurement** | `VERIFIED NON-PRODUCTION` | `POST /api/v1/proposals/evaluate` → `200 OK` (`AWAITING_APPROVAL`, `REQ-MKT-20261222-59A611`, `TRC-20261222-44DE0202`); `GET /api/v1/governance/decision-queue` → `200 OK`; live write `TC-APP-03` queued for staging. |
| **4** | **Brand & Customer Intelligence** | `BLOCKED` (0 Brand/Customer docs) | `POST /api/v1/query` → `200 OK` (`INSUFFICIENT_EVIDENCE`, `confidence: null`, `TRC-QRY-20261222-8D3744D5`). Safely abstains; Brand/Customer docs absent. |
| **5** | **Executive Marketing Management** | `SIMULATED` | `GET /api/v1/dashboard/kpis` → `200 OK` (`SIMULATED FIXTURE DATA`); `GET /api/v1/integrations/status` → `200 OK`. |

## Authority & Failure Checks (`2026-12-22`)
- **Missing Bearer Token:** `GET /api/v1/contracts/intelligence-output` → `HTTP 401`
- **Forged Bearer Token (`forged-invalid-token-999`):** → `HTTP 401`
- **Invalid Input (`"hi"`):** `POST /api/v1/query` → `HTTP 422`
- **Abstention Safety:** Missing-evidence queries (J2, J4) return `INSUFFICIENT_EVIDENCE` with `confidence: null`.
