# Reproduction Commands (No Local State Required)

## 1. Verify Committed LF SHA-256 of `cmo.intelligence_output.v1.1.1`
```powershell
python -c "import subprocess, hashlib; b = subprocess.check_output(['git', 'show', '48000fc:CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json']); print(hashlib.sha256(b).hexdigest())"
```
Expected: `9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c`

## 2. Run Full Pytest Suite (Local Non-Production)
```powershell
$env:NO_PROXY="127.0.0.1,localhost"
python -m pytest tests -v --tb=short
```

## 3. Run Frozen Schema & Contract Validation Tests
```powershell
python -m pytest tests/regression/test_frozen_schema_v1_1_1_hash.py tests/functional/test_convergence_runtime_items.py -v
```

## 4. Reproduce Live VAJRA Verification
See `evidence_packet/rupam/VAJRA_REPRO_COMMANDS.md` for sanitized `curl` commands using `$VAJRA_TANTRA_SECRET`.
