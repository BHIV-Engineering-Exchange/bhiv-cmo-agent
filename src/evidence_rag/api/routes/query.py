"""Knowledge QA query route wrapping evidence-grounded retrieval, freshness, and v1.1 output."""
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List
from fastapi import APIRouter, Depends

from evidence_rag.api.schemas import KnowledgeQueryRequest, KnowledgeQueryResponse
from evidence_rag.api.contract_validator import validate_intelligence_output
from evidence_rag.api.dependencies import get_workflow, require_tantra_token
from evidence_rag.evidence import CitationValidator
from evidence_rag.schemas import ResponseStatus
from evidence_rag.workflow import DecisionWorkflow
from evidence_rag.logging_config import setup_logger

logger = setup_logger("evidence_rag.api.routes.query")

router = APIRouter(tags=["Knowledge QA"])


def _build_provenance_entries(workflow: DecisionWorkflow, document_ids: List[str]) -> List[Dict[str, Any]]:
    """Build per-document provenance metadata aligned with cmo_provenance_metadata.schema.json."""
    if not document_ids:
        return []

    manifest_path = workflow.base_dir / workflow.config.corpus.manifest_path
    docs_by_id: Dict[str, Dict[str, Any]] = {}
    if manifest_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for entry in manifest.get("documents", []):
                doc_id = entry.get("document_id")
                if doc_id:
                    docs_by_id[doc_id] = entry
        except Exception as exc:
            logger.warning(f"Failed to read corpus manifest for provenance: {exc}")

    provenance: List[Dict[str, Any]] = []
    for doc_id in document_ids:
        entry = docs_by_id.get(doc_id, {})
        source_rel = entry.get("source")
        content_hash = entry.get("content_hash")
        if not content_hash and source_rel:
            src_path = workflow.base_dir / source_rel
            if src_path.exists():
                content_hash = hashlib.sha256(src_path.read_bytes()).hexdigest()
        provenance.append({
            "document_id": doc_id,
            "owner": entry.get("owner"),
            "rights": entry.get("rights", "SYNTHETIC_PREPROD_ONLY"),
            "access_classification": entry.get("access_classification", "INTERNAL_NON_PRODUCTION"),
            "provenance_ref": entry.get("provenance_ref") or source_rel,
            "source_type": entry.get("source_type", "unknown"),
            "version": entry.get("version", "1.0.0"),
            "content_hash": content_hash or "",
        })
    return provenance


def _build_response_freshness(
    workflow: DecisionWorkflow,
    document_ids: List[str],
    is_abstention: bool = False,
) -> Dict[str, Any]:
    """Evaluate response-level freshness via FreshnessValidator for cited/retrieved documents."""
    raw = workflow.check_corpus_freshness()
    sla_hours = float(raw.get("max_age_hours", 48.0))
    policy_status = raw.get("policy_status", "RATIFIED")

    if is_abstention or not document_ids:
        return {
            "sla_hours": sla_hours,
            "policy_status": policy_status,
            "requires_human_review": True if is_abstention else bool(raw.get("requires_human_review", False)),
            "non_fresh_document_ids": [],
            "results": [],
        }

    doc_set = set(document_ids)
    filtered_results = [
        {
            "document_id": r["document_id"],
            "status": r["status"],
            "is_fresh": r["is_fresh"],
            "requires_human_review": r["requires_human_review"],
            "age_hours": r.get("age_hours"),
            "max_age_hours": r.get("max_age_hours", sla_hours),
            "timestamp_checked": r.get("timestamp_checked"),
            "reason": r["reason"],
        }
        for r in raw.get("results", [])
        if r.get("document_id") in doc_set
    ]
    non_fresh = [r["document_id"] for r in filtered_results if not r.get("is_fresh")]
    return {
        "sla_hours": sla_hours,
        "policy_status": policy_status,
        "requires_human_review": len(non_fresh) > 0,
        "non_fresh_document_ids": non_fresh,
        "results": filtered_results,
    }


def _build_observed_facts(
    response_citations: List[Any],
    chunk_text_map: Dict[str, str],
    conflict: Any = None,
) -> List[Dict[str, Any]]:
    """Build v1.1 observed_facts from validated citations (with quote and char_offset) or conflict items."""
    facts: List[Dict[str, Any]] = []
    seen_keys = set()

    for cit in response_citations:
        if not cit.is_valid or not cit.quote or not cit.char_offset:
            continue
        if cit.chunk_id not in chunk_text_map:
            continue
        stmt = re.sub(r"^(?:-\s+|\*\s+|\d+\.\s+)", "", cit.quote).replace("**", "").strip()
        if not stmt:
            stmt = cit.quote
        cit_dict = cit.model_dump(exclude={"timestamp", "freshness"})
        key = (cit.document_id, cit.chunk_id, cit.quote)
        seen_keys.add(key)
        facts.append({
            "statement": stmt,
            "source_document_id": cit.document_id,
            "source_chunk_id": cit.chunk_id,
            "citation": cit_dict,
        })

    if conflict and getattr(conflict, "items", None):
        for item in conflict.items:
            chunk_text = chunk_text_map.get(item.chunk_id, "")
            quote, offset = CitationValidator.find_quote_span(chunk_text, item.statement)
            if not offset:
                continue
            key = (item.document_id, item.chunk_id, quote)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            facts.append({
                "statement": item.statement,
                "source_document_id": item.document_id,
                "source_chunk_id": item.chunk_id,
                "citation": {
                    "document_id": item.document_id,
                    "chunk_id": item.chunk_id,
                    "quote": quote,
                    "char_offset": offset.model_dump(),
                    "is_valid": True,
                    "validation_reason": "Verified conflicting source statement.",
                },
            })

    return facts


