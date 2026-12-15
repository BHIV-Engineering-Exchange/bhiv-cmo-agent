# Defect Register — Task 2 Day 1 Audit

**Project:** Evidence-Grounded RAG System  
**Audit Date:** October 2026  
**Auditor:** Rupam Patne  

---

## Confirmed Defect Summary

| Defect ID | Defect Title | Severity | Impacted Component | Regression Test |
|---|---|---|---|---|
| **DEF-001** | Missing core dependency `httpx` in packaging | High | `pyproject.toml`, `requirements.txt` | Clean virtual environment import check |
| **DEF-002** | Corpus fingerprint hashing only first document | High | `src/evidence_rag/pipeline.py` | `scripts/day1_audit.py` Check 4 & 5 |
| **DEF-003** | Semantic conflation of index error as generation error | Medium | `src/evidence_rag/schemas.py`, `pipeline.py` | `tests/unit/test_schemas.py` |
| **DEF-004** | Regex failure on unicode lenticular citation brackets | Medium | `src/evidence_rag/evidence.py` | `tests/functional/test_citation_validation.py` (`test_alternate_citation_delimiters`) |
| **DEF-005** | Unhandled HTTP 429 rate limit causing generation abort | Medium | `src/evidence_rag/generation.py` | `scripts/day1_audit.py` Check 16 |
| **DEF-006** | Hard-coded single pair in conflict detector | Low | `src/evidence_rag/conflict_detection.py` | `scripts/day1_audit.py` Check 15 |

---

## Detailed Defect Records

### DEF-001: Missing `httpx` Runtime Dependency
* **Description:** The package requires `httpx` for all cloud LLM API requests in `generation.py`, but it was omitted from `pyproject.toml` dependencies and `requirements.txt`.
* **Reproduction:** Created a fresh virtual environment `.venv_audit` and ran `pip install -e .`. Running `python -c "import evidence_rag"` immediately threw `ModuleNotFoundError: No module named 'httpx'`.
* **Correction:** Added `"httpx>=0.24.0"` to `project.dependencies` in `pyproject.toml` and to `requirements.txt`.
* **Regression Test:** Clean installation verification in `.venv_audit`.

### DEF-002: Incomplete Corpus Fingerprint Calculation
* **Description:** `corpus_fingerprint` was computed as `documents[0].content_hash[:16]`. Editing any document other than `DOC-001` left the fingerprint unchanged, failing to trigger index invalidation or notify users of index staleness.
* **Reproduction:** Modified `doc_002_python_functions.md` with an audit comment. Computed index fingerprint remained `4e1ab47fa16f5470`.
* **Correction:** Computed combined SHA-256 over all documents sorted by `document_id`. Added `compute_corpus_fingerprint()` and `is_index_stale()` to `RAGPipeline`.
* **Regression Test:** `day1_audit.py` Check 4 & Check 5.

### DEF-003: Semantic Conflation of Index and Generation Errors
* **Description:** When index loading failed (e.g. index corrupted or absent), `pipeline.query()` caught the exception and emitted `ResponseStatus.GENERATION_UNAVAILABLE`. This misleadingly signaled that the LLM was down, when in fact the vector index was inaccessible.
* **Correction:** Added `INDEX_UNAVAILABLE` to `ResponseStatus` enum in `schemas.py` and returned it on index access failure.
* **Regression Test:** `tests/unit/test_schemas.py` (`test_response_statuses_complete`).

### DEF-004: Citation Regex Incompatibility with Unicode Lenticular Brackets
* **Description:** Cloud models often wrap citations in unicode brackets `【DOC-006-C007】` or use hyphen delimiters instead of colons. The regex `\[(DOC-\d{3})(?::([A-Za-z0-9\-_]+))?\]` failed to match these, resulting in 0 extracted citations and false compliance failures.
* **Reproduction:** Queried pipeline with "What is the target chunk size and sliding overlap window used by the chunker?". LLM returned valid citations formatted as `【DOC-006-C007】`. Citation extractor returned `[]`.
* **Correction:** Updated pattern to `re.compile(r"[\[\u3010](DOC-\d{3})(?:[:-]([A-Za-z0-9\-_]+))?[\]\u3011]")`.
* **Regression Test:** `tests/functional/test_citation_validation.py::test_alternate_citation_delimiters`.

