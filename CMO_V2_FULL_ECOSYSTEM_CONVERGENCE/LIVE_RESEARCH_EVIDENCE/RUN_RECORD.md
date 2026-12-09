Produced: 2026-12-09T11:35:06+05:30. Status: VERIFIED NON-PRODUCTION.

# Live Research Evidence — Local `/api/v1/query` Run Record (8 Gap-Domain Queries)

> **In-process FastAPI TestClient call, not a network call. Auth: dev mode with the dev token the code provides (not a TANTRA token). Local run on the in-repo corpus, VERIFIED NON-PRODUCTION. NOT live online research. Live web search is BLOCKED. `INSUFFICIENT_EVIDENCE` is the expected correct behavior because the corpus has no documents for these domains.**

## 1. Environment & Provenance
- **Date & Time:** `2026-12-09T11:35:06+05:30`
- **Clone Folder & Commit:** `C:\Users\rupam\baseline\c42ba949` at `42ba949` (`42ba949 Merge origin/feat/cmo-v2-convergence-po into feat/cmo-v2-convergence-po`)
- **Python Version:** `3.11.9`
- **NumPy Version:** `1.26.4`
- **Exact Command:**
```powershell
$env:NO_PROXY="127.0.0.1,localhost"
Set-Location "C:\Users\rupam\baseline\c42ba949"
.\.venv\Scripts\python.exe "c:\Users\rupam\OneDrive\Desktop\BHIV CMO Agent\bhiv-cmo-agent\CMO_V2_FULL_ECOSYSTEM_CONVERGENCE\LIVE_RESEARCH_EVIDENCE\capture_local_abstention.py"
```

## 2. Results Summary (8 Queries)

| Query ID | Domain | `trace_id` | `status` | `confidence` | `schema_version` | `v1.1.1` Valid | Cited Docs / Abstention | Raw JSON |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `GAP-CUST-01` | Customer | `TRC-QRY-20261209-0F1288DF` | `ANSWERED` | `0.2874` | `v1.1.0` | `True` | **FINDING:** Cited `DOC-MKT-003`, `DOC-MKT-001`, `DOC-MKT-004` | `GAP-CUST-01.json` |
| `GAP-COMP-01` | Competitor | `TRC-QRY-20261209-6A7F278B` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.0` | `True` | `"Retrieval similarity below evidence sufficiency floor (0.25)."` | `GAP-COMP-01.json` |
| `GAP-COMP-02` | Competitor | `TRC-QRY-20261209-7C3EFEE6` | `ANSWERED` | `0.2796` | `v1.1.0` | `True` | **FINDING:** Cited `DOC-MKT-001`, `DOC-MKT-003`, `DOC-MKT-004` | `GAP-COMP-02.json` |
| `GAP-PROD-01` | Product/GTM | `TRC-QRY-20261209-57D53F43` | `ANSWERED` | `0.2745` | `v1.1.0` | `True` | **FINDING:** Cited `DOC-MKT-001`, `DOC-MKT-002`, `DOC-MKT-003` | `GAP-PROD-01.json` |
| `GAP-PROD-02` | Product/GTM | `TRC-QRY-20261209-52374B8D` | `ANSWERED` | `0.2912` | `v1.1.0` | `True` | **FINDING:** Cited `DOC-MKT-001`, `DOC-MKT-002` | `GAP-PROD-02.json` |
| `GAP-REP-01` | Reputation | `TRC-QRY-20261209-9A458471` | `ANSWERED` | `0.3035` | `v1.1.0` | `True` | **FINDING:** Cited `DOC-MKT-004`, `DOC-MKT-003` | `GAP-REP-01.json` |
| `GAP-OPP-01` | Opportunity/Threat | `TRC-QRY-20261209-DB12FCF9` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.0` | `True` | `"Retrieval similarity below evidence sufficiency floor (0.25)."` | `GAP-OPP-01.json` |
| `GAP-OPP-02` | Opportunity/Threat | `TRC-QRY-20261209-7741C0B3` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.0` | `True` | `"Retrieval similarity below evidence sufficiency floor (0.25)."` | `GAP-OPP-02.json` |

## 3. Key Findings
1. **Abstention gap:** `3/8` queries abstained (`GAP-COMP-01`, `GAP-OPP-01`, `GAP-OPP-02`), while `5/8` (`GAP-CUST-01`, `GAP-COMP-02`, `GAP-PROD-01`, `GAP-PROD-02`, `GAP-REP-01`) returned `ANSWERED` with low confidence (`0.2745`–`0.3035`, just above the `0.25` floor) by matching generic terms in `DOC-MKT-*`.
2. **Schema version gap (`POD-06`):** All 8 responses emitted `schema_version: "v1.1.0"`.
3. **`v1.1.1` validation:** `validate_intelligence_output()` returned `valid: True` (`0` errors) on all 8 responses.
