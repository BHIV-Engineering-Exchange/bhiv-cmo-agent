# Release Manifest & Commit Hashes

- **Status:** `PROPOSED` (To be frozen on Day 3 by Nupur & Rhugved)
- **Branch:** `main`
- **Release Candidate Commit SHA:** `PENDING_FREEZE`
- **Deployed Image / SHA-256:** `PENDING_RHUGVED`
- **MDU Contract Status:** `DRAFT` (`cmo.intelligence_output.v1.1.1`)

## Key Verified Commits (Rupam)
- `33458c8` / `c95a3de`: `DEF-002 / PO-DEF-06` 13-query abstention fix (`13/13` passing)
- `7027cfd`: `evidence_packet/rupam/`
- `1c82fa1` / `eae8f92`: VAJRA live verification
- `1dfed47` / `2105c02`: MDU `DRAFT` receipt & closure
- `88f2b69`: ARTHA `/api/health` fix

## Key Verified Commits (Rhugved — Runtime / Auth / UI)
- `eeb9a24`: P0 token containment (`cmo-session-dev-token` disabled/revoked, `401` across all modes)
- `09594ad`..`0ec9a78`: Sarathi v1.5 EdDSA auth, `jti` replay protection, `16-Module` SPA & API routes on `main` (VM deploy + `CMO_ENV_FILE` sync pending confirmation)

