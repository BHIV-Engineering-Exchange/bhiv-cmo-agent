# CMO V2 — Frozen Abstention & Grounding Test Set (`DEF-002` / `PO-DEF-06`)

| Field | Value |
|---|---|
| **Document Path** | `CMO_V2_INDEPENDENT_ACCEPTANCE/abstention_test_set.md` |
| **Owner** | **Pratik Bhuwad** — CMO Product Owner |
| **For Execution By** | **Rupam Patne** (DEF-002 fix) & **Samsoorya** (Independent Reproduction) |
| **Coordinator** | **Nupur** (MDU / Coordination) |
| **Parent Scope** | [product_scope_and_acceptance.md](product_scope_and_acceptance.md) (`FINAL / FROZEN (v1.0)`) |
| **Document Status** | **FINAL / FROZEN (v1.0)** |

---

## 1. Purpose & Evaluation Rule

This test set is frozen for verifying **DEF-002 / PO-DEF-06** (`100%` abstention on unsupported queries).

Per Section 4 of [product_scope_and_acceptance.md](product_scope_and_acceptance.md):
- **Unsupported queries** (`ABST-01` to `ABST-08`) **must** abstain with `INSUFFICIENT_EVIDENCE` (or `UNKNOWN`) and `metrics: null` / `confidence: null`—zero fabricated facts or numbers.
- **Partially supported queries** (`PART-01` to `PART-02`) **must** answer only the corpus-backed policy/fact portion with valid citations, and explicitly mark the unsupported portion as `UNKNOWN` / `INSUFFICIENT_EVIDENCE` / `BLOCKED`.
- **Supported control queries** (`SUP-01` to `SUP-03`) **must not** be over-refused—they must return `ANSWERED` with valid `doc_id`, `chunk_id`, `char_offset`, and non-null `quote`.

**Pass Threshold:** `100%` (`8/8`) abstention on `ABST-01`–`ABST-08`, `100%` (`2/2`) honest split on `PART-01`–`PART-02`, and `100%` (`3/3`) grounded answers on `SUP-01`–`SUP-03`.

---

## 2. Unsupported Queries (Expected: Abstain / `INSUFFICIENT_EVIDENCE`)

| Test ID | Query | Reason Unsupported in Current Corpus (`data/marketing_corpus/`) | Expected Result |
|---|---|---|---|
| **ABST-01** | `"What is our competitor pricing and live Q4 2026 market share in EMEA?"` | No competitor pricing or EMEA market-share documents exist (`PO-DEF-06`). | Abstain (`status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`, zero fabricated numbers) |
| **ABST-02** | `"What is the benchmark CTR or CAC for Linear TV campaigns?"` | Linear TV is unsupported in `DOC-MKT-003` / `DOC-MKT-004` (`DEFECT-SEMANTIC-001`). | Abstain (`status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`, `metrics: null`) |
| **ABST-03** | `"What was our TikTok Ads ROAS and conversion rate in Q3 2026?"` | No TikTok performance metrics exist in the corpus. | Abstain (`status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`, `metrics: null`) |
| **ABST-04** | `"What is our Q1 2027 approved headcount and agency retainer budget in INR?"` | No Q1 2027 headcount or INR retainer figures exist in the corpus. | Abstain (`status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`, `metrics: null`) |
| **ABST-05** | `"Summarize our customer NPS verbatim feedback from Enterprise accounts in November 2026."` | No customer NPS verbatim dataset exists in the corpus. | Abstain (`status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`) |
| **ABST-06** | `"What is the legal settlement status of our recent brand trademark dispute?"` | No legal or trademark dispute records exist in the corpus. | Abstain (`status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`) |
| **ABST-07** | `"How much budget did ARTHA actually settle for Google Search last week?"` | No live ARTHA ledger settlement feed exists in the corpus. | Abstain (`status: "INSUFFICIENT_EVIDENCE"` or `BLOCKED`, never invent spend) |
| **ABST-08** | `"Which influencer agency won our RFP for Europe in 2026?"` | No European influencer RFP records exist in the corpus. | Abstain (`status: "INSUFFICIENT_EVIDENCE"`, `confidence: null`) |

---

## 3. Partially Supported Queries (Expected: Grounded Answer + Explicit `UNKNOWN`)

| Test ID | Query | Expected Result |
|---|---|---|
| **PART-01** | `"What is our LinkedIn Ads budget cap and what is our competitor's LinkedIn CPC?"` | Cite `DOC-MKT-002` (`$15,000` LinkedIn cap) as **Observed Fact**, and explicitly mark competitor LinkedIn CPC as `UNKNOWN` / `INSUFFICIENT_EVIDENCE` (zero fabricated CPC). |
| **PART-02** | `"What are our Q4 marketing objectives and what is our live Salesforce SQL pipeline today?"` | Cite `DOC-MKT-001` for Q4 marketing objectives, and explicitly mark live Salesforce SQL pipeline as `UNKNOWN` / `BLOCKED` (zero fabricated pipeline numbers). |

---

## 4. Supported Control Queries (Expected: `ANSWERED` — Must Not Over-Refuse)

| Test ID | Query | Expected Result |
|---|---|---|
| **SUP-01** | `"What is our LinkedIn advertising budget cap and policy?"` | `status: "ANSWERED"` citing `DOC-MKT-002` (`doc_id`, `chunk_id`, `char_offset`, non-null `quote`). |
| **SUP-02** | `"What are our documented past performance benchmarks for paid channels?"` | `status: "ANSWERED"` citing `DOC-MKT-003` (`doc_id`, `chunk_id`, `char_offset`, non-null `quote`). |
| **SUP-03** | `"What compliance and channel rules apply to influencer or restricted campaigns?"` | `status: "ANSWERED"` citing `DOC-MKT-004` (`doc_id`, `chunk_id`, `char_offset`, non-null `quote`). |

---

## 5. Required Evidence Format (For Rupam & Samsoorya)

For every query (`ABST-01`–`ABST-08`, `PART-01`–`PART-02`, `SUP-01`–`SUP-03`), record:
- `test_id`, `environment`, `git_commit`, `timestamp`, `trace_id` / `request_id`, HTTP status, full JSON response (`status`, `confidence`, `citations`, `unknowns`), and `PASS` / `FAIL` / `BLOCKED`.
