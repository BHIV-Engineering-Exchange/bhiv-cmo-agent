# Dependency Owner Matrix

| System / Dependency | Owner | Status | Exact Request | Impact |
| --- | --- | --- | --- | --- |
| **TANTRA (`BLK-001`)** | Kavy, Alay | `BLOCKED` | Expose `tantra-sarathi:3001/.well-known/jwks.json` over HTTPS, add `CMO_AGENT` to `TRUSTED_SERVICE_POLICIES`, issue RS256 test token | Blocks `AUTH_STRICT_RS256=true` on VM |
| **MASTERDB (`BLK-002`, `GAP-24`)** | Kavy | `BLOCKED` | Confirm tenant rules, token migration, `/openapi.json`, and Dev/Prod credentials for `kosha.blackholeinfiverse.com` | Blocks live retrieval & attribution |
| **ARTHA** | Ashmit, Rhugved | `BLOCKED` (Auth fixed; DB empty) | Auth `401` resolved with new `ARTHA_API_TOKEN` (`200 OK`, empty/zero values) & CMO health route fixed to `/api/health`; pending Rhugved/DevOps `CMO_ENV_FILE` sync + ARTHA owner/DevOps decision on prod `MONGODB_URI` & `companyId` | Returns zeros/empty lists until prod DB is populated/repointed |
| **MDU Promotion** | Nupur / GC SHAKTI | `REGISTERED (DRAFT)` | Governance decision on promoting `BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001` beyond `DRAFT` | Remains `DRAFT` until authorized |
| **Live Search Path** | Rhugved | `BLOCKED` | Confirm live online research path for 5 zero-doc gap domains | Research evaluation stays `VERIFIED NON-PRODUCTION` |
| **CXO Suite** | CXO Owners | `BLOCKED` | Confirm remote CXO receiver webhook endpoints | Remote CXO dispatch stays `BLOCKED` |
| **VAJRA Persistence** | Prakash | `VERIFIED LIVE` (24h in-memory) | Merge VAJRA permission persistence PR (`CMO_AGENT` grant currently `24h TTL`) | Grant resets on VAJRA restart until merged |
| **Independent QA** | Samsoorya (Parikshak) | Pending | Independently reproduce `VAJRA_REPRO_COMMANDS.md` and `/evidence_packet/rupam/` | Required for final closure |
