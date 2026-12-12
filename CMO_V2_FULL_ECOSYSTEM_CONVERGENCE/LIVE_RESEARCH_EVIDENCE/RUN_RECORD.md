Produced: 2026-12-09T14:51:44+05:30. Status: VERIFIED NON-PRODUCTION.

# Live Research Evidence — Local `/api/v1/query` Run Record (8 Gap-Domain Queries on `4313a66`)

> **In-process FastAPI TestClient call, not a network call. Auth: dev mode with the dev token the code provides (not a TANTRA token). Local run on the in-repo corpus, VERIFIED NON-PRODUCTION. NOT live online research. Live web search is BLOCKED. `INSUFFICIENT_EVIDENCE` is the expected correct behavior because the corpus has no documents for these domains.**

## 1. Environment & Provenance
- **Date & Time:** `2026-12-09T14:51:44+05:30`
- **Repo & Commit:** `bhiv-cmo-agent` at `4313a66` (includes `09ace26` `PO-DEF-01` & `PO-DEF-06` fixes)
- **Python / NumPy:** `Python 3.11.9` (`C:\Users\rupam\baseline\c42ba949\.venv\Scripts\python.exe`), `numpy==1.26.4`
- **Exact Command:**
```powershell
$env:NO_PROXY="127.0.0.1,localhost"; $env:PYTHONPATH="src"; & "C:\Users\rupam\baseline\c42ba949\.venv\Scripts\python.exe" "CMO_V2_FULL_ECOSYSTEM_CONVERGENCE\LIVE_RESEARCH_EVIDENCE\capture_local_abstention.py"
```

## 2. Results Summary (8 Queries)

| Query ID | Domain | `trace_id` | `status` | `confidence` | `schema_version` | `v1.1.1` Valid | Cited Docs / Abstention | Raw JSON |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `GAP-CUST-01` | Customer | `TRC-QRY-20261209-EE6A2CE8` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.1` | `True` | `PO-DEF-06` abstention guard | `GAP-CUST-01.json` |
| `GAP-COMP-01` | Competitor | `TRC-QRY-20261209-0817F60F` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.1` | `True` | `"Retrieval similarity below evidence sufficiency floor (0.25)."` | `GAP-COMP-01.json` |
| `GAP-COMP-02` | Competitor | `TRC-QRY-20261209-61896D3D` | `ANSWERED` | `0.2796` | `v1.1.1` | `True` | **FINDING:** Cited `DOC-MKT-001`, `DOC-MKT-004`, `DOC-MKT-003` | `GAP-COMP-02.json` |
| `GAP-PROD-01` | Product/GTM | `TRC-QRY-20261209-4C7D377A` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.1` | `True` | `PO-DEF-06` abstention guard | `GAP-PROD-01.json` |
| `GAP-PROD-02` | Product/GTM | `TRC-QRY-20261209-D6613E25` | `ANSWERED` | `0.2912` | `v1.1.1` | `True` | **FINDING:** Cited `DOC-MKT-001`, `DOC-MKT-002` | `GAP-PROD-02.json` |
| `GAP-REP-01` | Reputation | `TRC-QRY-20261209-ECAC6873` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.1` | `True` | `PO-DEF-06` abstention guard | `GAP-REP-01.json` |
| `GAP-OPP-01` | Opportunity/Threat | `TRC-QRY-20261209-980AD982` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.1` | `True` | `"Retrieval similarity below evidence sufficiency floor (0.25)."` | `GAP-OPP-01.json` |
| `GAP-OPP-02` | Opportunity/Threat | `TRC-QRY-20261209-2688D677` | `INSUFFICIENT_EVIDENCE` | `null` | `v1.1.1` | `True` | `"Retrieval similarity below evidence sufficiency floor (0.25)."` | `GAP-OPP-02.json` |

## 3. Key Findings
1. **`PO-DEF-01` verified fixed:** All `8/8` responses now emit `schema_version: "v1.1.1"` and pass `validate_intelligence_output()` (`valid: True`, `0` errors).
2. **`PO-DEF-06` progress:** Abstention improved from `3/8` to `6/8` (`GAP-CUST-01`, `GAP-COMP-01`, `GAP-PROD-01`, `GAP-REP-01`, `GAP-OPP-01`, `GAP-OPP-02`). `2/8` (`GAP-COMP-02` `0.2796`, `GAP-PROD-02` `0.2912`) still returned `ANSWERED` and are logged as findings.
