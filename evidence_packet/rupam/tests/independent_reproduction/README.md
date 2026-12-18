# Independent Reproduction Instructions (For Samsoorya / Parikshak)

1. **VAJRA Live Checks:** Follow `evidence_packet/rupam/VAJRA_REPRO_COMMANDS.md` with `$VAJRA_TANTRA_SECRET` and fresh unique `trace_id` values (no `test_probe_` prefix).
2. **Contract Hash & Local Tests:** Follow `evidence_packet/rupam/baseline/reproduction_commands.md` to verify the committed LF SHA-256 (`9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c`) and run `pytest`.
3. **Deployed Runtime:** Test `GET https://cmo.blackholeinfiverse.com/health` and `GET https://cmo.blackholeinfiverse.com/api/v1/contracts/intelligence-output` (with approved Bearer token).
