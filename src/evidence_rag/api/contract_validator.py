"""Runtime validation against Rupam's versioned intelligence contracts."""
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from jsonschema import Draft202012Validator

from evidence_rag.config import REPO_ROOT

CONTRACT_V1_1_1_REL = Path(
    "CMO_V2_CONVERGENCE_RUPAM/CMO_INTELLIGENCE_OUTPUT_CONTRACTS/v1.1.1/intelligence_output.v1.1.1.schema.json"
)


def load_intelligence_contract_schema(base_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Load cmo.intelligence_output.v1.1.1 JSON schema from disk."""
    candidate_roots: List[Path] = []
    for root in (
        base_dir,
        REPO_ROOT,
        Path.cwd(),
        Path(__file__).resolve().parents[3],
    ):
        if root is not None and root not in candidate_roots:
            candidate_roots.append(root)

    for root in candidate_roots:
        schema_path = root / CONTRACT_V1_1_1_REL
        if schema_path.exists():
            return json.loads(schema_path.read_text(encoding="utf-8"))

    searched = ", ".join(str(r / CONTRACT_V1_1_1_REL) for r in candidate_roots)
    raise FileNotFoundError(f"Versioned contract schema not found (searched: {searched})")


def validate_intelligence_output(
    payload: Dict[str, Any],
    *,
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Validate an output payload against cmo.intelligence_output.v1.1.1 and contract invariants."""
    schema = load_intelligence_contract_schema(base_dir=base_dir)
    validator = Draft202012Validator(schema)
    schema_errors: List[Dict[str, str]] = [
        {
            "path": "/".join(str(p) for p in err.absolute_path) or "$",
            "message": err.message,
        }
        for err in sorted(validator.iter_errors(payload), key=lambda e: list(e.path))
    ]

    # Enforce semantic contract invariants from RULES.md in addition to JSON Schema
    status_val = payload.get("status")
    confidence = payload.get("confidence")
    if status_val in ("INSUFFICIENT_EVIDENCE", "ERROR", "INVALID_INPUT") and confidence is not None:
        schema_errors.append({
            "path": "confidence",
            "message": f"confidence must be null when status is {status_val}",
        })
    if status_val == "ANSWERED" and confidence is None:
        schema_errors.append({
            "path": "confidence",
            "message": "confidence must not be null when status is ANSWERED",
        })

    return {
        "contract_id": schema.get("$id", "cmo.intelligence_output.v1.1.1"),
        "schema_version": payload.get("schema_version"),
        "valid": len(schema_errors) == 0,
        "error_count": len(schema_errors),
        "errors": schema_errors,
    }
