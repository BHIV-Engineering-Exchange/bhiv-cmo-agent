# Defect Register (Day 1 Baseline — `2026-12-21`)

| ID | Priority / Severity | Description | Owner | Status | Target / Evidence |
| --- | --- | --- | --- | --- | --- |
| `TC-CMD-04` | P1 / `MEDIUM` | All 8 dashboard/status endpoints fetched twice on initial load (`index.html`, 19 requests) | Rhugved / Pratik | `VERIFIED NON-PRODUCTION` (Fixed `8ee6067`) | Fixed in `8ee6067`; pending deployed retest |
| `TC-A11Y-05` | P2 / `LOW` | Password input in Controls & Privacy modal outside `<form>` (DOM warning) | Rhugved / Pratik | `VERIFIED NON-PRODUCTION` (Fixed `8ee6067`) | Fixed in `8ee6067`; pending deployed retest |
| `TC-QA-03` | P2 / `LOW` | Policy Engine button drops `(v1.1.1)` after query submit | Rhugved / Pratik | `VERIFIED NON-PRODUCTION` (Fixed `8ee6067`) | Fixed in `8ee6067`; pending deployed retest |
| `TC-PLAN-02` | P2 / `LOW` | Planned Budget spinbutton flagged `invalid="true"` at default `$30,000` | Rhugved / Pratik | `VERIFIED NON-PRODUCTION` (Fixed `8ee6067`) | Fixed in `8ee6067`; pending deployed retest |
| `TC-APP-03` | Staging Retest | Live Approve/Reject write skipped on prod (read-only safety) | Rhugved / Samsoorya | `OPEN` (N/A on prod) | Execute in staging environment |
| `TC-UX-01` | Staging Retest | Mobile `375×812` programmatic JS overflow check blocked by browser policy | Rhugved / Samsoorya | `OPEN` (N/A on prod) | Verify `scrollWidth <= innerWidth` in staging |
| `BLK-001` | P0/P1 | TANTRA internal-only JWKS, `CMO_AGENT` missing in `TRUSTED_SERVICE_POLICIES`, `EdDSA` support needed in `security.py` | Kavy / Alay / Rhugved | `BLOCKED` | `KNOWN_GAPS_AND_BLOCKERS.md` (`c0f28aa`) |
| `BLK-002` / `GAP-24` | P1 | MASTERDB live auth, tenant rules, `/openapi.json` | Kavy | `BLOCKED` | `masterdb/retrieval_samples/README.md` |
| `ARTHA-DB-01` | P1 | New `ARTHA_API_TOKEN` pending `CMO_ENV_FILE` sync; prod ARTHA DB empty | Ashmit / Rhugved | `BLOCKED` | `88f2b69` (`/api/health` fixed) |
| `PO-DEF-02` | P1 | No live online search path for 5 zero-doc gap domains | Rhugved | `BLOCKED` | `CMO_INTELLIGENCE_EVALUATION.md` |
| `MDU-REG-01` | Info | MDU `cmo.intelligence_output.v1.1.1` (`BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001`) | Nupur / GC SHAKTI | `CLOSED` (Not a blocker) | Registered as `DRAFT` (`2026-12-17`), approvals on record (PO + Sir), no promotion requested |