def _finalize_validated_query_response(
    candidate: KnowledgeQueryResponse,
    *,
    query_text: str,
    trace_id: str,
) -> KnowledgeQueryResponse:
    """Validate every /query response against cmo.intelligence_output.v1.1.1 at runtime (POD-06)."""
    try:
        validation = validate_intelligence_output(candidate.model_dump())
    except FileNotFoundError as exc:
        logger.error("POD-06 contract schema unavailable for trace_id=%s: %s", trace_id, exc)
        return KnowledgeQueryResponse(
            schema_version="v1.1.1",
            trace_id=trace_id,
            status="ERROR",
            evidence_ids={"document_ids": [], "chunk_ids": []},
            observed_facts=[],
            retrieved_evidence=[],
            provenance=[],
            freshness=None,
            confidence=None,
            inference=[],
            assumptions=[],
            unknowns=[
                "Canonical contract schema cmo.intelligence_output.v1.1.1 is unavailable in runtime."
            ],
            risks=[],
            recommendation=None,
            limitations=[str(exc)],
            error={
                "error_code": "CONTRACT_SCHEMA_UNAVAILABLE",
                "detail": str(exc),
            },
            query=query_text,
            answer="ERROR: Intelligence output contract schema is unavailable in this runtime.",
            citations=[],
            evidence=[],
        )
    if validation["valid"]:
        return candidate

    logger.error(
        "POD-06 runtime contract validation failed for trace_id=%s: %s",
        trace_id,
        validation["errors"],
    )
    return KnowledgeQueryResponse(
        schema_version="v1.1.1",
        trace_id=trace_id,
        status="ERROR",
        evidence_ids={"document_ids": [], "chunk_ids": []},
        observed_facts=[],
        retrieved_evidence=[],
        provenance=[],
        freshness=None,
        confidence=None,
        inference=[],
        assumptions=[],
        unknowns=[
            "Response failed cmo.intelligence_output.v1.1.1 runtime contract validation."
        ],
        risks=[],
        recommendation=None,
        limitations=[e["message"] for e in validation["errors"]],
        error={
            "error_code": "CONTRACT_VALIDATION_FAILED",
            "detail": "Runtime /query payload failed cmo.intelligence_output.v1.1.1 schema validation.",
            "validation_errors": validation["errors"],
        },
        query=query_text,
        answer="ERROR: Intelligence output failed cmo.intelligence_output.v1.1.1 runtime contract validation.",
        citations=[],
        evidence=[],
    )


