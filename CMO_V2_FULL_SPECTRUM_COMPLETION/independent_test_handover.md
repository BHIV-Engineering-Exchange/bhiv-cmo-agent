# Independent Test Handover (For Samsoorya / Parikshak)

1. **Automated Baseline:**
   ```powershell
   $env:NO_PROXY="127.0.0.1,localhost"
   python -m pytest tests -v --tb=short
   ```
   Expected: `252 passed, 0 failed`.
2. **Contract LF SHA-256 Check:** See `evidence_packet/rupam/baseline/reproduction_commands.md` (`9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c`).
3. **VAJRA Live Reproduction:** Follow `evidence_packet/rupam/VAJRA_REPRO_COMMANDS.md` with `$VAJRA_TANTRA_SECRET` and fresh trace IDs (no `test_probe_` prefix).
4. **Deployed Runtime (`https://cmo.blackholeinfiverse.com/`):** Verify `/health`, `/api/v1/contracts/intelligence-output`, and read-only UI Steps 1–5.
5. **Staging Retest Queue (Non-Production Only):** `TC-APP-03` (approve/reject write) and `TC-UX-01` (mobile `375×812` overflow check).
