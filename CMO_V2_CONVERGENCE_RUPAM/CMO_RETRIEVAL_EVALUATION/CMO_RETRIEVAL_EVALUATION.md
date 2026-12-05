Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ a0fd8d3. Results below are REPORTED by Rhugved, not run by me. Status: PROPOSED draft.

# CMO Retrieval Evaluation (`CMO_RETRIEVAL_EVALUATION.md`)

---

## 1. Purpose and Scope

This document records the retrieval evaluation metrics, query sets, reported 14-query benchmark results, known limits, and open items for **CMO Agent V2**.

- **Results are reported, not run by me:** The 14-query results in Section 4 are taken from `Rhugved's message of 2026-12-04` and were not executed by Rupam.
- **Tests not run by me:** Automated `pytest` suites were not run in this audit (`UNKNOWN` runtime status at `a0fd8d3`).

---

## 2. Metrics

Definitions locked in `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/METRICS.md`:

| Metric | Status | Plain-English Definition | What It Does NOT Prove |
|---|---|---|---|
| **Recall@4** | `VERIFIED NON-PRODUCTION` | Fraction of expected documents for a query that appear in the top 4 retrieved chunks. | Does not prove the answer text is accurate, irrelevant chunks were excluded, or citations are valid. |
| **Precision@4** | `VERIFIED NON-PRODUCTION` | Fraction of the top 4 retrieved chunks that come from an expected document. | Does not prove all expected documents were found or that the final answer used them correctly. |
| **MRR (Mean Reciprocal Rank)** | `VERIFIED NON-PRODUCTION` | Measures how high up in the top 4 the first expected document appears (`1 / rank`, averaged across applicable queries). | Does not prove multiple expected documents were retrieved or that the answer is grounded. |
| **Status Accuracy** | `VERIFIED NON-PRODUCTION` | Fraction of all queries where `actual_status == expected_status` (`ANSWERED`, `INSUFFICIENT_EVIDENCE`, `CONFLICT_DETECTED`). | Does not prove the retrieved passages or the wording inside the answer are factually right. |
| **Domain Isolation** | `VERIFIED NON-PRODUCTION` | Checks whether a Python query on the 26-doc default index avoids leaking marketing docs (`DOC-021..025`, `DOC-MKT-*`). | Does not prove isolation in the reverse direction or between CMO sub-domains. |
| **Citation Validity** | `VERIFIED NON-PRODUCTION` | Fraction of generated `[DOC-ID:CHUNK-ID]` citations that exist in the retrieved candidate pool. | Does not prove the cited passage semantically supports the claim or that the right document was retrieved. |
| **Abstention Accuracy** | `PROPOSED` | `correct INSUFFICIENT_EVIDENCE / total abstention cases`. *(No result yet.)* | Does not prove the system answers valid questions well (always abstaining would score `1.0`). |

---

## 3. Query Sets

- **Existing on disk (`evaluation/questions.jsonl`):** `25` queries (`Q01`–`Q25`) targeting technical documents `DOC-001`–`DOC-020` and negative/boundary cases (`evaluation/README.md` still documents `22` queries). Zero CMO marketing domains covered.
- **Existing on disk (`scripts/evaluate_cmo_marketing_reproducible.py` L21–36):** `14` hardcoded CMO marketing queries (`MKT-R01`–`MKT-R14`, `11` retrieval-applicable + `1` Linear TV abstention + `1` conflict + `2` OOD/adversarial).
- **Proposed query additions (`CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv`):** `12` `PROPOSED` queries (not run):
  - `10` abstention queries across the `5` gap domains (`GAP-CUST-01/02`, `GAP-COMP-01/02`, `GAP-PROD-01/02`, `GAP-REP-01/02`, `GAP-OPP-01/02`), with `3` flagged as moderate/hard false-answer risk due to overlapping corpus title/topic words (`GAP-COMP-02`, `GAP-PROD-02`, `GAP-OPP-02`).
  - `2` domain-isolation queries (`ISO-01`, `ISO-02`).
- **Script limitation:** `scripts/evaluate_cmo_marketing_reproducible.py` has no query-file option today; `Rhugved's message of 2026-12-04` offered to add `--queries` and `--output` flags.

---

## 4. Reported Results for the 14 Queries

> **Status Label:** **reported by Rhugved, commit and folder not yet confirmed** (`UNKNOWN, requested from Rhugved (git rev-parse HEAD, git remote -v)`).  
> **Source:** `Rhugved's message of 2026-12-04`, `scripts/evaluate_cmo_marketing_reproducible.py`, `"commit 6136be38479fbff3b23680c549210922272a2235, Python 3.11.9, isolated .venv"`, folder in log paths: `...\Bhiv_Rhugved\CMO Agent\evidence-grounded-rag\...`.

| Field / Metric | Reported Value | Plain-Words Reading |
|---|---|---|
| `benchmark_type` | `REPRODUCIBLE_REPLACEMENT_14Q` | 14-query reproducible marketing benchmark |
| `timestamp` | `2026-12-04T04:38:08.701761+00:00` | UTC run timestamp |
| `corpus_fingerprint` | `df043f7b04f03920` | SHA-256 fingerprint of the marketing corpus |
| `total_queries` | `14` | Total queries evaluated |
| `applicable_retrieval_queries` | `11` | Queries with expected source documents |
| `mean_recall_at_4` | `1.0` | Every expected document appeared in the top 4 retrieved chunks |
| `mean_precision_at_4` | `0.5455` | About half of the top 4 slots came from expected docs; this is **expected** when most questions have only 1 or 2 correct documents out of 4 slots, and is not by itself a failure |
| `mrr` | `0.9394` | The first expected document appeared at rank 1 for almost every applicable query |
| `status_accuracy` | `1.0` | All 14 queries returned their expected status (`ANSWERED`, `INSUFFICIENT_EVIDENCE`, or `CONFLICT_DETECTED`) |
| `domain_isolation` | `1.0` | Python query on the 26-doc default index did not leak marketing docs |
| `citation_validity_rate` | `1.0` | Every generated citation existed in the retrieved candidate pool |

