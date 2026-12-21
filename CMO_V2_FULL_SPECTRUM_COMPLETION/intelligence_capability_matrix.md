# CMO V2 — 16-Module Intelligence Capability Matrix

| # | Module / Capability | Working UI (`index.html`) | Backend / Route | Data Source | Status | Primary Gap / Dependency |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **Executive Command Center** | Step 1 KPIs & ecosystem strip | `/api/v1/dashboard/*` | `cmo_store.py` (`SIMULATED FIXTURE DATA`) | `SIMULATED` | Duplicate initial API fetches (`TC-CMD-04`); live BIQOS/ARTHA feeds |
| 2 | **Strategy & Objectives** | Partial (KPI summary) | `/api/v1/dashboard/strategy-progress` | `cmo_store.py` | `SIMULATED` | Dedicated strategy/OKR workflow UI |
| 3 | **Market Intelligence** | Ask Policy AI modal | `/api/v1/query` | `data/marketing_corpus/` (4 docs) | `VERIFIED NON-PRODUCTION` | Live online search (`PO-DEF-02`) |
| 4 | **Brand & Reputation** | None | `/api/v1/query` (abstains) | 0 corpus docs | `BLOCKED` | Needs brand/reputation docs + live search |
| 5 | **Product Marketing & GTM** | None | `/api/v1/query` (abstains) / `cmo_ops` | 0 corpus docs | `BLOCKED` | Needs product/GTM docs + positioning workflow UI |
| 6 | **Growth & Revenue Pipeline** | Step 1 KPI tile only | `/api/v1/dashboard/kpis` | `cmo_store.py` (`SIMULATED`) | `SIMULATED` | Live CRM/pipeline feed |
| 7 | **Customer Lifecycle & CX** | None | `/api/v1/query` (abstains) | 0 corpus docs | `BLOCKED` | Needs customer/ICP docs + lifecycle data |
| 8 | **Portfolio & Campaign Calendar** | Step 3 single-campaign form | `/api/v1/dashboard/campaign-portfolio` | `cmo_store.py` | `SIMULATED` | Multi-campaign calendar UI |
| 9 | **Budget, Forecast & ROI** | Step 3 budget input + Step 4 variance | `/api/v1/artha/economics` | `DOC-MKT-002` + ARTHA | `BLOCKED` | ARTHA `CMO_ENV_FILE` sync + empty prod DB; `TC-PLAN-02` a11y |
| 10 | **Team & Agency Operating Room** | None | `cmo_ops` task schemas | Local `CMOOpsStore` | `PROPOSED` | Dedicated UI + CXO/PMO live integration |
| 11 | **Content & Creative Studio** | None | `cmo_ops` content draft routes | Local store | `PROPOSED` | Dedicated creative/PR studio UI |
| 12 | **Performance & Experiments** | Step 4 benchmark facts | `/api/v1/query` (`DOC-MKT-003`) | Synthetic benchmarks | `SIMULATED` | Live campaign outcome ingestion (KARMA/PRANA) |
| 13 | **Executive / Board Reporting** | None | `/api/v1/dashboard/*` | `cmo_store.py` | `PROPOSED` | Board report export/generator UI |
| 14 | **Decision & Approval Center** | Step 5 Managerial Approval Gate | `/api/v1/governance/decisions/*` | `cmo_store.py` / `records.json` | `VERIFIED NON-PRODUCTION` | Staging retest of live write (`TC-APP-03`) |
| 15 | **CMO Operating Plan & Calendar** | None | `cmo_ops` calendar routes | Local store | `PROPOSED` | Operating calendar UI |
| 16 | **Settings, Governance & Audit** | Controls & Privacy modal | `/api/v1/integrations/status`, `/api/v1/contracts/*`, `VAJRA` | Env + VAJRA TruthStore | `VERIFIED LIVE` (partial) | `TC-A11Y-05` `<form>` fix; `BLK-001` TANTRA strict RS256/EdDSA |
