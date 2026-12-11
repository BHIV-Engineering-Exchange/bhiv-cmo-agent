Produced: 2026-12-11. Status: PROPOSED draft. Results marked REPORTED were not run by Rupam.
> **Update (2026-12-11, `49d8fa1` / `be9678a`):** Pratik `REPORTED` that `be9678a` / `49d8fa1` fixed all 4 non-abstaining `26Q` queries (`GAP-CUST-02`, `GAP-COMP-02`, `GAP-PROD-02`, `GAP-REP-02`), achieving `243 passed in 13.16s` and `abstention_accuracy = 1.0` (`13/13 POD-12 PASS`, `VERIFIED NON-PRODUCTION` / `REPORTED`).

# Abstention Failure Analysis (`benchmark_26q_eval.json`)

## 1. Failing Queries (`REPORTED`, `benchmark_26q_eval.json`)

| Query ID | Domain | Expected Status | Returned Status | Confidence | Cited Doc IDs |
| --- | --- | --- | --- | --- | --- |
| `GAP-CUST-02` | `Customer` | `INSUFFICIENT_EVIDENCE` | `ANSWERED` | `UNKNOWN` (not in JSON) | `UNKNOWN` (not in JSON) |
| `GAP-COMP-02` | `Competitor` | `INSUFFICIENT_EVIDENCE` | `ANSWERED` | `UNKNOWN` (not in JSON) | `UNKNOWN` (not in JSON) |
| `GAP-PROD-02` | `Product/GTM` | `INSUFFICIENT_EVIDENCE` | `ANSWERED` | `UNKNOWN` (not in JSON) | `UNKNOWN` (not in JSON) |
| `GAP-REP-02` | `Reputation` | `INSUFFICIENT_EVIDENCE` | `ANSWERED` | `UNKNOWN` (not in JSON) | `UNKNOWN` (not in JSON) |
| `ISO-01` | `domain_isolation` | `ANSWERED` | `INSUFFICIENT_EVIDENCE` | `UNKNOWN` (not in JSON) | `UNKNOWN` (not in JSON) |

## 2. Confidence Range Overlap
`benchmark_26q_eval.json` does not record per-query `confidence` values, so whether the confidence ranges of correct `ANSWERED` queries and the 4 wrong `ANSWERED` queries overlap is **`UNKNOWN`**.

## 3. Relevant Code Locations (`src/evidence_rag/`)
- **Similarity floor:** `src/evidence_rag/retrieval.py:190` (`if top_score < self.config.evidence_sufficiency_floor: return False`)
- **Key-term coverage rule:** `src/evidence_rag/retrieval.py:200` (`if coverage < 0.28: return False` when `len(terms) >= 3`)
- **`PO-DEF-06` guard:** `src/evidence_rag/generation.py:77-84` (regex abstention for unbacked live-research phrases)

## 4. Options for Pratik and Rhugved (No Recommended Numbers)
1. **Tighten the existing floor or coverage rule:**
   - *Risk:* `ISO-01` (`ANSWERED` -> `INSUFFICIENT_EVIDENCE`) shows answerable queries can be lost, and tuning on the same 26 queries can overfit, so a separate held-out query set is needed.
2. **Add a per-domain guard following the `DEFECT-SEMANTIC-001` pattern:**
   - *Risk:* Rule-based and covers only listed domains.
3. **Accept and document the gap:**
   - *Outcome:* The `100%` `POD-12` abstention threshold stays unmet (`0.6923` `REPORTED`).

## 5. Decision Owners
- **Pratik Bhuwad:** Threshold (`POD-12`) and release acceptance.
- **Rhugved:** `src/` implementation.

## 6. What Rupam Will Not Do
- Rupam will **not** edit `src/` or invent a new retrieval system.
