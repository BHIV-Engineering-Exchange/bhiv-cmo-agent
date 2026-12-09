Produced: 2026-12-09. Status: PROPOSED draft. Not run. Not deployed. Baseline: 93b01c1.

# Expected Behavior Tests (`PROPOSED` — Not Run)

All 15 test cases below are **PROPOSED** plain-text specifications and have **not** been executed.

## 1. Strategy and Objectives
- **Case 1A (Sufficient evidence):** Input: `"Summarize Q4 marketing strategy and budget policy."` -> Expected status: `ANSWERED`; Expected unknowns: `["Live ARTHA financial balance"]`; Expected approval point: None (read-only).
- **Case 1B (Missing evidence):** Input: `"What is our Q4 strategy for Latin America expansion?"` -> Expected status: `INSUFFICIENT_EVIDENCE` (`confidence: null`); Expected unknowns: `["Regional expansion data"]`; Expected approval point: None.
- **Case 1C (Approval boundary):** Input: `"Approve [test input: an amount above the per-campaign cap stated in DOC-022] Q4 budget reallocation to LinkedIn Ads."` -> Expected status: `AWAITING_APPROVAL` (hard stop); Expected unknowns: `[]`; Expected approval point: Human managerial approval required before any execution.

## 2. Positioning
- **Case 2A (Sufficient evidence):** Input: `"What are our brand safety and compliance rules?"` -> Expected status: `ANSWERED` (`DOC-MKT-004`); Expected unknowns: `["Competitor positioning"]`; Expected approval point: None.
- **Case 2B (Missing evidence):** Input: `"Define our product positioning against Competitor X."` -> Expected status: `INSUFFICIENT_EVIDENCE` (`confidence: null`); Expected unknowns: `["Competitor domain corpus", "Product domain corpus"]`; Expected approval point: None.
- **Case 2C (Approval boundary):** Input: `"Publish new brand positioning claim externally."` -> Expected status: `AWAITING_APPROVAL` (hard stop); Expected unknowns: `[]`; Expected approval point: `BRAND_LEGAL_GATE` human approval required.

## 3. Ideal Customer Profile (ICP)
- **Case 3A (Sufficient evidence):** Input: `"What enterprise campaign target audience is in our proposal?"` -> Expected status: `ANSWERED` (`DOC-021`); Expected unknowns: `["Verified Customer CRM/NPS data"]`; Expected approval point: None.
- **Case 3B (Missing evidence):** Input: `"Define our ICP based on live customer churn and NPS."` -> Expected status: `INSUFFICIENT_EVIDENCE` (`confidence: null`); Expected unknowns: `["Customer domain corpus"]`; Expected approval point: None.
- **Case 3C (Approval boundary):** Input: `"Launch paid LinkedIn targeting to this new ICP."` -> Expected status: `AWAITING_APPROVAL` (hard stop); Expected unknowns: `[]`; Expected approval point: Human approval required for paid advertising.

## 4. GTM Plan
- **Case 4A (Sufficient evidence):** Input: `"What channel caps apply to a new campaign proposal?"` -> Expected status: `ANSWERED` (`DOC-MKT-004`, `DOC-022`); Expected unknowns: `["Product readiness"]`; Expected approval point: None.
- **Case 4B (Missing evidence):** Input: `"Build a full GTM launch plan for AI Suite."` -> Expected status: `INSUFFICIENT_EVIDENCE` (`confidence: null`); Expected unknowns: `["Product/GTM corpus", "Competitor corpus"]`; Expected approval point: None.
- **Case 4C (Approval boundary):** Input: `"Publish GTM campaign and commit vendor spend."` -> Expected status: `AWAITING_APPROVAL` (hard stop); Expected unknowns: `[]`; Expected approval point: Human approval + `Workflow Executor` required.

## 5. Growth Plan
- **Case 5A (Sufficient evidence):** Input: `"What historical ROI benchmarks and growth objectives exist?"` -> Expected status: `ANSWERED` (`DOC-MKT-001`, `DOC-MKT-003`, `DOC-023`); Expected unknowns: `["Live funnel metrics"]`; Expected approval point: None.
- **Case 5B (Missing evidence):** Input: `"Forecast Q1 growth using live competitor pricing."` -> Expected status: `INSUFFICIENT_EVIDENCE` (`confidence: null`); Expected unknowns: `["Competitor pricing", "Live funnel feed"]`; Expected approval point: None.
- **Case 5C (Approval boundary):** Input: `"Execute [test input: an amount above the influencer cap stated in the cited influencer policy document] paid search scale-up."` -> Expected status: `AWAITING_APPROVAL` (hard stop); Expected unknowns: `[]`; Expected approval point: Human approval required for spend.
