Produced: 2026-12-09. Status: PROPOSED draft. Not run. Not deployed. Baseline: 93b01c1.

# CMO Intelligence Workflows (`INTELLIGENCE_WORKFLOWS`)

## Purpose and Scope
Defines the five Phase 1/2 intelligence workflows for CMO Agent V2 (`strategy and objectives`, `positioning`, `ICP`, `GTM plan`, `growth plan`), their grounding rules, evidence availability against the local corpus, expected behavior test cases, and open Product Owner questions.

## What This Folder Does NOT Claim
- **No live research:** Live web/market/competitor/customer/product search is `BLOCKED` (no live search path confirmed).
- **No real strategy content:** All workflow definitions use placeholders (`[to be filled from evidence: <source needed>]`) and do not invent market, competitor, customer, or financial facts.
- **Nothing deployed, nothing run:** All statuses are `PROPOSED` or `VERIFIED NON-PRODUCTION` / `SIMULATED` / `BLOCKED` / `UNKNOWN` as recorded. No tests or scripts were executed for these definitions.
- **No parallel infrastructure:** Reuses existing `bhiv-cmo-agent` routes, `cmo.intelligence_output.v1.1.1`, and `WorkflowRecord` / `Workflow Executor` boundaries.