*(The `historical_unverified_claim` block in the script output is an old unverified claim and is excluded from results.)*

---

## 5. Limits

- **Small set & small corpus:** Only `14` queries (`11` retrieval) against a `4`-document marketing corpus (`data/marketing_corpus/manifest.json`: `DOC-MKT-001`–`DOC-MKT-004`).
- **Citation validity vs. retrieval relevance:** `citation_validity_rate` only checks that a cited chunk was in the retrieved pool; it does not prove the right document was retrieved (Recall and MRR measure that).
- **Five unmeasured CMO domains:** Nothing is measured in the 14 queries for **Customer**, **Competitor**, **Product/GTM**, **Reputation**, or **Opportunity/Threat**.
- **No freshness test:** None of the 14 queries test `FreshnessValidator` (`src/evidence_rag/freshness.py`), because `RAGPipeline.query()` does not call it (`GAP-15`). Update: per Rhugved (2026-12-04, commit 12fa5a4) the /query route now calls it through workflow.check_corpus_freshness(); not verified by me, and still not covered by the 14 queries.
- **Not production readiness:** These local deterministic scores are not a claim about staging or production readiness.

---

## 6. Failures and Known Issues

- **25 vs. 22 query mismatch:** `evaluation/questions.jsonl` has `25` queries (`Q01`–`Q25`), while `evaluation/README.md` still states `22` (`Q01`–`Q22`).
- **Tracked file overwrite:** `scripts/evaluate_cmo_marketing_reproducible.py` (L121–122) overwrites the tracked file `evaluation/results/cmo_marketing_reproducible_benchmark.json` when run (`Rhugved's message of 2026-12-04` notes he restored it with `git checkout` afterwards).
- **Unconfirmed checkout:** Folder (`...\Bhiv_Rhugved\CMO Agent\evidence-grounded-rag\...`) and commit (`6136be38479fbff3b23680c549210922272a2235`) are `UNKNOWN, requested from Rhugved (git rev-parse HEAD, git remote -v)`.

---

## 7. How to Reproduce

Run **the existing command** targeting `scripts/evaluate_cmo_marketing_reproducible.py` from the repository root.

> **Warning:** Running this script overwrites the tracked repository file `evaluation/results/cmo_marketing_reproducible_benchmark.json`.

---

## 8. Open Items by Owner

- **Rhugved:**
  - Confirm checkout folder and commit (`git rev-parse HEAD`, `git remote -v`).
  - Add `--queries` and `--output` flags to `scripts/evaluate_cmo_marketing_reproducible.py` (`Rhugved's message of 2026-12-04`).
  - Run the `12` `PROPOSED` queries in `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv`.
  - **Freshness on /query (QUESTIONS.md #1, GAP-15):** Open question was whether freshness is evaluated by DecisionWorkflow or RAGPipeline. Update: answered by Rhugved on 2026-12-04 (commit 12fa5a4: POST /api/v1/query now calls FreshnessValidator through workflow.check_corpus_freshness()); not verified by me. The 14 queries do not test it.
- **Pratik:**
  - Confirm minimum pass/fail score thresholds (`CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/QUESTIONS.md` #2) and evaluation generation mode (`mock` vs. `groq`/`gemini`, #4).
- **Rupam:**
  - Update this evaluation report after the `12` `PROPOSED` queries are run and folder/commit confirmation is received.

---

## 9. Evidence Index

- `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/METRICS.md`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/query_set.csv`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/README.md`
- `CMO_V2_CONVERGENCE_RUPAM/CMO_RETRIEVAL_EVALUATION/QUESTIONS.md`
- `scripts/evaluate_cmo_marketing_reproducible.py`
- `evaluation/README.md`
- `evaluation/questions.jsonl`
- `evaluation/results/cmo_marketing_reproducible_benchmark.json`
- `data/marketing_corpus/manifest.json`
- `src/evidence_rag/freshness.py`
- `Rhugved's message of 2026-12-04`

## Rupam run, 5 Dec 2026 (VERIFIED NON-PRODUCTION)

- Environment: separate local clone at `5b2bb14`, Python 3.11, Windows. Exit code 0.
- Script: `scripts/evaluate_cmo_marketing_reproducible.py` (`configs/marketing_workflow.yaml`; isolation check uses `configs/default.yaml`).
- Corpus fingerprint: `df043f7b04f03920`. 14 queries, 11 retrieval-applicable.
- Recall@4 1.0 (threshold >= 0.90: pass). Precision@4 0.5455 (reported). MRR 0.9394.
- Citation validity 1.0 (threshold 100%: pass). Status accuracy 1.0 (14/14).
- Abstention: 3/3 (MKT-R10, R13, R14), threshold 100%: pass.
- Domain isolation: no leak seen in either direction on the queries tested.
- Aggregate scores match those reported by Rhugved.
- Evidence: `eval_run_rupam_2026-12-05.txt`, `eval_results_rupam_2026-12-05.json`.

### Limitations

- Small set. The 12 proposed abstention and isolation queries were not run (GAP-17).
- Python-to-marketing isolation rests on one query, and the check omits the `DOC-026` prefix.
- Marketing-to-Python isolation passes on a marketing-only index, so it is not a strong test.
