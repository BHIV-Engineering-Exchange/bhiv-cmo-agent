"""Validate CMO Intelligence Output Contract v1.1.0 schema and example payloads."""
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
SCHEMA_PATH = BASE_DIR / "intelligence_output.v1.1.schema.json"
EXAMPLES = [
    BASE_DIR / "examples" / "answered.json",
    BASE_DIR / "examples" / "abstention.json",
    BASE_DIR / "examples" / "error.json",
]


def format_path(error) -> str:
    """Return a readable JSON path for a validation error."""
    parts = [str(p) for p in error.absolute_path]
    return ".".join(parts) if parts else "<root>"


def _check_empty_evidence(data: dict) -> tuple[bool, str]:
    ev = data.get("evidence_ids")
    if not isinstance(ev, dict):
        return False, f"CHECK ERROR: evidence_ids must be an object, got {type(ev).__name__}"
    doc_ids = ev.get("document_ids")
    chunk_ids = ev.get("chunk_ids")
    if not isinstance(doc_ids, list) or not isinstance(chunk_ids, list):
        return False, "CHECK ERROR: evidence_ids.document_ids and chunk_ids must be lists"
    if len(doc_ids) > 0 or len(chunk_ids) > 0:
        return False, "evidence_ids must be empty"
    return True, "empty evidence_ids"


def check_abstention_invariants(data) -> tuple[bool, str]:
    """Verify abstention.json has INSUFFICIENT_EVIDENCE, empty evidence_ids, confidence=null, and non-empty unknowns."""
    if not isinstance(data, dict):
        return False, "CHECK ERROR: root JSON value is not an object"

    status = data.get("status")
    unknowns = data.get("unknowns")
    confidence = data.get("confidence")

    ev_ok, ev_msg = _check_empty_evidence(data)
    if ev_msg.startswith("CHECK ERROR:"):
        return False, ev_msg

    if not isinstance(unknowns, list):
        return False, f"CHECK ERROR: unknowns must be a list, got {type(unknowns).__name__}"

    reasons = []
    if status != "INSUFFICIENT_EVIDENCE":
        reasons.append(f"status is {status!r}, expected 'INSUFFICIENT_EVIDENCE'")
    if not ev_ok:
        reasons.append(ev_msg)
    if confidence is not None:
        reasons.append(f"confidence must be null on INSUFFICIENT_EVIDENCE, got {confidence!r}")
    if len(unknowns) == 0:
        reasons.append("unknowns must be a non-empty list")

    if reasons:
        return False, "; ".join(reasons)
    return True, "status=INSUFFICIENT_EVIDENCE, empty evidence_ids, confidence=null, non-empty unknowns"


def check_error_invariants(data) -> tuple[bool, str]:
    """Verify error.json has ERROR, empty evidence_ids, confidence=null, and non-null error object."""
    if not isinstance(data, dict):
        return False, "CHECK ERROR: root JSON value is not an object"

    ev_ok, ev_msg = _check_empty_evidence(data)
    if ev_msg.startswith("CHECK ERROR:"):
        return False, ev_msg

    reasons = []
    if data.get("status") != "ERROR":
        reasons.append(f"status is {data.get('status')!r}, expected 'ERROR'")
    if not ev_ok:
        reasons.append(ev_msg)
    if data.get("confidence") is not None:
        reasons.append(f"confidence must be null on ERROR, got {data.get('confidence')!r}")
    if not isinstance(data.get("error"), dict):
        reasons.append("error must be a non-null object")

    if reasons:
        return False, "; ".join(reasons)
    return True, "status=ERROR, empty evidence_ids, confidence=null, non-null error"


def check_answered_invariants(data) -> tuple[bool, str]:
    """Verify answered.json evidence consistency and exact quote == retrieved_evidence.text[start:end] for basis=chunk."""
    if not isinstance(data, dict):
        return False, "CHECK ERROR: root JSON value is not an object"

    ev = data.get("evidence_ids")
    retrieved = data.get("retrieved_evidence")
    observed_facts = data.get("observed_facts")

    if not isinstance(ev, dict):
        return False, f"CHECK ERROR: evidence_ids must be an object, got {type(ev).__name__}"

    doc_ids = ev.get("document_ids")
    chunk_ids = ev.get("chunk_ids")
    if not isinstance(doc_ids, list) or not isinstance(chunk_ids, list):
        return False, "CHECK ERROR: evidence_ids.document_ids and chunk_ids must be lists"
    if not isinstance(retrieved, list):
        return False, f"CHECK ERROR: retrieved_evidence must be a list, got {type(retrieved).__name__}"
    if not isinstance(observed_facts, list) or len(observed_facts) == 0:
        return False, "CHECK ERROR: observed_facts must be a non-empty list"

    if len(doc_ids) == 0 or len(chunk_ids) == 0:
        return False, "evidence_ids must contain at least one document_id and one chunk_id"

    chunk_text_map = {}
    retrieved_docs = set()
    for item in retrieved:
        if isinstance(item, dict):
            if "document_id" in item:
                retrieved_docs.add(item["document_id"])
            if "chunk_id" in item and isinstance(item.get("text"), str):
                chunk_text_map[item["chunk_id"]] = item["text"]

    missing_docs = [d for d in doc_ids if d not in retrieved_docs]
    missing_chunks = [c for c in chunk_ids if c not in chunk_text_map]
    if missing_docs or missing_chunks:
        return False, f"evidence_ids missing from retrieved_evidence: docs={missing_docs}, chunks={missing_chunks}"

    for idx, fact in enumerate(observed_facts):
        if not isinstance(fact, dict) or not isinstance(fact.get("citation"), dict):
            return False, f"CHECK ERROR: observed_facts[{idx}].citation must be an object"
        cit = fact["citation"]
        quote = cit.get("quote")
        offset = cit.get("char_offset")
        cid = cit.get("chunk_id")
        if not isinstance(quote, str) or not quote:
            return False, f"observed_facts[{idx}].citation.quote must be a non-empty string"
        if not isinstance(offset, dict):
            return False, f"observed_facts[{idx}].citation.char_offset must be an object"
        start = offset.get("start")
        end = offset.get("end")
        basis = offset.get("basis")
        if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end <= start:
            return False, f"observed_facts[{idx}].citation.char_offset invalid range start={start}, end={end}"
        if basis == "chunk":
            if cid not in chunk_text_map:
                return False, f"observed_facts[{idx}].citation.chunk_id {cid!r} not in retrieved_evidence"
            chunk_text = chunk_text_map[cid]
            if end > len(chunk_text):
                return False, f"char_offset end={end} exceeds chunk text length {len(chunk_text)}"
            if chunk_text[start:end] != quote:
                return False, f"quote mismatch at {cid}[{start}:{end}]"

    return True, "evidence_ids consistent and quote matches retrieved_evidence text at char_offset (basis=chunk)"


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
            if example_path.name == "answered.json":
                extra_ok, detail = check_answered_invariants(data)
            elif example_path.name == "abstention.json":
                extra_ok, detail = check_abstention_invariants(data)
            elif example_path.name == "error.json":
                extra_ok, detail = check_error_invariants(data)
            else:
                extra_ok, detail = True, "no extra check"
            label = "CHECK ERROR" if detail.startswith("CHECK ERROR:") else ("PASS" if extra_ok else "FAIL")
            print(f"Extra check ({example_path.name}): {label} | {detail}")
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
