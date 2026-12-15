Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 636a7bb, no code or data changes. Tests not run.

# Open Questions (`UNKNOWN` / Undecided from Files)

1. **Freshness Evaluation Path (`GAP`):** `FreshnessValidator` (`src/evidence_rag/freshness.py`) is only called inside `DecisionWorkflow.evaluate_proposal()` (`src/evidence_rag/workflow.py` line 230), not inside `RAGPipeline.query()` (`src/evidence_rag/pipeline.py`). Should freshness evaluation be tested against `DecisionWorkflow` instead of the retrieval QA benchmark?
2. **Pass/Fail Thresholds (`UNKNOWN`):** No file in `evaluation/` or `scripts/` defines the minimum acceptable threshold for `Abstention Accuracy`, `Mean Recall@4`, or `Mean Precision@4` for Phase 1 sign-off. What minimum scores are required?
3. **Domain Isolation Direction (`UNKNOWN`):** `scripts/evaluate_cmo_marketing_reproducible.py` checks only that a Python query (`configs/default.yaml`) does not leak `DOC-021..025` / `DOC-MKT-*`. Should `ISO-02` also verify that marketing queries on `configs/default.yaml` do not pull `DOC-001..020`, or only test `configs/marketing_workflow.yaml`?
4. **Generation Mode (`UNKNOWN`):** `scripts/evaluate_cmo_marketing_reproducible.py` uses `configs/marketing_workflow.yaml` (mock/deterministic mode). Should future runs also be evaluated under `groq` or `gemini` modes?
5. **Running the 12 `PROPOSED` Queries:** Should a read-only runner script be created inside `cmo_intelligence\work\CMO_RETRIEVAL_EVALUATION\` to run all 26 rows of `query_set.csv` against `RAGPipeline` without modifying `bhiv-cmo-agent`?

