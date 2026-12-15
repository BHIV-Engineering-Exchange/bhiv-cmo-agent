Produced: 2026-12-09. Status: PROPOSED draft. Not run. Not deployed. Baseline: 93b01c1.

# Open Questions for Pratik (Product Owner)

## 1. Open Questions from Pratik's Files
Source: `CMO_V2_CONVERGENCE_PO/PRODUCT_OWNER_DECISIONS_AND_OPEN_QUESTIONS.md` (Section 2):

- **`OQ-01`:** Uncommitted UI Refactor (`static/css/` & `static/js/`): Should Rhugved commit this WIP refactor onto `main` (after adding `SIMULATED` badges and removing silent fallbacks in `api.js`), or keep it on a feature branch?
- **`OQ-03`:** Intelligence Contract Coverage for 10 Domains: Which of the 10 CMO intelligence domains have `REUSABLE AS-IS` vs. `ADAPTER NEEDED` vs. `GAP` status in Rupam's updated coverage matrix?
- **`OQ-04`:** Citation Quote Spans (`QA-014`): Can `evidence.py` populate exact sentence/span quotes instead of `quote: null` without breaking existing `136+` tests?
- **`OQ-05`:** External Blockers (`BLK-001`, `BLK-002`, `BLK-004`, `BLK-007`): What is the target ETA for TANTRA RS256 token issuance, Render PostgreSQL URL, MDU schema registration, and BIQOS shared route assignment?

## 2. Situation note (source: Rupam's update of 2026-12-09, not a repo file)
- Rhugved is on leave for 2–3 days, so Rhugved-owned runtime/integration items (`POD-06`, `CMO-P1-14`, `GAP-22`, live search path, `TANTRA`/`MASTERDB`/`PRANA` wiring, and deployment) are `BLOCKED` unless reassigned by Pratik / leadership.
