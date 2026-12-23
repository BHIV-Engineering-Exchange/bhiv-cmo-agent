"""Phase 1 convergence tests for CMO-P1-04, CMO-P1-08, CMO-P1-13, and CMO-P1-15."""
import re
import pytest
from fastapi.testclient import TestClient

from evidence_rag.config import REPO_ROOT
from evidence_rag.evidence import CitationValidator
from evidence_rag.schemas import Chunk, RetrievedChunk
from evidence_rag.workflow import DecisionWorkflow
from evidence_rag.workflow_schemas import WorkflowRequest, WorkflowStatus
from evidence_rag.record_store import RecordStore
from evidence_rag.api.app import create_app
from evidence_rag.api import dependencies, cmo_store
from evidence_rag.api.masterdb_client import MasterDBPersistenceAdapter


@pytest.fixture(scope="module")
def convergence_client(tmp_path_factory):
    """Isolated FastAPI TestClient for Phase 1 convergence validation."""
    rec_dir = tmp_path_factory.mktemp("p1_records")
    gov_dir = tmp_path_factory.mktemp("p1_gov")

    temp_store = RecordStore(storage_dir=rec_dir)
    adapter = MasterDBPersistenceAdapter(
        base_url="http://127.0.0.1:8000",
        record_store=temp_store,
    )
    dependencies._persistence_adapter = adapter

    wf = DecisionWorkflow(record_store=temp_store)
    wf.ensure_index()
    dependencies._workflow_instance = wf

    cmo_store._cmo_store_instance = cmo_store.CMOStore(data_dir=gov_dir)
    app = create_app()
    with TestClient(app) as client:
        yield client


@pytest.fixture
def auth_headers():
    return {"Authorization": "Bearer mock-rs256-test-token"}


# -----------------------------------------------------------------------------
# CMO-P1-08 (QA-014): quote + char_offset (basis="chunk")
# -----------------------------------------------------------------------------
def test_cmo_p1_08_validate_citations_populates_quote_and_chunk_char_offset():
    validator = CitationValidator()
    chunk_text = (
        "## 2. Campaign Budget Ceilings\n"
        "The maximum allowable budget allocation for any individual marketing campaign is $50,000.00."
    )
    chunk = Chunk(
        chunk_id="DOC-MKT-002-C002",
        document_id="DOC-MKT-002",
        chunk_index=1,
        text=chunk_text,
    )
    retrieved = [RetrievedChunk(chunk=chunk, score=0.88, rank=1, raw_similarity=0.88)]
    answer = "The maximum allowable budget allocation for any individual marketing campaign is $50,000.00. [DOC-MKT-002:DOC-MKT-002-C002]"

    citations = validator.validate_citations(answer, retrieved)
    assert len(citations) == 1
    cit = citations[0]
    assert cit.is_valid is True
    assert cit.quote == "The maximum allowable budget allocation for any individual marketing campaign is $50,000.00."
    assert cit.char_offset is not None
    assert cit.char_offset.basis == "chunk"
    assert cit.char_offset.start >= 0
    assert cit.char_offset.end > cit.char_offset.start
    assert chunk_text[cit.char_offset.start:cit.char_offset.end] == cit.quote


def test_cmo_p1_08_workflow_verified_facts_include_char_offset(tmp_path):
    wf = DecisionWorkflow(
        config_path="configs/marketing_workflow.yaml",
        record_store=RecordStore(tmp_path / "wf_records"),
    )
    rec = wf.evaluate_proposal(
        WorkflowRequest(
            request_id="REQ-P1-08-OFFSET",
            title="Q4 LinkedIn Enterprise Growth",
            proposal_text="Allocate $30,000 to Paid Social LinkedIn Ads targeting Engineering Managers and CTOs.",
            requested_budget=30000.0,
            metadata={"channel": "Paid Social (LinkedIn Ads)"},
        )
    )
    assert rec.status == WorkflowStatus.AWAITING_APPROVAL
    assert rec.recommendation is not None
    chunk_map = {rc.chunk.chunk_id: rc.chunk.text for rc in rec.evidence_set}
    assert len(rec.recommendation.verified_facts) > 0
    for vf in rec.recommendation.verified_facts:
        assert vf.citation.quote
        assert vf.citation.char_offset is not None
        assert vf.citation.char_offset.basis == "chunk"
        c_text = chunk_map[vf.source_chunk_id]
        assert c_text[vf.citation.char_offset.start:vf.citation.char_offset.end] == vf.citation.quote