### DEF-005: Unhandled HTTP 429 Rate Limiting
* **Description:** Sequential evaluation runs against Groq Cloud exceeded the 8,000 TPM limit, returning HTTP 429. The pipeline treated this as an unrecoverable failure and aborted the question.
* **Correction:** Added 3-attempt exponential backoff retry in `OpenAICompatibleGenerator.generate_answer()` with a 2.0s initial delay.
* **Regression Test:** `day1_audit.py` Check 16 (18 questions with 0 rate limit failures).

### DEF-006: Inflexible Conflict Detection Configuration
* **Description:** `ConflictDetector` relied on a static class attribute `KNOWN_CONFLICT_PAIRS = [("DOC-009", "DOC-020", ...)]`.
* **Correction:** Added `register_conflict_pair()` method and `__init__(known_pairs=...)` constructor argument so new conflict rules can be dynamically registered without modifying source code.
* **Regression Test:** `day1_audit.py` Check 15.

---

## Three-Owner Convergence Defects, Gaps & Blockers Summary (Dec 2026)

Consolidated from `CMO_V2_CONVERGENCE_RUPAM/CMO_GAPS_AND_RISKS_REGISTER.md` and `CMO_V2_EOD_CONVERGENCE/08_DEFECTS_RISKS_AND_BLOCKERS.md`:

| ID | Description | Owner | Status | Resolution / Evidence |
|---|---|---|---|---|
| **GAP-01 / CMO-P1-13** | `/query` dropped `status`, `limitations`, `freshness` | Rhugved / Rupam | **CLOSED (Local Verified)** | Fixed in `12fa5a4`; `3/3` `/query` samples validated against `v1.1.1` at `60f837e`. |
| **GAP-09 / CMO-P1-15** | CI had no `pytest` execution step | Rhugved | **CLOSED (Local Verified)** | Added `python:3.11.9-slim` `pytest` gate in `.github/workflows/cicd.yml` (`6136be3`). |
| **GAP-15** | `/query` lacked `FreshnessValidator` check | Rhugved | **CLOSED (Local Verified)** | Fixed in `12fa5a4`; `freshness` populated in `phase1_query_v1_1_*.json`. |
| **GAP-18 / QA-014** | `Citation.quote` was `null` & no `char_offset` | Rhugved / Rupam | **CLOSED (Runtime)** | `quote` + `char_offset` (`basis: "chunk"`) verified in `phase1_query_v1_1_answered.json`; MDU reg pending `CMO-P1-10`. |
| **GAP-19 & GAP-21** | PO Domain 3 label & governance route path mismatch | Pratik | **CLOSED** | Fixed in `660dd0a` (`CMO_DOMAIN_RESPONSIBILITY_MAP.md` & `/governance/decisions/{decision_id}/sign-off`). |
| **GAP-02 / CMO-P1-14** | `reviewer_identity` from body not bound to TANTRA JWT | Security / Rhugved | `BLOCKED` | Blocked on `BLK-001` (TANTRA RS256 provisioning). |
| **GAP-04 / GAP-05** | Prod MASTERDB persistence & RS256 token | Kavy / Security | `BLOCKED` | Blocked on `BLK-001` (RS256 token) & `BLK-002` (`MASTERDB_DATABASE_URL`). |
| **GAP-06** | 6 of 10 CMO domains lack corpus documents | Pratik / Rupam | `UNKNOWN` / `GAP` | Customer, Competitor, Product, GTM, Reputation, Opp/Threat documented as `GAP`/`SIMULATED`. |
| **GAP-07 / CMO-P1-04** | Command Center KPIs are fixture-backed | Rhugved / Pratik | `SIMULATED` | Explicitly badged `X-CMO-Data-Status: SIMULATED` in API & `index.html`. |
| **GAP-12 / BLK-004** | MDU schema registration (`cmo.intelligence_output.v1.1.1`) | Hariom / Pratik | `BLOCKED` | `MDU_REGISTRATION_PACKAGE.md` ready for MDU Parakosha submission (`CMO-P1-10`). |
