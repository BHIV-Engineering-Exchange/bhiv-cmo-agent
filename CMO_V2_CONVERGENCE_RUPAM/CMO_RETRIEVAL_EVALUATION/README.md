Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 636a7bb, no code or data changes. Tests not run.

# CMO Retrieval Evaluation Plan

**Repository Commit Inspected:** `ba11463` (`fix(ci-cd): resolve health probe loop deadlock, increase deployment readiness window, and add job timeouts`)

---

## Existing vs. New Status

| Artifact / Component | Status | Notes |
|---|---|---|
| `scripts/evaluate_cmo_marketing_reproducible.py` | `VERIFIED NON-PRODUCTION` | Existing 14-query benchmark script (`MKT-R01`–`MKT-R14`). |
| `evaluation/results/cmo_marketing_reproducible_benchmark.json` | `VERIFIED NON-PRODUCTION` | Existing saved output from `2026-11-26T09:54:24Z`. |
| `MKT-R01`–`MKT-R14` in `query_set.csv` | `VERIFIED NON-PRODUCTION` | Copied unchanged from `scripts/evaluate_cmo_marketing_reproducible.py`. |
| `GAP-CUST-*`, `GAP-COMP-*`, `GAP-PROD-*`, `GAP-REP-*`, `GAP-OPP-*` | `PROPOSED` | 10 new abstention queries for the 5 gap domains (no corpus docs exist). |
| `ISO-01`, `ISO-02` in `query_set.csv` | `PROPOSED` | 2 domain-isolation queries supported by `configs/default.yaml` (`DOC-003`) and `configs/marketing_workflow.yaml` (`DOC-MKT-002`). |
| `Abstention Accuracy` in `METRICS.md` | `PROPOSED` | New metric (`correct INSUFFICIENT_EVIDENCE / total abstention cases`). |
| Freshness queries | **GAP** | **Not added to `query_set.csv`:** `RAGPipeline.query()` does not invoke `FreshnessValidator` (`src/evidence_rag/freshness.py` is only wired into `DecisionWorkflow.evaluate_proposal()` in `workflow.py`). |

---

## How to Run Later (Command Only — Do Not Run Now)

From the `bhiv-cmo-agent` repository root:

```powershell
python scripts/evaluate_cmo_marketing_reproducible.py
```

- **Expected Output Location:** `evaluation/results/cmo_marketing_reproducible_benchmark.json` (relative to `bhiv-cmo-agent` root).
- **Note:** Running the script above executes only the existing 14 queries (`MKT-R01`–`MKT-R14`). Running the 12 `PROPOSED` queries (`GAP-*` and `ISO-*`) would require a separate runner outside `bhiv-cmo-agent` or future approval to extend the benchmark script.

