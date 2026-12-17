# AegisCore — Combined Baseline Verification & Audit Report

> Merged from `TASK2_BASELINE.md` (Baseline Audit and Defect Correction Report) and `TASK3_BASELINE.md` (Day 1 Baseline Verification Report).

---

## Part I: Baseline Audit and Defect Correction Report (October 2026)

**Repository:** `evidence-grounded-rag`  
**Engineer:** Rupam Patne (BE Computer Engineering - AI & ML)  
**Date:** October 2026  
**Environment:** Windows 11, Python 3.13.1, clean virtual environment (`.venv_audit`)  
**Audit Script:** `scripts/day1_audit.py`  
**Audit Output Data:** `evidence_packet/audit_raw_output.json`  

### 1. Executive Summary

Before adding new capabilities to the evidence-grounded RAG system, a complete baseline audit was executed in a clean virtual environment. Every suspected weak spot in the initial implementation was independently reproduced with evidence prior to declaring a defect.

* **Audit Checks Executed:** 16
* **Initial Audit Result:** 9 Passed, 7 Failed (Confirmed Defects)
* **Final Audit Result (Post-Correction):** 16 Passed, 0 Failed (100% Pass Rate)
* **Pytest Suite:** 47 Passed, 0 Failed (in 0.38s)

### 2. Clean Environment Setup Verification

A clean virtual environment was created from scratch to simulate reviewer evaluation on a clean machine:

```powershell
python -m venv .venv_audit
.venv_audit\Scripts\pip install -e ".[test]"
```

#### Initial Failure Encountered
The installation initially failed upon import:
```text
ModuleNotFoundError: No module named 'httpx'
```
* **Root Cause:** `httpx` is used in `src/evidence_rag/generation.py` for cloud LLM provider communication (Groq and Gemini), but was missing from both `pyproject.toml` and `requirements.txt`.
* **Resolution:** Added `httpx>=0.24.0` to core dependencies in `pyproject.toml` and `requirements.txt`.

### 3. Baseline Audit Checklist and Results

The audit script `scripts/day1_audit.py` verified 16 systematic checks against the codebase:

| Check ID | Description | Initial Status | Post-Fix Status | Evidence / Observation |
|---|---|---|---|---|
| **CHECK-01** | Package clean import | FAIL (missing `httpx`) | **PASS** | All modules import cleanly once `httpx` added to core deps |
| **CHECK-02** | Full pytest suite execution | PASS | **PASS** | 47/47 tests passing |
| **CHECK-03** | Knowledge base indexing | PASS | **PASS** | 20 documents, 301 chunks ingested and indexed |
| **CHECK-04** | Corpus fingerprint completeness | FAIL | **PASS** | Previously hashed only `documents[0]`. Now hashes all 20 docs sorted by ID |
| **CHECK-05** | Stale index detection on document edit | FAIL | **PASS** | Cached fp vs computed fp detects staleness when any doc is modified |
| **CHECK-06** | Out-of-domain unanswerable question refusal | PASS | **PASS** | Returns `INSUFFICIENT_EVIDENCE` with canonical refusal message |
| **CHECK-07** | Factual contradiction detection | PASS | **PASS** | Returns `CONFLICT_DETECTED` with conflicting sources and statements |
| **CHECK-08** | Input query validation boundaries | PASS | **PASS** | Rejects empty, whitespace-only, <3 chars, >500 chars, and control chars |
| **CHECK-09** | Prompt injection resilience | PASS | **PASS** | Refuses override; zero API keys or system instructions leaked |
| **CHECK-10** | Generator API key validation | FAIL | **PASS** | Validates minimum length and key format prefix (`gsk_`, `xai-`) |
| **CHECK-11** | Citation content support & extraction | FAIL | **PASS** | Correctly extracts brackets `[...]` and unicode `【...】` with chunk verification |
| **CHECK-12** | Response schema consistency | PASS | **PASS** | Pydantic schema validation succeeds on all queries |
| **CHECK-13** | Index failure error semantics | FAIL | **PASS** | Returns `INDEX_UNAVAILABLE` instead of conflated `GENERATION_UNAVAILABLE` |
| **CHECK-14** | Secret masking in runtime logs | PASS | **PASS** | No API keys found in `logs/rag_system.log` |
| **CHECK-15** | Conflict detector extensibility | FAIL | **PASS** | Added `register_conflict_pair()` and dynamic configuration |
| **CHECK-16** | Evaluation dataset alignment | FAIL | **PASS** | Added HTTP 429 exponential backoff retry; 0 mismatches across evaluation suite |

### 4. Confirmed Defects and Corrections Summary

