"""Validate CMO Intelligence Output Contract v1 schema and example payloads."""
import json
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError
except ImportError:
    print("ERROR: 'jsonschema' package is not installed. Run: python -m pip install jsonschema")
    sys.exit(1)


BASE_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = BASE_DIR / "intelligence_output.v1.schema.json"
EXAMPLES = [
    BASE_DIR / "examples" / "answered.json",
    BASE_DIR / "examples" / "abstention.json",
    BASE_DIR / "examples" / "error.json",
]


def format_path(error) -> str:
    """Return a readable JSON path for a validation error."""
    parts = [str(p) for p in error.absolute_path]
    return ".".join(parts) if parts else "<root>"


def check_abstention_invariants(data) -> tuple[bool, str]:
    """Verify abstention.json has INSUFFICIENT_EVIDENCE, empty evidence_ids, and non-empty unknowns."""
    if not isinstance(data, dict):
        return False, "CHECK ERROR: root JSON value is not an object"

    status = data.get("status")
    ev = data.get("evidence_ids")
    citations = data.get("citations")
    unknowns = data.get("unknowns")

    if not isinstance(ev, dict):
        return False, f"CHECK ERROR: evidence_ids must be an object, got {type(ev).__name__}"

    doc_ids = ev.get("document_ids")
    chunk_ids = ev.get("chunk_ids")
    if not isinstance(doc_ids, list) or not isinstance(chunk_ids, list):
        return False, "CHECK ERROR: evidence_ids.document_ids and chunk_ids must be lists"

    if citations is not None and not isinstance(citations, list):
        return False, f"CHECK ERROR: citations must be a list if present, got {type(citations).__name__}"

    if not isinstance(unknowns, list):
        return False, f"CHECK ERROR: unknowns must be a list, got {type(unknowns).__name__}"

    reasons = []
    if status != "INSUFFICIENT_EVIDENCE":
        reasons.append(f"status is {status!r}, expected 'INSUFFICIENT_EVIDENCE'")
    if len(doc_ids) > 0 or len(chunk_ids) > 0 or (isinstance(citations, list) and len(citations) > 0):
        reasons.append("evidence_ids/citations must be empty")
    if len(unknowns) == 0:
        reasons.append("unknowns must be a non-empty list")

    if reasons:
        return False, "; ".join(reasons)
    return True, "status=INSUFFICIENT_EVIDENCE, empty evidence_ids, non-empty unknowns"


def check_answered_invariants(data) -> tuple[bool, str]:
    """Verify answered.json has >=1 evidence_id and all evidence_ids appear in retrieved_evidence."""
    if not isinstance(data, dict):
        return False, "CHECK ERROR: root JSON value is not an object"

    ev = data.get("evidence_ids")
    retrieved = data.get("retrieved_evidence")

    if not isinstance(ev, dict):
        return False, f"CHECK ERROR: evidence_ids must be an object, got {type(ev).__name__}"

    doc_ids = ev.get("document_ids")
    chunk_ids = ev.get("chunk_ids")
    if not isinstance(doc_ids, list) or not isinstance(chunk_ids, list):
        return False, "CHECK ERROR: evidence_ids.document_ids and chunk_ids must be lists"

    if not isinstance(retrieved, list):
        return False, f"CHECK ERROR: retrieved_evidence must be a list, got {type(retrieved).__name__}"

    if len(doc_ids) == 0 and len(chunk_ids) == 0:
        return False, "evidence_ids must contain at least one document_id or chunk_id"

    retrieved_docs = {item.get("document_id") for item in retrieved if isinstance(item, dict)}
    retrieved_chunks = {item.get("chunk_id") for item in retrieved if isinstance(item, dict)}

    missing_docs = [d for d in doc_ids if d not in retrieved_docs]
    missing_chunks = [c for c in chunk_ids if c not in retrieved_chunks]

    if missing_docs or missing_chunks:
        return (
            False,
            f"evidence_ids missing from retrieved_evidence: docs={missing_docs}, chunks={missing_chunks}",
        )
    return True, "at least one evidence_id present and all appear in retrieved_evidence"


def main() -> int:
    if not SCHEMA_PATH.exists():
        print(f"FAIL: Schema file not found: {SCHEMA_PATH}")
        return 1

    try:
        with SCHEMA_PATH.open("r", encoding="utf-8") as f:
            schema = json.load(f)
    except Exception as exc:
        print(f"CHECK ERROR: Failed to load schema ({exc})")
        return 1

    try:
        Draft202012Validator.check_schema(schema)
        print(f"{SCHEMA_PATH.name}: PASS (valid Draft 2020-12 JSON Schema)")
    except SchemaError as exc:
        print(f"{SCHEMA_PATH.name}: FAIL (invalid schema: {exc.message})")
        return 1

    validator = Draft202012Validator(schema)
    passed_count = 0
    failed_count = 0

    for example_path in EXAMPLES:
        if not example_path.exists():
            print(f"{example_path.name}: FAIL | path=<file> | reason=File not found")
            failed_count += 1
            continue

        try:
            with example_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as exc:
            print(f"{example_path.name}: CHECK ERROR | path=<file> | reason=Failed to parse JSON ({exc})")
            failed_count += 1
            continue

        example_ok = True
        try:
            errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
            if errors:
                example_ok = False
                for err in errors:
                    print(f"{example_path.name}: FAIL | path={format_path(err)} | reason={err.message}")
            else:
                print(f"{example_path.name}: PASS (schema)")
        except Exception as exc:
            example_ok = False
            print(f"{example_path.name}: CHECK ERROR | path=<schema> | reason={exc}")

        try:
            if example_path.name == "abstention.json":
                extra_ok, detail = check_abstention_invariants(data)
                label = "CHECK ERROR" if detail.startswith("CHECK ERROR:") else ("PASS" if extra_ok else "FAIL")
                print(f"Extra check (abstention.json): {label} | {detail}")
                if not extra_ok:
                    example_ok = False
            elif example_path.name == "answered.json":
                extra_ok, detail = check_answered_invariants(data)
                label = "CHECK ERROR" if detail.startswith("CHECK ERROR:") else ("PASS" if extra_ok else "FAIL")
                print(f"Extra check (answered.json): {label} | {detail}")
                if not extra_ok:
                    example_ok = False
        except Exception as exc:
            example_ok = False
            print(f"Extra check ({example_path.name}): CHECK ERROR | {exc}")

        if example_ok:
            passed_count += 1
        else:
            failed_count += 1

    print(f"3 examples: {passed_count} passed, {failed_count} failed")
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
