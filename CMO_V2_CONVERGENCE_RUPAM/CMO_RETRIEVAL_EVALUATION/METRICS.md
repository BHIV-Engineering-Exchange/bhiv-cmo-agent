Baseline audited: main @ ba11463; re-checked on feat/cmo-v2-convergence-po @ 636a7bb, no code or data changes. Tests not run.

# CMO Retrieval Evaluation Metrics

All metric definitions below are locked **before** running any evaluation. Metrics 1–6 match `scripts/evaluate_cmo_marketing_reproducible.py` (`VERIFIED NON-PRODUCTION`); Metric 7 (`Abstention Accuracy`) is `PROPOSED`.

---

## 1. Recall@4
- **Plain-English Definition:** Out of all expected documents for a query, the fraction that appear in the top 4 retrieved chunks.
- **Scope:** Computed only on queries with non-empty `expected_docs` (`applicable_retrieval_queries`).
- **What it does NOT prove:** It does not prove the answer text is accurate, that irrelevant chunks were not also returned in the top 4, or that citations are valid.

## 2. Precision@4
- **Plain-English Definition:** Out of the top 4 retrieved chunks, the fraction that come from an expected document.
- **Scope:** Computed on `applicable_retrieval_queries`.
- **What it does NOT prove:** It does not prove all expected documents were found (one expected document appearing 4 times scores 1.0) or that the final answer used those chunks correctly.

## 3. MRR (Mean Reciprocal Rank)
- **Plain-English Definition:** Measures how high up in the top 4 results the first expected document appears (`1 / rank`, averaged across applicable queries). Rank 1 scores `1.0`; rank 2 scores `0.5`.
- **Scope:** Computed on `applicable_retrieval_queries`.
- **What it does NOT prove:** It does not prove multiple expected documents were retrieved or that the generated answer is grounded.

## 4. Status Accuracy
- **Plain-English Definition:** The fraction of all queries where the system's returned status (`ANSWERED`, `INSUFFICIENT_EVIDENCE`, `CONFLICT_DETECTED`) matches `expected_status`.
- **Scope:** Computed across all queries in the set.
- **What it does NOT prove:** It does not prove the retrieved passages or the wording inside the answer are factually right.

## 5. Domain Isolation
- **Plain-English Definition:** Checks whether a query in one domain avoids pulling chunks from an unrelated domain. In `scripts/evaluate_cmo_marketing_reproducible.py` (lines 91–96), it checks whether a Python query on the 26-doc default index leaks any marketing docs (`DOC-021..025`, `DOC-MKT-*`), scoring `1.0` if no leak and `0.0` if any leak occurs.
- **What it does NOT prove:** It does not prove isolation in the reverse direction (marketing queries not leaking tech docs) or isolation between CMO sub-domains (e.g., Brand vs. Channel).

## 6. Citation Validity
- **Plain-English Definition:** The fraction of generated `[DOC-ID:CHUNK-ID]` citations whose document and chunk IDs actually exist in the retrieved candidate pool (`valid_citations_total / max(citations_total, 1)`).
- **What it does NOT prove:** It does not prove the cited passage semantically supports the claim, nor does it catch un-cited claims. If zero citations are generated, the denominator defaults to `1`.

## 7. Abstention Accuracy (`PROPOSED`)
- **Plain-English Definition:** Out of all queries where the corpus lacks evidence (`expected_status == INSUFFICIENT_EVIDENCE`), the fraction where the system correctly abstains (`actual_status == INSUFFICIENT_EVIDENCE`). Formula: `correct INSUFFICIENT_EVIDENCE / total abstention cases`.
- **What it does NOT prove:** It does not prove the system answers valid questions well—a system that abstains on everything would score `1.0` on Abstention Accuracy.