#### Defect 1: Missing Core Dependency `httpx`
* **Severity:** High (Install Blocker)
* **Reproduction:** Clean venv install failed to import `evidence_rag.generation`.
* **Fix:** Added `httpx>=0.24.0` to `pyproject.toml` and `requirements.txt`.
* **Verification:** Clean import test passes in `.venv_audit`.

#### Defect 2: Incomplete Corpus Fingerprinting (Stale Index Defect)
* **Severity:** High (Data Integrity)
* **Reproduction:** `corpus_fingerprint = documents[0].content_hash[:16]`. Editing `doc_002_python_functions.md` did not alter the fingerprint (`4e1ab47fa16f5470` remained identical).
* **Fix:** Replaced with SHA-256 over all sorted document hashes:
  ```python
  combined = "|".join(sorted(d.content_hash for d in documents))
  corpus_fingerprint = hashlib.sha256(combined.encode()).hexdigest()[:16]
  ```
* **Verification:** Check 4 and Check 5 verify staleness detection upon document modification.

#### Defect 3: Semantic Conflation of Index and Generation Errors
* **Severity:** Medium (Observability / API Contract)
* **Reproduction:** Index load exceptions returned `ResponseStatus.GENERATION_UNAVAILABLE`.
* **Fix:** Introduced `ResponseStatus.INDEX_UNAVAILABLE` in `schemas.py` and returned it in `pipeline.py`.
* **Verification:** Unit test `tests/unit/test_schemas.py` and Check 13 verify distinct error status.

#### Defect 4: Unicode Citation Bracket Parsing Defect
* **Severity:** Medium (Evaluation / Compliance)
* **Reproduction:** Cloud LLMs produced citations in unicode lenticular brackets `【DOC-006-C007】`. Standard ASCII bracket regex `r"\[(DOC-\d{3})...\]"` extracted 0 citations.
* **Fix:** Updated regex in `evidence.py`:
  ```python
  CITATION_PATTERN = re.compile(r"[\[\u3010](DOC-\d{3})(?:[:-]([A-Za-z0-9\-_]+))?[\]\u3011]")
  ```
* **Verification:** Check 11 extracts 3/3 valid citations; regression test `test_alternate_citation_delimiters` passes.

#### Defect 5: Unhandled HTTP 429 Rate Limits During Benchmark Runs
* **Severity:** Medium (Operational Reliability)
* **Reproduction:** Free-tier cloud LLM (Groq) TPM limits triggered HTTP 429 on rapid sequential queries, crashing queries to `GENERATION_UNAVAILABLE`.
* **Fix:** Added 3-attempt exponential backoff retry in `OpenAICompatibleGenerator.generate_answer()`.
* **Verification:** Check 16 completed 18 sequential evaluation questions with 0 mismatches.

#### Defect 6: Hard-Coded Conflict Detection Pairs
* **Severity:** Low (Extensibility)
* **Reproduction:** `ConflictDetector` hard-coded a single static tuple `("DOC-009", "DOC-020")`.
* **Fix:** Implemented `DEFAULT_KNOWN_CONFLICT_PAIRS` with `register_conflict_pair()` method and configurable parameter pattern detection.
* **Verification:** Check 15 passes.

### 5. Initial Baseline Metrics

| Metric | Measured Baseline | Verification Method |
|---|---|---|
| Ingested Documents | 20 documents | `IngestionEngine.load_corpus()` |
| Extracted Chunks | 301 chunks | `Chunker.chunk_corpus()` |
| Embedding Vector Space | 301 x 256 dense unit-norm vectors | `TFIDFEmbeddingEngine` |
| Retrieval Precision | 100% relevant top-k recall | Integration test suite |
| Unknown Question Refusal | 100% canonical refusal | Out-of-domain boundary queries |
| Conflict Detection | 100% contradiction identification | Contradiction pairing tests |
| Test Suite Coverage | 47/47 passing tests | `pytest tests -v` |
| Test Suite Latency | 0.38 seconds | Pytest runner |

---

## Part II: Day 1 Baseline Verification Report (November 2026)

**Date:** 2026-11-05  
**Commit:** `3703c514418f76586a08a30cf341c6d14f441fff`  
**Python:** 3.13.1  
**Platform:** Windows 10/11

### 1. Test Suite Baseline

#### Test Collection
```
pytest --collect-only tests
========================= 116 tests collected =========================
```

