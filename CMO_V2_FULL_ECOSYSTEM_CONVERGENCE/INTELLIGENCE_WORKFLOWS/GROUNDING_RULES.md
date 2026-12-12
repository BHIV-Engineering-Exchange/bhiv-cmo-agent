Produced: 2026-12-09. Status: PROPOSED draft. Not run. Not deployed. Baseline: 93b01c1.

# Grounding Rules for CMO Intelligence Workflows

Every intelligence workflow must enforce these rules:

1. **Every fact needs a citation:** Every item in `observed_facts` must cite a valid `document_id`, `chunk_id`, `quote`, and `char_offset` (`basis: "chunk"`).
2. **Inferences and assumptions are labelled:** Logical deductions go in `inference`; unverified conditions go in `assumptions`. Neither may be presented as an observed fact.
3. **Unknowns are listed, never filled:** Missing domain evidence, unconfirmed owners, or unavailable live feeds must be recorded in `unknowns` and never invented.
4. **Stale or missing evidence -> `INSUFFICIENT_EVIDENCE` with `confidence: null`:** If required evidence is missing or fails freshness SLA, the workflow must abstain with `status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`, and `recommendation: null`.
5. **Conflicting sources -> `CONFLICT_DETECTED`:** Contradictory policy/evidence documents must surface `status: "CONFLICT_DETECTED"` rather than silently picking one side.
6. **No number without a source:** Every metric, budget cap, or benchmark figure must trace to a retrieved document chunk or verified API response; synthetic/fixture numbers (`cmo_store.py`) must be badged `SIMULATED` and never used as real business evidence.
