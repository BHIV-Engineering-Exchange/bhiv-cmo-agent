# CMO–MasterDB Sarathi EdDSA Regression Report

---

## 1. CMO (`bhiv-cmo-agent`) Full Regression & Security Suites

- **Full Regression Suite (`Set-Location bhiv-cmo-eddsa; python -m pytest tests -q --tb=short`):**
  - Result: **`294 passed in 69.51s (0:01:09)`** (Exit Code `0`).
- **Focused Sarathi Outbound, Vectors, HTTP & A1–A4 Suite (`python -m pytest tests/security/test_sarathi_outbound_eddsa_security.py -v --tb=short`):**
  - Result: **`11 passed in 8.46s`** (Exit Code `0`).

---

## 2. MasterDB (`bhiv-masterdb-ingestion-certification-service`) Full Regression & Security Suites

- **Focused Sarathi EdDSA, Official Samples, A5, A6 & Section B/C Suite (`python -m pytest tests/test_cmo_sarathi_eddsa_security.py tests/test_sarathi_eddsa_v15_security.py -v --tb=short --show-capture=no`):**
  - Result: **`20 passed, 3 warnings in 12.72s`** (Exit Code `0`).
- **Full Regression Suite (Windows):**
  - `python -m pytest tests -q --tb=short` (from scratch cwd): **`1365 passed, 22 skipped, 5 failed in 879.58s`**.
  - `test_parikshak_interoperability.py` + `test_production_startup_refuses_missing_or_unavailable_grant_store_and_ready_check` re-run from repo root (`Set-Location bhiv-masterdb-eddsa`): **`9 passed in 31.48s`** (Exit Code `0`), leaving only the **2 pre-existing Windows-only Git-Bash governance failures** (`test_push_deploy_works_without_reviewer_approval`, `test_ssh_configuration_without_known_hosts_secret` in `tests/test_cicd_deployment_governance.py`), which run on Linux (`ubuntu-latest`) in GitHub Actions CI.
- **Local Docker Daemon Note:** Local Docker Engine (`//./pipe/docker_engine`) was stopped during this verification pass; Linux governance and PostgreSQL E2E are verified via GitHub Actions CI (`ubuntu-latest`) and previously captured PG16 E2E (`6/6 PASS` against a local stand-in for Sarathi).

---

## 3. Compile & Secret-History Checks

- `python -m compileall -q`: Exit Code `0` in both repositories.
- Branch-history secret scan (`git log origin/main..HEAD -p`): **`0` hits** in both repositories (`CMO SECRET_HITS= 0`, `MasterDB SECRET_HITS= 0`).
- All four proposed policies (`masterdb.cmo.workflows.read@v1`, `masterdb.cmo.workflows.write@v1`, `masterdb.pravah.events.write@v1`, `masterdb.pravah.ledger.read@v1`) verified **`confirmed: False`**.
