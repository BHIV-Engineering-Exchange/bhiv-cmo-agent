# Item 5 — Intelligence Fixture Replacement & Gap Map Update

- **Owner:** Rupam Patne (Intelligence & RAG)
- **Date:** 2027-01-02
- **Commit:** `f3fb20a` (with Item 1 & Item 2 updates)

## 1. Real Retrieval (Active in Rupam's Area)
- **Corpus:** `data/marketing_index` (`DOC-MKT-001` to `DOC-MKT-004`, 20 chunks, verified manifest).
- **Status:** `VERIFIED NON-PRODUCTION`
- **Covered Capabilities:** Paid channel policy & caps (`DOC-MKT-002`), Q4 objectives & benchmarks (`DOC-MKT-001`, `DOC-MKT-003`), influencer/restricted compliance (`DOC-MKT-004`), `DEF-002` abstention (`13/13`), and citation `timestamp` + `freshness` metadata.

## 2. Fixtures Replaced / Labelled `SIMULATED`, `BLOCKED`, or `UNKNOWN`
| Area / Data Source | Current Label | Notes / Owner |
|---|---|---|
| Live `MASTERDB` (`kosha`) retrieval | `BLOCKED` | No stale fallback used (`test_masterdb_retrieval_failure_safety.py` passes); owner: **Kavy** (`BLK-002`) |
| Live `ARTHA` spend / settlement | `BLOCKED` | Abstains (`INSUFFICIENT_EVIDENCE`); owner: **Ashmit** |
| Live `InsightFlow` / `PRANA` / `KARMA` | `BLOCKED` | No approved live endpoint; owners: **Ishan**, **Rukkaiya** |
| Live CRM / Salesforce / HubSpot / NPS | `UNKNOWN` | No corpus ingested; abstains (`INSUFFICIENT_EVIDENCE`) |
| UI Dashboard / Hub Fixtures | `SIMULATED` | Explicitly badged `SIMULATED` in React SPA; owner: **Rhugved** |
