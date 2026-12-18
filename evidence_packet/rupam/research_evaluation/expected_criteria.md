# Expected Acceptance Criteria (`POD-12` & `v1.1.1`)

- **Abstention Accuracy:** `100%` (missing evidence must return `INSUFFICIENT_EVIDENCE` with `confidence: null` and empty `evidence_ids` / `retrieved_evidence`)
- **Mean Recall@4:** `>= 90%`
- **Citation Structural Validity:** `100%`
- **Bidirectional Domain Isolation (`ISO-02`):** `100%`
- **Epistemic Separation:** `observed_facts`, `retrieved_evidence`, `provenance`, `freshness`, `inference`, `assumptions`, `unknowns`, `risks`, `recommendation`, and `limitations` strictly separated per `cmo.intelligence_output.v1.1.1`.
