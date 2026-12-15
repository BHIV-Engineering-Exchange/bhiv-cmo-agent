# MDU Review: cmo.intelligence_output.v1.1.1 (CMO-P1-10, BLK-004)

Status: PRELIMINARY REVIEW. NOT APPROVED FOR REGISTRATION. Nothing has been registered in MDU.
Reviewer: Nupur Gavane (MDU)
Date: 12 December 2026
Source reviewed: https://github.com/BHIV-Engineering-Exchange/bhiv-cmo-agent, commit 83a4ed75e07f02558fad6a3897eba4ceb0da1d65 (merge commit by Pratik, 12 Dec 2026 12:48 +05:30), folder CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1, plus docs/proposals/cmo_provenance_metadata.schema.json at the same commit.

## 1. What was received

All five requested artifacts are present at the commit: the JSON schema, MDU_REGISTRATION_PACKAGE.md, and the three examples (answered, abstention, error). The folder also holds README.md, RULES.md, QUESTIONS.md, CHANGELOG_v1.1.0_to_v1.1.1.md, validate_examples_v1_1_1.py and validation_output_v1_1_1.txt. The review used all of them.

SHA-256 computed from the files at the commit:

| File | SHA-256 |
|---|---|
| intelligence_output.v1.1.1.schema.json (12,237 bytes) | 9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c |
| examples/answered.json | 469f68a4fce7b86562bb7be988c65c98f6d0f407bd754f5497317f11a618bddd |
| examples/abstention.json | 502db2d53e816b8070edb0c4474ae501212d80a450f6d6641c5c8f6cda73a98e |
| examples/error.json | 02695e323577d4f2b6c7abd41140d210020ad573f82d9423ab506a2634e316f5 |

## 2. What was checked and passed

- The schema is a valid JSON Schema Draft 2020-12 document.
- All three examples validate against it with 0 errors (checked independently with the jsonschema library).
- In answered.json the quote sits in the retrieved chunk text exactly at char_offset 181 to 291 (110 characters), so the offset and the quote agree.
- An unknown top-level field is rejected (additionalProperties false at the root).

## 3. Findings

Severity: A = must be corrected or answered before registration. B = should be decided and recorded. C = note.

### A1. The schema hash supplied does not match the file
The value sent in the CMO message is 9e57cd7a6dbf5d0e393ba7da3aec0264f805444b71c820e09cda862dd2a8f793c plus one extra character, 65 characters in total, and a SHA-256 has 64. The first and last parts agree with the computed hash, but the middle differs ("ba7da3" against "bafd3"), so it is probably a transcription error. Please resend the hash copied from the tool output, and compute it on the committed file. Registration will quote the value in section 1 only after the CMO team confirms it.

### A2. The registration package states that it is a draft and not for submission
MDU_REGISTRATION_PACKAGE.md says "DRAFT ONLY - DO NOT SUBMIT", "PO approval pending (Pratik Bhuwad)", "Governance Approval: NOT RECEIVED", and "MDU Schema Registration: BLOCKED". Its header and the other documents say they were audited at commit 6136be3 and "Tests not run", while the commit under review is 83a4ed7. The package is what MDU would record, so it must state the current status and the commit it describes. Please re-issue it with a status that matches the facts at submission.

### A3. schema_version: the schema, the documents and the stated condition disagree
The schema accepts both "v1.1.0" and "v1.1.1" (a v1.1.0 payload with status ANSWERED validates). QUESTIONS.md item 1 says the live /query samples at 6136be3 emit "v1.1.0" and asks whether the API should emit "v1.1.1". The owner confirmation states that the emitted schema_version is "v1.1.1" with runtime validation enforced on /api/v1/query. Nothing in the folder shows this. Please send one captured /query response, or the test that proves it, at 83a4ed7. Also note that MDU stores schema versions as plain semantic versions (the live registry uses "1.0.0"), so the record would carry "1.1.1".

### A4. Several rules in RULES.md and the field descriptions are not enforced by the schema
Tested against the schema:

| Rule as written | Schema result |
|---|---|
| recommendation must be null on INSUFFICIENT_EVIDENCE and on ERROR | A non-null recommendation is accepted |
| error is null unless status is ERROR or INVALID_INPUT | A non-null error on INSUFFICIENT_EVIDENCE is accepted |
| INVALID_INPUT and CONFLICT_DETECTED have rules in RULES.md | The schema has no conditional rules for them, so INVALID_INPUT with error null is accepted |
| citation char_offset basis is "chunk" (owner condition) | basis "document" is accepted, and QUESTIONS.md item 2 still lists the choice as PROPOSED pending Rhugved |
| Only approved properties are allowed | Nested objects (provenance items, retrieved_evidence items, freshness, recommendation, error, legacy citations) accept extra properties; only the root, observed_facts, evidence_ids and risks are closed |

