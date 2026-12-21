# Security & Authority Tests Index

- **Pytest Security & Approval Subset (`VERIFIED NON-PRODUCTION`):** `64 passed` (`CMO_V2_FULL_ECOSYSTEM_CONVERGENCE/TEST_RESULTS/security_approval_pytest_raw_output.txt`)
- **Full Pytest Suite (`main` @ `88f2b69`):** `252 passed, 0 failed` (`90.24s`)
- **Verified Controls:**
  - Arbitrary / forged Bearer tokens rejected (`HTTP 401`, `IND-SEC-01`).
  - `CMO_EXECUTION_ENABLED=false` hard-stop active (zero autonomous publishing/spending).
  - Duplicate approvals rejected (`HTTP 409`).
  - ARTHA client strictly read-only (`GET` only; writes blocked `403`).
  - Missing evidence returns `INSUFFICIENT_EVIDENCE` with `confidence: null` (never fabricated zeros).
- **Open Security Items:** `BLK-001` (TANTRA strict RS256 / `EdDSA` alignment & public JWKS URL).