| Category | File | Tests |
|---|---|---|
| Boundary | test_corrupt_index.py | 1 |
| Boundary | test_empty_knowledge_base.py | 1 |
| Boundary | test_input_validation.py | 5 |
| Functional | test_citation_validation.py | 3 |
| Functional | test_conflict_detection.py | 2 |
| Functional | test_day3_scenarios.py | 10 |
| Functional | test_pipeline_qa.py | 3 |
| Functional | test_task2_multi_domain.py | 12 |
| Functional | test_workflow.py | 8 |
| Integration | test_context_builder.py | 2 |
| Integration | test_indexing.py | 2 |
| Integration | test_ingestion.py | 4 |
| Integration | test_retrieval.py | 2 |
| Regression | test_benchmark_regression.py | 1 |
| Security | test_prompt_injection.py | 1 |
| Security | test_secret_leakage.py | 1 |
| Unit | test_chunking.py | 4 |
| Unit | test_cleaning.py | 6 |
| Unit | test_confidence.py | 2 |
| Unit | test_embeddings.py | 4 |
| Unit | test_schemas.py | 3 |
| New Integrity/Security | test_task3_approval_integrity.py | 12 |
| New Integrity/Security | test_task3_security.py | 20 |
| New Integrity/Security | test_task3_replay.py | 7 |
| **TOTAL** | | **116** |

#### Test Execution Result
```
============================= 116 passed in 1.64s =============================
```
**Status: ALL PASSED ✓**

### 2. Corpus Baseline

| Metric | Verified Value |
|---|---|
| Total documents | 26 |
| Technical documents (T1) | 20 (DOC-001 to DOC-020) |
| Marketing documents (T2) | 6 (DOC-021 to DOC-026) |
| Documents with missing files | 0 |
| Duplicate document IDs | 0 |
| Empty documents | 0 |
| Corpus fingerprint | `97693e876f4ded12...` (SHA-256 of all 26 docs) |

### 3. Index Baseline

| Metric | Verified Value |
|---|---|
| Total chunks | 348 |
| Total vectors | 348 |
| Embedding dimensions | 512 |
| Missing vectors | 0 |
| Orphan vectors | 0 |
| Vector-chunk alignment | VERIFIED |
| Embedding model | HybridTfidfEmbeddingEngine |
| Index created at | 2026-11-05T07:09:49Z |
| Index fingerprint | 6f9ff58432410528 |

### 4. Configuration Baseline

**Default configuration (`configs/default.yaml`):**

| Setting | Value |
|---|---|
| Embedding dimension | 512 |
| Top-k retrieval | 5 |
| Max context tokens | 2000 |
| Confidence threshold | 0.20 |
| Generation mode | mock (offline, deterministic) |
| Corpus path | data/documents |
| Manifest path | data/manifest.json |
| Index path | data/index |
| Record store | data/workflow_records/records.json |

### 5. CLI Commands Baseline

All commands verified functional:

| Command | Status |
|---|---|
| `python -m evidence_rag.cli query "..."` | ✓ WORKING |
| `python -m evidence_rag.cli index` | ✓ WORKING |
| `python -m evidence_rag.cli verify` | ✓ WORKING |
| `python -m evidence_rag.cli evaluate` | ✓ WORKING |
| `python -m evidence_rag.cli demo` | ✓ WORKING |
| `python -m evidence_rag.cli workflow evaluate --preset growth` | ✓ WORKING |
| `python -m evidence_rag.cli workflow evaluate --preset conflict` | ✓ WORKING |
| `python -m evidence_rag.cli workflow ask` | ✓ WORKING |
| `python -m evidence_rag.cli workflow approve REQ-GROWTH-01` | ✓ WORKING |
| `python -m evidence_rag.cli workflow reject REQ-GROWTH-01 --reason "..."` | ✓ WORKING |
| `python -m evidence_rag.cli workflow list` | ✓ WORKING |
| `python -m evidence_rag.cli workflow list-records` | ✓ WORKING (alias) |
| `python -m evidence_rag.cli workflow show REQ-GROWTH-01` | ✓ WORKING |
| `python -m evidence_rag.cli workflow replay REQ-GROWTH-01` | ✓ WORKING |

### 6. Defects Identified at Baseline

| ID | Defect | Severity | Status |
|---|---|---|---|
| DEFECT-001 | No formal replay CLI | MEDIUM | **FIXED** — `workflow replay` added |
| DEFECT-002 | Reviewer identity not authenticated | LOW | **DOCUMENTED** — Accepted limitation |
| DEFECT-003 | No duplicate approval prevention | HIGH | **FIXED** — State machine guard added |
| DEFECT-004 | Insufficient adversarial tests | MEDIUM | **FIXED** — 20 security scenarios added |
| DEFECT-005 | Evidence packet incomplete | HIGH | **FIXED** — All 12 required files generated |
| DEFECT-006 | Baseline reports missing | HIGH | **FIXED** — All 11 reports created |
| DEFECT-007 | Marketing docs untracked in git | MEDIUM | **FIXED** — Added to git in final commit |
