"""Regression test to detect any unapproved modification to the frozen v1.1.1 schema."""

import hashlib
from pathlib import Path

FROZEN_SCHEMA_PATH = (
    Path(__file__).resolve().parents[2]
    / "CMO_V2_CONVERGENCE_RUPAM"
    / "CMO_INTELLIGENCE_OUTPUT_CONTRACTS"
    / "v1.1.1"
    / "intelligence_output.v1.1.1.schema.json"
)
EXPECTED_LF_SHA256 = "9e57cd7a6dbf5d0e393bafd3aec0264f805444b71c820e09cda862dd2a8f793c"


def test_frozen_v1_1_1_schema_sha256_unchanged() -> None:
    """Ensure the frozen v1.1.1 JSON schema bytes (LF-normalized) match the approved SHA-256."""
    raw_bytes = FROZEN_SCHEMA_PATH.read_bytes()
    lf_bytes = raw_bytes.replace(b"\r\n", b"\n")
    actual_sha256 = hashlib.sha256(lf_bytes).hexdigest()
    assert actual_sha256 == EXPECTED_LF_SHA256, (
        f"Frozen v1.1.1 schema modified! Expected {EXPECTED_LF_SHA256}, got {actual_sha256}"
    )
