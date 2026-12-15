Produced: 2026-12-07 Day 1 convergence. Status: DRAFT. All statuses are as of 2026-12-07, not production claims.

# CMO Capability Registry

## 1. Purpose and scope
Maps every CMO responsibility to a callable tool or API with owner, contract, status and evidence; does not claim production readiness (Source: user scope, 2026-12-07).

## 2. Capability registry table

| CMO Responsibility | Tool or Path | Source | Contract | Status | Owner | Evidence or Blocker |
| --- | --- | --- | --- | --- | --- | --- |
| Research and policy Q&A | `POST /api/v1/query` | Local corpus only (`src/evidence_rag/api/routes/query.py`) | `cmo.intelligence_output.v1.1.1` | `VERIFIED NON-PRODUCTION` | Rupam | `phase1_query_v1_1_answered.json`; 228/229 (`42ba949`, `229/229` with `NO_PROXY`) |
| Live market/competitor/customer/product research | None confirmed | None (Not mentioned in codebase) | None | `BLOCKED` | Rupam and Rhugved | Live search path not confirmed by Rhugved (asked 2026-12-07) |
| Strategy, objectives, KPIs | `GET /api/v1/dashboard/` | Hardcoded fixtures in `src/evidence_rag/api/cmo_store.py` | None | `SIMULATED` | Pratik | `src/evidence_rag/api/cmo_store.py` |
| Campaign proposal check and hard stop | `POST /api/v1/proposals/evaluate` | Local rules and records (`src/evidence_rag/api/routes/proposals.py`) | `WorkflowRecord` | `VERIFIED NON-PRODUCTION` | Rhugved | `42ba949` pytest (`228/229`, `229/229` with `NO_PROXY`) |
| Human approval gate | `POST /api/v1/proposals/{id}/approve` and `reject` | Request body only, not token-bound (`src/evidence_rag/api/routes/proposals.py`; identity unbound, `CMO-P1-14` open) | None | `VERIFIED NON-PRODUCTION` | Rhugved | `42ba949` pytest (`228/229`, `229/229` with `NO_PROXY`) |
| Budget and ROI context | `ArthaClient` read-only (`src/evidence_rag/api/artha_client.py`) | Mock only (`tests/functional/test_artha_integration.py`) | `cmo.artha_economics.v2` | `BLOCKED` | Owner not confirmed | No live ARTHA URL confirmed |
| Canonical retrieval and records | `MasterDBPersistenceAdapter` (`src/evidence_rag/api/masterdb_client.py`) | NIYANTRAN model (5 fields) only vs CMO `WorkflowRecord` (16 fields); authenticated API (`GAP-24`) | `GAP-23` schema mismatch | `BLOCKED` | Rhugved and Kavy | Schema mismatch (`GAP-23`), API format not received (`GAP-24`), no live URL (`BLK-002`) |
| Identity and permissions | `src/evidence_rag/api/security.py` | RS256, `iss=tantra-sarathi`, `aud=masterdb`, role `ecosystem-reader`, JWKS `/.well-known/jwks.json` | None | `BLOCKED` | Rhugved and Kavy | Base URL and test token pending Kavy (`BLK-001`) |
| Evidence storage | Bucket | `http://163.128.209.18:8012` branch `contract-api` (message, 2026-12-07) | Unknown | `UNKNOWN` | Siddhesh | Contract and auth asked 2026-12-07 |
| Observability and traces | InsightFlow | Unknown (Not mentioned in codebase) | None held | `UNKNOWN` | Vijay (provisional) | No contract, asked 2026-12-07 |
| Propagation and context | PRANA | `POST http://163.128.209.18:8103/prana/ingest`, auth `x-prana-api-key`, 6 event types confirmed | Confirmed (6 event types) | `PROPOSED` | Rukkaiya | `PRANA_API_KEY` pending (`GAP-25`); no call made yet; owner message and documents only |
| MDU registration & discovery | MDU (via MASTERDB only) | Reaches through MASTERDB only; no direct key (Harsha, 2026-12-07) | Consumer Guide v1 (not yet received) | `BLOCKED` | Harsha | MDU registration blocked (`CMO-P1-10`, `BLK-004`); Consumer Guide v1 not yet received |
| Cryptographic trust | VAJRA | None (Not mentioned in codebase) | None | `UNKNOWN` | Ashmit (source owner) | Not a direct CMO integration per Harsha (2026-12-07); confirmation pending Ashmit |
| Existing capabilities reuse | MANTRA and YANTRA | None (Not mentioned in codebase) | None | `UNKNOWN` | Ashmit (source owner) | Not a direct CMO integration per Harsha (2026-12-07); confirmation pending Ashmit |
| Real-world execution | Workflow Executor | Dry-run gate only (`src/evidence_rag/api/routes/contracts.py`) | Not confirmed | `UNKNOWN` | Unknown (open with leadership) | Asked Pratik and Rhugved 2026-12-07 |
| GTM, content and campaign calendar | None | None (Not mentioned in codebase) | None | `PROPOSED` | Pratik and Rhugved | Design only (2026-12-07) |
| Executive reporting | None | None (Not mentioned in codebase) | None | `PROPOSED` | Pratik | Design only (2026-12-07) |

## 3. Domain coverage gaps
Zero corpus documents exist for these five domains (Source: 2026-12-07 domain coverage audit):
- **Customer** — Status: GAP
- **Competitor** — Status: GAP
- **Product/GTM** — Status: GAP
- **Reputation** — Status: GAP
- **Opportunity/Threat** — Status: GAP

Every query on these domains returns `INSUFFICIENT_EVIDENCE` from the local corpus: correct abstention behavior, but not live intelligence (Source: `src/evidence_rag/api/routes/query.py`).

## 4. Pass/fail thresholds (confirmed by Pratik, 2026-12-07, POD-12)
- **Abstention Accuracy:** 100% (Source: Pratik Bhuwad confirmation, 2026-12-07)
- **Mean Recall@4:** >= 90% (Source: Pratik Bhuwad confirmation, 2026-12-07)
- **Citation Structural Validity:** 100% (Source: Pratik Bhuwad confirmation, 2026-12-07)
- **Domain Isolation (ISO-02):** 100% (Source: Pratik Bhuwad confirmation, 2026-12-07)

## 5. What this registry does NOT claim
- No capability is `VERIFIED LIVE`.
- `SIMULATED` means hardcoded fixtures only.
- `VERIFIED NON-PRODUCTION` means code and local tests exist, not a live deployment.
- Owners named from Harsha's message (2026-12-07) and Pratik's earlier confirmation; not independently verified.
