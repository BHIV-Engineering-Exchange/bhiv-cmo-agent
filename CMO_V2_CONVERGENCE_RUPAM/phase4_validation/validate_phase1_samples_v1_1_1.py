"""Validate exported Phase 1 API samples from origin/feat/cmo-v2-convergence-po against v1.1.0 schema."""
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
SAMPLES_DIR = BASE_DIR / "samples"
SCHEMA_PATH = (
    BASE_DIR.parent
    / "CMO_INTELLIGENCE_OUTPUT_CONTRACTS"
    / "v1.1.1"
    / "intelligence_output.v1.1.1.schema.json"
)


def format_path(error) -> str:
    """Return a readable JSON path for a validation error."""
    parts = [str(p) for p in error.absolute_path]
    return ".".join(parts) if parts else "<root>"


def unwrap_payload(data) -> tuple[str, dict | None, list[str]]:
    """Return (mode, payload, top_keys). mode is 'direct', 'unwrapped', or 'unclear'."""
    if not isinstance(data, dict):
        return "unclear", None, []
    top_keys = list(data.keys())
    if "schema_version" in data and "status" in data:
        return "direct", data, top_keys
    if isinstance(data.get("response"), dict) and "schema_version" in data["response"]:
        return "unwrapped", data["response"], top_keys
    if isinstance(data.get("body"), dict) and "schema_version" in data["body"]:
        return "unwrapped", data["body"], top_keys
    return "unclear", None, top_keys


def check_a_answered_citations(payload: dict) -> tuple[str, str]:
    if payload.get("status") != "ANSWERED":
        return "NOT APPLICABLE", "status is not ANSWERED"
    ev = payload.get("evidence_ids")
    if not isinstance(ev, dict):
        return "FAIL", "evidence_ids must be an object"
    doc_ids = ev.get("document_ids")
    chunk_ids = ev.get("chunk_ids")
    if not isinstance(doc_ids, list) or not isinstance(chunk_ids, list) or (len(doc_ids) == 0 and len(chunk_ids) == 0):
        return "FAIL", "evidence_ids must contain at least one document_id or chunk_id"
    facts = payload.get("observed_facts")
    if not isinstance(facts, list) or len(facts) == 0:
        return "FAIL", "observed_facts must be non-empty for ANSWERED"
    for idx, fact in enumerate(facts):
        cit = fact.get("citation") if isinstance(fact, dict) else None
        if not isinstance(cit, dict):
            return "FAIL", f"observed_facts[{idx}].citation missing"
        if not isinstance(cit.get("quote"), str) or not cit["quote"]:
            return "FAIL", f"observed_facts[{idx}].citation.quote must be non-empty"
        if not isinstance(cit.get("char_offset"), dict):
            return "FAIL", f"observed_facts[{idx}].citation.char_offset must be an object"
    return "PASS", "at least one evidence_id and all citations have quote and char_offset"


def check_b_chunk_offsets(payload: dict) -> tuple[str, str]:
    if payload.get("status") != "ANSWERED":
        return "NOT APPLICABLE", "status is not ANSWERED"
    retrieved = payload.get("retrieved_evidence")
    facts = payload.get("observed_facts")
    if not isinstance(retrieved, list) or not isinstance(facts, list):
        return "FAIL", "retrieved_evidence and observed_facts must be lists"
    chunk_map = {
        item["chunk_id"]: item["text"]
        for item in retrieved
        if isinstance(item, dict) and isinstance(item.get("chunk_id"), str) and isinstance(item.get("text"), str)
    }
    checked = 0
    for idx, fact in enumerate(facts):
        cit = fact.get("citation") if isinstance(fact, dict) else None
        if not isinstance(cit, dict):
            continue
        offset = cit.get("char_offset")
        if not isinstance(offset, dict) or offset.get("basis") != "chunk":
            continue
        checked += 1
        cid = cit.get("chunk_id")
        quote = cit.get("quote")
        start = offset.get("start")
        end = offset.get("end")
        if cid not in chunk_map:
            return "FAIL", f"observed_facts[{idx}].citation.chunk_id {cid!r} not in retrieved_evidence"
        if not isinstance(start, int) or not isinstance(end, int) or start < 0 or end <= start:
            return "FAIL", f"observed_facts[{idx}].citation.char_offset invalid range ({start}, {end})"
        text = chunk_map[cid]
        if end > len(text) or text[start:end] != quote:
            return "FAIL", f"quote mismatch at {cid}[{start}:{end}]"
    if checked == 0:
        return "NOT APPLICABLE", "no citations with basis='chunk'"
    return "PASS", f"{checked} citation(s) matched retrieved_evidence text at char_offset (basis=chunk)"