Either the schema should enforce these rules, or the registered record should say that they are documentation only. The owner's recorded conditions should not be described as part of the contract while the schema allows the opposite.

### A5. The two provenance and freshness structures are different, and there is no mapping
This is the question about the 13-field and the 4-field structures. Counted from the files:
- The upstream cmo_provenance_metadata.schema.json has 13 properties, all required: document_id, owner, rights, access_classification, approved_purpose, provenance_ref, source_type, version, retrieval_timestamp, effective_timestamp, freshness, quality_status, content_hash.
- The response provenance item in v1.1.1 has 8 properties, of which 4 are required (document_id, source_type, version, content_hash).

Differences that matter:
- approved_purpose, retrieval_timestamp, effective_timestamp and quality_status do not appear in the response.
- rights and access_classification are enums upstream (for example SYNTHETIC_PREPROD_ONLY, INTERNAL_NON_PRODUCTION, UNKNOWN) but free strings in the response. provenance_ref is a required string upstream and nullable in the response.
- Freshness: upstream uses {sla_hours, sla_status (PROPOSED or RATIFIED), freshness_state (FRESH, STALE, EXEMPT_STATIC_BENCHMARK, UNKNOWN)} per document. The response uses {sla_hours, policy_status (any string), requires_human_review, results[]} with six statuses (FRESH, STALE, EXEMPT_STATIC_BENCHMARK, MISSING_TIMESTAMP, INVALID_TIMESTAMP, FUTURE_DATED). There is no stated mapping from the three new statuses to UNKNOWN.

MDU position: the two structures do not have to be identical, and MDU does not require them to be merged. MDU does need the relationship to be written down, so a consumer can tell which one to trust. The registration package compares the freshness shapes (section 2) but does not state a rule, and QUESTIONS.md item 3 lists the alignment as UNKNOWN. The owner confirmation says they coexist "as documented"; I cannot accept that as written until a short mapping exists: which response field is derived from which upstream field, which enum values map to which, and which fields are intentionally dropped.

### B1. The removal date for the legacy fields is not in the contract
The five deprecated fields (query, answer, citations, evidence, timestamp) are documented as deprecated through Phase 1, with removal targeted for 2026-12-31. That date appears only in CMO_V2_CONVERGENCE_PO/EOD_DAY1_PRATIK.md, not in the schema, the changelog or RULES.md. Removing fields that consumers may read is a breaking change under the MDU compatibility model (D4, still proposed). It should be a new registered version, and the date and its impact should be written in the compatibility rules of this one.

### B2. The dataset identifier in the package is not an MDU identifier
The package lists "ds-cmo-marketing-001". It does not follow BHIV-DS-{DOMAIN}-{NAME}-{NUMBER}. In MDU, a schema is attached to a dataset, so the first question is what ds-cmo-marketing-001 is and whether it is meant to be a dataset in MDU. Two routes are possible, to be decided after that is answered:
- Route 1, dataset route: register a dataset for the CMO intelligence output and attach this schema as version 1.1.1. A candidate name is BHIV-DS-CMO-INTELLIGENCE-OUTPUT-001.
- Route 2, contract artifact route: register the contract as a canonical artifact, BHIV-ART-{TYPE}-{NAME}-{NUMBER}. The allowed TYPE values must be checked against MDU before a name is proposed.
Either way, cmo.intelligence_output.v1.1.1 stays as the contract's own name in the record, and v1.1.1 is held in the version field. It is a separate record from cmo.market_intelligence.v2.

### B3. The relationship to cmo.market_intelligence.v2 should be stated
The freshness reason in answered.json reads "Static policy document exempt under cmo.market_intelligence.v2." The v2 registration is not evidence for v1.1.1, as the CMO team agrees. If v1.1.1 depends on the v2 rule, the submission should say so, and MDU can record the link after both records exist.

### B4. The trace_id format differs from the MDU trace ID
The contract's trace_id has the form TRC-QRY-20261204-A1B2C3D4. The MDU X-Trace-Id is 32 hexadecimal characters. They are different identifiers. The provenance and lineage mapping (D5) should say whether the CMO trace_id travels as a reference or is mapped.

### C1. The example values are synthetic
The README marks the example values as SAMPLE. In answered.json the provenance carries rights SYNTHETIC_PREPROD_ONLY, access INTERNAL_NON_PRODUCTION and owner null. They should not be read as production data, and the registered record should say so.