# -----------------------------------------------------------------------------
# CMO-P1-13: /api/v1/query v1.1.0 Contract Alignment & Freshness
# -----------------------------------------------------------------------------
def test_cmo_p1_13_query_answered_v1_1_fields_and_freshness(convergence_client, auth_headers):
    resp = convergence_client.post(
        "/api/v1/query",
        json={"query": "What is the maximum allowable budget allocation for any single Q4 campaign proposal?"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()

    assert data["schema_version"] == "v1.1.1"
    assert re.match(r"^TRC-(QRY-)?[0-9]{8}-[A-F0-9]{8}$", data["trace_id"])
    assert data["status"] == "ANSWERED"
    assert isinstance(data["confidence"], float) and 0.0 <= data["confidence"] <= 1.0
    assert isinstance(data["risks"], list)
    assert isinstance(data["limitations"], list)
    assert data["error"] is None

    # Evidence IDs match retrieved_evidence
    chunk_map = {item["chunk_id"]: item["text"] for item in data["retrieved_evidence"]}
    doc_set = {item["document_id"] for item in data["retrieved_evidence"]}
    assert len(data["evidence_ids"]["document_ids"]) >= 1
    assert len(data["evidence_ids"]["chunk_ids"]) >= 1
    assert set(data["evidence_ids"]["document_ids"]).issubset(doc_set)
    assert set(data["evidence_ids"]["chunk_ids"]).issubset(set(chunk_map.keys()))

    # Observed facts include quote + exact chunk char_offset
    assert len(data["observed_facts"]) >= 1
    for fact in data["observed_facts"]:
        cit = fact["citation"]
        offset = cit["char_offset"]
        assert offset is not None
        assert offset["basis"] == "chunk"
        assert chunk_map[cit["chunk_id"]][offset["start"]:offset["end"]] == cit["quote"]

    # Provenance & Freshness populated
    assert len(data["provenance"]) >= 1
    assert data["freshness"] is not None
    assert data["freshness"]["sla_hours"] == 48.0
    assert data["freshness"]["policy_status"] == "RATIFIED"
    assert len(data["freshness"]["results"]) >= 1


def test_cmo_p1_13_query_abstention_returns_null_confidence_and_empty_evidence(convergence_client, auth_headers):
    for query_text in (
        "What is the benchmark CTR or CAC for Linear TV campaigns?",
        "What are the safety procedures for offshore deep-sea oil drilling?",
    ):
        resp = convergence_client.post(
            "/api/v1/query",
            json={"query": query_text},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()

        assert data["schema_version"] == "v1.1.1"
        assert data["status"] == "INSUFFICIENT_EVIDENCE"
        assert data["confidence"] is None
        assert data["evidence_ids"] == {"document_ids": [], "chunk_ids": []}
        assert data["retrieved_evidence"] == []
        assert data["observed_facts"] == []
        assert data["recommendation"] is None
        assert len(data["unknowns"]) >= 1
        assert len(data["limitations"]) >= 1
        assert data["freshness"] is not None
        assert data["freshness"]["results"] == []


def test_cmo_p1_13_query_conflict_and_invalid_input(convergence_client, auth_headers):
    # Conflict case populates HIGH risk in risks list
    resp_conf = convergence_client.post(
        "/api/v1/query",
        json={"query": "What is the influencer and KOL partnership spend cap conflict?"},
        headers=auth_headers,
    )
    assert resp_conf.status_code == 200
    conf_data = resp_conf.json()
    assert conf_data["status"] == "CONFLICT_DETECTED"
    assert len(conf_data["risks"]) >= 1
    assert conf_data["risks"][0]["severity"] == "HIGH"

    # Control char triggers INVALID_INPUT with confidence=None and error object
    resp_err = convergence_client.post(
        "/api/v1/query",
        json={"query": "Valid prefix\x00bad"},
        headers=auth_headers,
    )
    assert resp_err.status_code == 200
    err_data = resp_err.json()
    assert err_data["status"] == "INVALID_INPUT"
    assert err_data["confidence"] is None
    assert err_data["freshness"] is None
    assert err_data["error"] is not None
    assert err_data["error"]["error_code"] == "INVALID_INPUT"


# -----------------------------------------------------------------------------
# CMO-P1-04: Explicit SIMULATED badges in Command Center API & index.html
# -----------------------------------------------------------------------------
def test_cmo_p1_04_command_center_responses_labeled_simulated(convergence_client, auth_headers):
    for path in (
        "/api/v1/dashboard/kpis",
        "/api/v1/dashboard/strategy-progress",
        "/api/v1/dashboard/campaign-portfolio",
        "/api/v1/dashboard/budget-summary",
        "/api/v1/dashboard/forecast-and-risks",
        "/api/v1/governance/recommendations",
        "/api/v1/governance/decision-queue",
    ):
        resp = convergence_client.get(path, headers=auth_headers)
        assert resp.status_code == 200
        assert resp.headers.get("X-CMO-Data-Status") == "SIMULATED"
        body = resp.json()
        assert body["data_status"] == "SIMULATED"
        assert body["simulated"] is True

    risks_resp = convergence_client.get("/api/v1/governance/risks", headers=auth_headers)
    assert risks_resp.status_code == 200
    assert risks_resp.headers.get("X-CMO-Data-Status") == "SIMULATED"
    for r in risks_resp.json():
        assert r["data_status"] == "SIMULATED"

    spa_resp = convergence_client.get("/")
    assert spa_resp.status_code == 200
    assert 'id="root"' in spa_resp.text

    static_dir = REPO_ROOT / "src" / "evidence_rag" / "api" / "static"
    html = (static_dir / "index.html").read_text(encoding="utf-8")
    assert 'id="root"' in html
    assert "Offline Fallback" not in html

    js_bundles = sorted((static_dir / "assets").glob("index-*.js"))
    assert js_bundles, "Expected built Vite JS bundle in static/assets/"
    bundle_text = "\n".join(p.read_text(encoding="utf-8") for p in js_bundles)
    assert "SIMULATED" in bundle_text
    assert "kpi-card" in bundle_text
    assert "panel-card" in bundle_text
    assert "unavailable" in bundle_text.lower()
    assert "Offline Fallback" not in bundle_text

    app_jsx = (REPO_ROOT / "frontend" / "src" / "App.jsx").read_text(encoding="utf-8")
    assert 'status="SIMULATED"' in app_jsx
    assert "unavailable" in app_jsx.lower()


# -----------------------------------------------------------------------------
# CMO-P1-15: CI workflow enforces Python 3.11.9 pytest gate
# -----------------------------------------------------------------------------
def test_cmo_p1_15_cicd_workflow_enforces_pytest_gate():
    cicd_text = (REPO_ROOT / ".github" / "workflows" / "cicd.yml").read_text(encoding="utf-8")
    assert "python:3.11.9-slim" in cicd_text
    assert "python -m pytest tests/ -v --tb=short" in cicd_text
    assert "needs: [validate, test]" in cicd_text