def check_c_abstention(payload: dict) -> tuple[str, str]:
    if payload.get("status") != "INSUFFICIENT_EVIDENCE":
        return "NOT APPLICABLE", "status is not INSUFFICIENT_EVIDENCE"
    ev = payload.get("evidence_ids")
    if not isinstance(ev, dict):
        return "FAIL", "evidence_ids must be an object"
    if (ev.get("document_ids") or []) or (ev.get("chunk_ids") or []):
        return "FAIL", "evidence_ids must be empty"
    if payload.get("confidence") is not None:
        return "FAIL", f"confidence must be null, got {payload.get('confidence')!r}"
    unknowns = payload.get("unknowns")
    if not isinstance(unknowns, list) or len(unknowns) == 0:
        return "FAIL", "unknowns must be a non-empty list"
    return "PASS", "empty evidence_ids, confidence=null, non-empty unknowns"


def check_d_error(payload: dict) -> tuple[str, str]:
    if payload.get("status") != "ERROR":
        return "NOT APPLICABLE", "status is not ERROR"
    if not isinstance(payload.get("error"), dict):
        return "FAIL", "error must be a non-null object"
    if payload.get("confidence") is not None:
        return "FAIL", f"confidence must be null, got {payload.get('confidence')!r}"
    return "PASS", "error object present and confidence=null"


def check_e_trace_id(payload: dict) -> tuple[str, str]:
    tid = payload.get("trace_id")
    if isinstance(tid, str) and tid.strip():
        return "PASS", f"trace_id={tid}"
    return "FAIL", "trace_id is missing or empty"


def main() -> int:
    if not SCHEMA_PATH.exists():
        print(f"CHECK ERROR | Schema not found: {SCHEMA_PATH}")
        return 1

    try:
        with SCHEMA_PATH.open("r", encoding="utf-8-sig") as f:
            schema = json.load(f)
        Draft202012Validator.check_schema(schema)
        print(f"{SCHEMA_PATH.name}: PASS (valid Draft 2020-12 JSON Schema)")
    except SchemaError as exc:
        print(f"{SCHEMA_PATH.name}: FAIL | reason={exc.message}")
        return 1
    except Exception as exc:
        print(f"CHECK ERROR | Failed loading schema: {exc}")
        return 1

    sample_files = sorted(SAMPLES_DIR.glob("*.json"))
    validator = Draft202012Validator(schema)

    passed_count = 0
    failed_count = 0
    unclear_count = 0

    for sample_path in sample_files:
        try:
            with sample_path.open("r", encoding="utf-8-sig") as f:
                raw_data = json.load(f)
        except Exception as exc:
            print(f"{sample_path.name}: CHECK ERROR | Failed to parse JSON ({exc})")
            failed_count += 1
            continue

        try:
            mode, payload, top_keys = unwrap_payload(raw_data)
        except Exception as exc:
            print(f"{sample_path.name}: CHECK ERROR | Failed inspecting shape ({exc})")
            failed_count += 1
            continue

        if mode == "unclear":
            print(f"{sample_path.name}: SHAPE UNCLEAR | top_level_keys={top_keys}")
            unclear_count += 1
            continue

        if mode == "unwrapped":
            print(f"{sample_path.name}: top_level_keys={top_keys} (unwrapped response)")

        sample_ok = True
        try:
            errors = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
            if errors:
                sample_ok = False
                for err in errors:
                    print(f"{sample_path.name}: FAIL | path={format_path(err)} | reason={err.message}")
            else:
                print(f"{sample_path.name}: PASS (schema)")
        except Exception as exc:
            sample_ok = False
            print(f"{sample_path.name}: CHECK ERROR | {exc}")

        checks = [
            ("a. ANSWERED evidence & citations", check_a_answered_citations),
            ("b. ANSWERED basis=chunk offset", check_b_chunk_offsets),
            ("c. INSUFFICIENT_EVIDENCE invariants", check_c_abstention),
            ("d. ERROR invariants", check_d_error),
            ("e. trace_id present", check_e_trace_id),
        ]
        for label, fn in checks:
            try:
                status_str, detail = fn(payload)
                print(f"  {label}: {status_str} | {detail}")
                if status_str == "FAIL":
                    sample_ok = False
            except Exception as exc:
                sample_ok = False
                print(f"  {label}: CHECK ERROR | {exc}")

        if sample_ok:
            passed_count += 1
        else:
            failed_count += 1

    print(f"{len(sample_files)} samples: {passed_count} passed, {failed_count} failed, {unclear_count} unclear")
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