### C2. Owner of record (updated 12 December 2026)
The owner confirmation was sent by Pratik as "CMO Owner of Record". The 10 November addendum spells the CMO owner's name "Prateek", and an earlier version of this note treated that as a second person. Sir has since stated that there is only one person, and that "Prateek" and "Pratik" are two spellings of the same name. Pratik has stated that "Pratik" is the correct spelling. On that basis the written confirmation is accepted as the owner's confirmation, and the ownership conflict is closed. The spelling in the register should be corrected to "Pratik". The package spells the surname "Bhuwad"; the correct surname spelling should be confirmed with Pratik before it is recorded. PO sign-off, Governance approval and Sir's pre-registration clearance remain separate prerequisites.

## 4. Not verified by this review

- Whether the running API at 83a4ed7 emits v1.1.1 and validates responses at runtime. The documents say tests were not run, and nothing was executed against the application.
- Whether the owner's recorded conditions are met in the code. Only the contract files were reviewed.
- Anything about the contents of the MDU registry beyond what the CMO team supplied.

## 5. What is needed before registration

1. The correct schema SHA-256 (A1).
2. A re-issued registration package with the current status and commit (A2).
3. Evidence for the emitted schema_version, or a correction to the stated condition (A3).
4. A decision on A4: enforce the rules in the schema, or state that they are not enforced.
5. A short mapping between the upstream provenance and freshness structure and the response structure (A5).
6. An answer on what ds-cmo-marketing-001 is, so the MDU route and identifier can be proposed (B2).
7. The formal approvals named in the package (PO sign-off and Governance approval). The ownership confirmation is settled (C2).
8. Sir's decision on whether he approves the registration before it is made.

Nothing will be registered until items 1 to 8 are resolved.

## 6. Re-review record

### 6.1 Re-review of 12 December 2026 (commit 18f42d6)
Closed: A1 (hash, computed 9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c on the LF-normalised committed file; the regression test passes), A3 (on the source: query.py emits v1.1.1 and validates against the v1.1.1 schema at run time), A4 and the citation basis (recorded as documentation-only and chunk-only), B1 (sunset in the changelog), B2 (ds-cmo-marketing-001 is the source corpus), B3 (cmo.market_intelligence.v2 is informational lineage only), C2 (ownership, see above). Open at that date: the field-by-field mapping, the freshness wording that referred to UNKNOWN in the output, and the trace correlation statement.

### 6.2 Final pass of 14 December 2026 (commit 9aeea5a; the v1.1.1 folder is identical at later head e326fa7)
- The frozen schema and the three examples are unchanged from 83a4ed7, and the frozen-hash test passes.
- Freshness direction: corrected. The package now says the frozen output schema has no UNKNOWN value, and that the three states map to the upstream freshness_state UNKNOWN when mapping from output to the upstream schema, with the diagnostics kept. Closed.
- 13-to-8 provenance mapping: added. It states the four omitted upstream fields (approved_purpose, retrieval_timestamp, effective_timestamp, quality_status), the enum against free-string difference for rights and access_classification, the required against nullable difference for provenance_ref, and policy_status against sla_status. Accepted. Advisory: the package does not say what a policy_status value other than PROPOSED or RATIFIED corresponds to upstream.
- Trace correlation: partly correct. The trace_id field in the /query response body is confirmed in the source. The statement that /query also returns an X-Trace-Id response header is not supported by the code at this commit: the header is set on the cmo_ops routes, and src/evidence_rag/api/routes/query.py sets no header, with no application middleware adding one. The package must be corrected. Advisory: the CMO identifier has the form TRC-... while the MDU X-Trace-Id is a 32-character hexadecimal request header, so the two should stay separate references.
- Route and identifier: proposed, not issued. Route: canonical artifact of type CONTRACT. Proposed identifier: BHIV-ART-CONTRACT-CMO-INTELLIGENCE-OUTPUT-001. domain_primary: "CMO Marketing Intelligence" (supplied by the CMO team). cmo.market_intelligence.v2 is not registered in MDU as a dataset or an artifact, and is recorded as lineage text only.

Technical review result: CLOSED, on the condition that two edits are made when the package is re-issued for submission: (a) the package header and status lines are brought up to date (they still read "DRAFT ONLY - DO NOT SUBMIT", "Tests not run", and refer to commit 6136be3), and (b) the trace correlation sentence is corrected as above.

Still outstanding and not technical: PO sign-off, Governance approval, and Sir's pre-registration clearance. Nothing has been registered, and no identifier has been issued.
