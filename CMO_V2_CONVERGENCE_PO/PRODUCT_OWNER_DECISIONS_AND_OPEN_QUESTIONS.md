# Product Owner Decisions & Open Questions (`PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md`)

| Field | Value |
|---|---|
| **Document ID** | `CMO-PO-08` |
| **Version** | `2.0.0` |
| **Owner** | Pratik Bhuwad — CMO Product Owner |
| **Task Reference** | CMO Agent V2 \| Three-Owner Convergence Task — Task A (Deliverable 8) |

---

## 1. Confirmed Product Owner Decisions

| ID | Decision | Rationale | Status |
|---|---|---|---|
| **POD-01** | **Canonical Path B (`CMO Kernel → FastAPI → MASTERDB`)** | Preserves deterministic retrieval, citation validation, and abstention without creating a parallel RAG/vector store. | **LOCKED** |
| **POD-02** | **5-Workspace Consolidation of the 16-Screen Blueprint** | Maps the 12 domain modules + 4 governance/evidence/control screens into 5 BIQOS workspace hubs (`S-01` to `S-16`) to avoid navigation overload while keeping full scope. | **LOCKED** |
| **POD-03** | **Strict Honesty on `cmo_store.py` & `static/js/api.js`** | Fixture-backed Command Center KPIs (`₹28.4 Cr`, `₹96.7 Cr`, etc.) must be explicitly badged `SIMULATED`, and silent client-side mock fallbacks in `api.js` must be removed/badged. | **LOCKED** |
| **POD-04** | **Phase 1 Executable Scope Boundary** | Phase 1 delivers Command Center (`S-01`), Market Intelligence (`S-03`), Campaign Portfolio/Intake (`S-07`/`S-13`), Evidence Drawer (`S-14`), 5-Gate Queue (`S-15`), and User Controls (`S-16`). Other 10 domain screens are Phase 2. | **LOCKED** |
| **POD-05** | **Zero Autonomous External Execution** | Workflow Executor remains `BLOCKED` in Phase 1; ARTHA remains read-only (`cmo.artha_economics.v2`). | **LOCKED** |
| **POD-06** | **Contract Semantics (`risks` list & `confidence: null` on errors)** | `risks` is a list (`List[RiskItem]`, matching `cmo_schemas.py`), and `confidence` must be `null` on `ERROR` or `INSUFFICIENT_EVIDENCE` abstentions. | **LOCKED** |
| **POD-07** | **QA-014 in Phase 1 (`v1.1` + `char_offset` via MDU)** | `QA-014` (`quote` + `char_offset`) is approved for Phase 1 (`CMO-P1-08`) via Rupam's `v1.1` contract update, registered through MDU Parakosha. | **LOCKED** |
| **POD-08** | **`char_offset` Basis (`chunk` confirmed)** | Locked `basis: "chunk"` (offset inside `retrieved_evidence[].text`) with whitespace-tolerant regex fallback; confirmed feasible by Rhugved in `evidence.py` and `schemas.py`. | **LOCKED** |
| **POD-09** | **Canonical Contract Name (`cmo.intelligence_output.v1.1`)** | Lock `cmo.intelligence_output.v1.1` as the canonical runtime/MDU schema `$id` for `/query` and intelligence outputs; `cmo.market_intelligence.v2` is the domain contract family implementing it. | **LOCKED** |
| **POD-10** | **MDU `v1.1` Submission Ownership** | Hariom Upadhyay (MDU liaison) + Pratik Bhuwad (PO sign-off) jointly own submitting Rupam's `v1.1.0` `MDU_REGISTRATION_PACKAGE.md` under `CMO-P1-10`. | **LOCKED** |
| **POD-11** | **Freshness Schema Coexistence (Per-Doc vs. Response-Level)** | `cmo_provenance_metadata.schema.json` remains per-document/ingestion (`{sla_hours, sla_status, freshness_state}`); `cmo.intelligence_output.v1.1` holds response-level `FreshnessResult`. Both coexist. | **LOCKED** |
| **POD-12** | **Phase 1 Retrieval Evaluation Thresholds** | Abstention Accuracy = `100%`, Citation Structural Validity = `100%`, Mean Recall@4 >= `90%`, bidirectional domain isolation (`ISO-02`), deterministic/mock mode (`configs/marketing_workflow.yaml`) for reproducibility. | **LOCKED** |

---

## 2. Open Questions for Convergence (Rupam, Rhugved & Leadership)

| ID | Question | Target Owner | Impact on Phase 1 |
|---|---|---|---|
| **OQ-01** | **Uncommitted UI Refactor (`static/css/` & `static/js/`):** Should Rhugved commit this WIP refactor onto `main` (after adding `SIMULATED` badges and removing silent fallbacks in `api.js`), or keep it on a feature branch? | **Rhugved** | Blocks `CMO-P1-07` & clean `git status` for Evidence Packet. |
| **OQ-02** | **Clean Pytest Baseline Post-`ffa5900`:** What is the exact passing test count in the isolated `.venv` (`numpy==1.26.4`) / Docker container now that `test_cmo_executive_command_center.py` and `hariom_v2` tests are merged? | **Rhugved** | **RESOLVED:** `212 passed in 10.59s` (0 failed, 0 skipped) reported by Rhugved in isolated Python 3.11.9 `.venv` (`CMO-P1-05`). |
| **OQ-03** | **Intelligence Contract Coverage for 10 Domains:** Which of the 10 CMO intelligence domains have `REUSABLE AS-IS` vs. `ADAPTER NEEDED` vs. `GAP` status in Rupam's updated coverage matrix? | **Rupam Patne** | Confirms no Phase 1 item requests unbacked intelligence. |
| **OQ-04** | **Citation Quote Spans (`QA-014`):** Can `evidence.py` populate exact sentence/span quotes instead of `quote: null` without breaking existing `136+` tests? | **Rupam / Rhugved** | Resolves `AT-05` & `CMO-P1-08`. |
| **OQ-05** | **External Blockers (`BLK-001`, `BLK-002`, `BLK-004`, `BLK-007`):** What is the target ETA for TANTRA RS256 token issuance, Render PostgreSQL URL, MDU schema registration, and BIQOS shared route assignment? | **Kavy / Platform Security / BIQOS Lead** | Determines when `VERIFIED NON-PRODUCTION` can promote to Staging/`VERIFIED LIVE`. |