@router.post("/query", response_model=KnowledgeQueryResponse)
def query_knowledge_base(
    req: KnowledgeQueryRequest,
    workflow: DecisionWorkflow = Depends(get_workflow),
    token: str = Depends(require_tantra_token("cmo.intelligence.read@v1", "cmo:query"))
) -> KnowledgeQueryResponse:
    """Ask an informational policy, benchmark, or marketing question without creating a proposal."""
    trace_id = f"TRC-QRY-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    try:
        response = workflow.ask_policy_question(req.query)

        # Error / invalid input / unavailable states fail closed with confidence=None
        if response.status in (
            ResponseStatus.INVALID_INPUT,
            ResponseStatus.INDEX_UNAVAILABLE,
            ResponseStatus.GENERATION_UNAVAILABLE,
        ):
            mapped_status = "INVALID_INPUT" if response.status == ResponseStatus.INVALID_INPUT else "ERROR"
            return _finalize_validated_query_response(
                KnowledgeQueryResponse(
                    schema_version="v1.1.1",
                    trace_id=trace_id,
                    status=mapped_status,
                    evidence_ids={"document_ids": [], "chunk_ids": []},
                    observed_facts=[],
                    retrieved_evidence=[],
                    provenance=[],
                    freshness=None,
                    confidence=None,
                    inference=[],
                    assumptions=[],
                    unknowns=[response.answer],
                    risks=[],
                    recommendation=None,
                    limitations=list(response.limitations or ["Execution halted prior to retrieval."]),
                    error={"error_code": response.status.value, "detail": response.answer},
                    query=req.query,
                    answer=response.answer,
                    citations=[],
                    evidence=[],
                ),
                query_text=req.query,
                trace_id=trace_id,
            )

        # Insufficient evidence abstention: empty evidence_ids/retrieved_evidence and confidence=None (CMO-P1-13)
        if response.status == ResponseStatus.INSUFFICIENT_EVIDENCE:
            freshness = _build_response_freshness(workflow, [], is_abstention=True)
            unknowns = [
                f"No document in the knowledge base contains sufficient verified evidence for: {req.query}"
            ]
            limitations = list(response.limitations or [
                "Retrieval did not meet the sufficiency threshold. No answer was generated."
            ])
            return _finalize_validated_query_response(
                KnowledgeQueryResponse(
                    schema_version="v1.1.1",
                    trace_id=trace_id,
                    status="INSUFFICIENT_EVIDENCE",
                    evidence_ids={"document_ids": [], "chunk_ids": []},
                    observed_facts=[],
                    retrieved_evidence=[],
                    provenance=[],
                    freshness=freshness,
                    confidence=None,
                    inference=[],
                    assumptions=[],
                    unknowns=unknowns,
                    risks=[],
                    recommendation=None,
                    limitations=limitations,
                    error=None,
                    query=req.query,
                    answer=response.answer,
                    citations=[],
                    evidence=[],
                ),
                query_text=req.query,
                trace_id=trace_id,
            )

        # ANSWERED or CONFLICT_DETECTED
        top_k = req.top_k or 5
        sliced_chunks = response.evidence[:top_k]
        evidence_data = [
            {
                "document_id": rc.chunk.document_id,
                "chunk_id": rc.chunk.chunk_id,
                "score": rc.score,
                "rank": rc.rank,
                "raw_similarity": rc.raw_similarity,
                "text": rc.chunk.text,
            }
            for rc in sliced_chunks
        ]
        chunk_text_map = {item["chunk_id"]: item["text"] for item in evidence_data}
        doc_ids = list(dict.fromkeys(item["document_id"] for item in evidence_data))
        chunk_ids = [item["chunk_id"] for item in evidence_data]

        citations_data = [c.model_dump() for c in response.citations]
        observed_facts = _build_observed_facts(
            response.citations,
            chunk_text_map,
            conflict=response.conflicting_evidence,
        )
        provenance = _build_provenance_entries(workflow, doc_ids)
        freshness = _build_response_freshness(workflow, doc_ids, is_abstention=False)

        limitations = list(response.limitations or [])
        if freshness.get("non_fresh_document_ids"):
            stale_str = ", ".join(freshness["non_fresh_document_ids"])
            limitations.append(
                f"Freshness SLA notice (cmo.market_intelligence.v2 / 48h): Retrieved source(s) [{stale_str}] require freshness review or static benchmark exemption."
            )

        risks: List[Dict[str, Any]] = []
        unknowns: List[str] = []
        if response.status == ResponseStatus.CONFLICT_DETECTED and response.conflicting_evidence:
            risks.append({
                "id": "RSK-CONFLICT-001",
                "risk": response.conflicting_evidence.description,
                "severity": "HIGH",
            })
            unknowns.append(
                f"Conflicting policy guidance detected on '{response.conflicting_evidence.topic}'; human policy resolution required."
            )

        return _finalize_validated_query_response(
            KnowledgeQueryResponse(
                schema_version="v1.1.1",
                trace_id=trace_id,
                status=response.status.value,
                evidence_ids={"document_ids": doc_ids, "chunk_ids": chunk_ids},
                observed_facts=observed_facts,
                retrieved_evidence=evidence_data,
                provenance=provenance,
                freshness=freshness,
                confidence=response.confidence,
                inference=[],
                assumptions=[],
                unknowns=unknowns,
                risks=risks,
                recommendation=None,
                limitations=limitations,
                error=None,
                query=req.query,
                answer=response.answer,
                citations=citations_data,
                evidence=evidence_data,
            ),
            query_text=req.query,
            trace_id=trace_id,
        )
    except Exception as e:
        logger.error(f"Error handling query request: {e}")
        return _finalize_validated_query_response(
            KnowledgeQueryResponse(
                schema_version="v1.1.1",
                trace_id=trace_id,
                status="ERROR",
                evidence_ids={"document_ids": [], "chunk_ids": []},
                observed_facts=[],
                retrieved_evidence=[],
                provenance=[],
                freshness=None,
                confidence=None,
                inference=[],
                assumptions=[],
                unknowns=["Answer could not be produced due to an internal query execution error."],
                risks=[],
                recommendation=None,
                limitations=[f"Query execution failed: {str(e)}"],
                error={"error_code": "QUERY_EXECUTION_ERROR", "detail": str(e)},
                query=req.query,
                answer=f"ERROR: Query execution error: {str(e)}",
                citations=[],
                evidence=[],
            ),
            query_text=req.query,
            trace_id=trace_id,
        )
