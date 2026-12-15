Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 636a7bb, no code or data changes. Tests not run.

# CMO Intelligence Domain Coverage

Audit of the 10 CMO intelligence domains against `data/manifest.json` (`DOC-001`–`DOC-026`), `data/marketing_corpus/manifest.json` (`DOC-MKT-001`–`DOC-MKT-004`), `evaluation/`, and `src/evidence_rag/`.

| # | CMO Domain | Corpus Documents | Code & Evaluation Support | Status |
|---|---|---|---|---|
| 1 | **Market** | `DOC-MKT-001` (`data/marketing_corpus/DOC-MKT-001_campaign_objectives.md`), `DOC-MKT-003` (`DOC-MKT-003_past_performance_benchmarks.md`), `DOC-021` (`data/documents/doc_021_campaign_proposal.md`), `DOC-022` (`doc_022_budget_policy.md`) | `src/evidence_rag/workflow.py`, `src/evidence_rag/retrieval.py` (`business_proposal` domain), `scripts/evaluate_cmo_marketing_reproducible.py` (`MKT-R01`, `MKT-R02`); `src/evidence_rag/api/cmo_store.py` has hardcoded `"Market expansion (India - Phase 1)"` | `VERIFIED NON-PRODUCTION` *(corpus + RAG)* / `SIMULATED` *(dashboard)* |
| 2 | **Customer** | None in `data/manifest.json` or `data/marketing_corpus/manifest.json` | No RAG corpus or retrieval domain; `src/evidence_rag/api/cmo_store.py` returns hardcoded `customer_nps`, `"Customer retention program"`, and `"Retention / CX"` | `SIMULATED` *(dashboard mock only; no corpus docs)* |
| 3 | **Competitor** | None in `data/manifest.json` or `data/marketing_corpus/manifest.json` | No RAG corpus or retrieval domain; `src/evidence_rag/api/cmo_store.py` has one hardcoded risk string (`"Competitor price campaign"`); `AGT-MI-02` in `AGENT_CAPABILITY_REGISTRY.md` is design-only | `SIMULATED` *(single mock string)* / `PROPOSED` |
| 4 | **Brand** | `DOC-MKT-004` (`data/marketing_corpus/DOC-MKT-004_compliance_and_channel_rules.md` — covers Brand Safety & Compliance) | `src/evidence_rag/api/cmo_schemas.py` (`BRAND_LEGAL_GATE`); `src/evidence_rag/api/cmo_store.py` has hardcoded `"Brand repositioning rollout"` and `"Brand"` category; `MKT-R09` in `scripts/evaluate_cmo_marketing_reproducible.py` | `VERIFIED NON-PRODUCTION` *(compliance doc)* / `SIMULATED` *(dashboard)* |
| 5 | **Product** | None in `data/manifest.json` or `data/marketing_corpus/manifest.json` | No RAG corpus or retrieval domain; `src/evidence_rag/api/cmo_store.py` has hardcoded `"Product GTM - AI Suite"` and `"Product / GTM"` | `SIMULATED` *(dashboard mock only; no corpus docs)* |
| 6 | **GTM** | None in `data/manifest.json` or `data/marketing_corpus/manifest.json` | No RAG corpus or retrieval domain; `src/evidence_rag/api/cmo_store.py` has hardcoded `"Product GTM - AI Suite"` and `"Approve AI Product GTM Plan"` (`REC-002`) | `SIMULATED` *(dashboard mock only; no corpus docs)* |
| 7 | **Growth / Demand** | `DOC-021` (`data/documents/doc_021_campaign_proposal.md`), `DOC-023` (`doc_023_performance_metrics.md`), `DOC-MKT-001` (`DOC-MKT-001_campaign_objectives.md`) | `src/evidence_rag/workflow.py`, `scripts/evaluate_cmo_marketing_reproducible.py`; `src/evidence_rag/api/cmo_store.py` has hardcoded `"Demand Gen"` portfolio and `"Demand generation scale-up"` OKR | `VERIFIED NON-PRODUCTION` *(corpus + RAG)* / `SIMULATED` *(dashboard)* |
| 8 | **Channel** | `DOC-MKT-002` (`DOC-MKT-002_budget_guidelines.md`), `DOC-MKT-003` (`DOC-MKT-003_past_performance_benchmarks.md`), `DOC-MKT-004` (`DOC-MKT-004_compliance_and_channel_rules.md`), `DOC-022`–`DOC-026` (`data/documents/`) | `src/evidence_rag/workflow.py` (LinkedIn $15k / Search $20k caps, Linear TV abstention), `src/evidence_rag/conflict_detection.py` (`DOC-024`/`DOC-025`, `DOC-MKT-002`/`DOC-MKT-004`), `scripts/evaluate_cmo_marketing_reproducible.py` (`MKT-R03`–`MKT-R12`) | `VERIFIED NON-PRODUCTION` |
| 9 | **Reputation** | None in `data/manifest.json` or `data/marketing_corpus/manifest.json` | No code, schema, or evaluation query found | `UNKNOWN` |
| 10 | **Opportunity / Threat** | None in `data/manifest.json` or `data/marketing_corpus/manifest.json` | No RAG corpus or retrieval domain; `src/evidence_rag/api/cmo_store.py` returns 3 hardcoded `RiskItem` strings (`RSK-01`–`RSK-03`) | `SIMULATED` *(hardcoded risk strings only)* |


## Coverage summary (5 Dec 2026, replaces the combined labels above)

Status describes what exists today. Evidence for each domain is in the table above. Owners are proposed and not yet confirmed.

| # | Domain | Coverage | Status | Owner (proposed) | Note |
|---|---|---|---|---|---|
| 1 | Market | reusable as-is | `VERIFIED NON-PRODUCTION` | Rupam | Policy and campaign docs; dashboard data is mock |
| 2 | Customer | gap | `SIMULATED` | Pratik | No corpus documents |
| 3 | Competitor | gap | `SIMULATED` | Pratik | No corpus documents |
| 4 | Brand | gap | `VERIFIED NON-PRODUCTION` | Pratik | Only brand safety and compliance is covered |
| 5 | Product | gap | `SIMULATED` | Pratik | No corpus documents |
| 6 | GTM | gap | `SIMULATED` | Pratik | No corpus documents |
| 7 | Growth / Demand | reusable as-is | `VERIFIED NON-PRODUCTION` | Rupam | Policy docs; dashboard KPIs are mock |
| 8 | Channel | reusable as-is | `VERIFIED NON-PRODUCTION` | Rupam | Covered by corpus and benchmark |
| 9 | Reputation | gap | `UNKNOWN` | Pratik | No code, schema or query found |
| 10 | Opportunity / Threat | gap | `SIMULATED` | Pratik | Hardcoded risk strings only |

Update 5 Dec 2026: Pratik (PO) accepted the proposed domain owners for Phase 1.
