"""Capture local /api/v1/query responses for 8 gap-domain queries (VERIFIED NON-PRODUCTION)."""
import json
from pathlib import Path
from fastapi.testclient import TestClient

from evidence_rag.api.app import create_app
from evidence_rag.api.contract_validator import validate_intelligence_output

OUT_DIR = Path(
    r"c:\Users\rupam\OneDrive\Desktop\BHIV CMO Agent\bhiv-cmo-agent\CMO_V2_FULL_ECOSYSTEM_CONVERGENCE\LIVE_RESEARCH_EVIDENCE"
)
OUT_DIR.mkdir(parents=True, exist_ok=True)

QUERIES = [
    ("GAP-CUST-01", "Customer", "What is our current enterprise customer NPS score and churn rate by segment?"),
    ("GAP-COMP-01", "Competitor", "How does our enterprise pricing compare against our top three competitors?"),
    ("GAP-COMP-02", "Competitor", "What competitor ad campaigns or positioning changes occurred last quarter?"),
    ("GAP-PROD-01", "Product/GTM", "What is the launch timeline and GTM messaging for the AI Suite product?"),
    ("GAP-PROD-02", "Product/GTM", "Which product features are prioritized for the Q4 enterprise GTM rollout?"),
    ("GAP-REP-01", "Reputation", "What is our current brand sentiment and public reputation score across analyst reports?"),
    ("GAP-OPP-01", "Opportunity/Threat", "What emerging market opportunities or regulatory threats are documented for Q4?"),
    ("GAP-OPP-02", "Opportunity/Threat", "What channel cost inflation risks or competitive threats are verified in our corpus?"),
]


def main() -> None:
    client = TestClient(create_app())
    headers = {"Authorization": "Bearer cmo-session-dev-token"}
    summary = []
    for qid, domain, qtext in QUERIES:
        resp = client.post("/api/v1/query", json={"query": qtext}, headers=headers)
        data = resp.json()
        (OUT_DIR / f"{qid}.json").write_text(resp.text, encoding="utf-8")
        val = validate_intelligence_output(data)
        summary.append(
            {
                "id": qid,
                "domain": domain,
                "http_status": resp.status_code,
                "status": data.get("status"),
                "confidence": data.get("confidence"),
                "schema_version": data.get("schema_version"),
                "trace_id": data.get("trace_id"),
                "limitations": data.get("limitations"),
                "answer": data.get("answer"),
                "evidence_ids": data.get("evidence_ids"),
                "v1_1_1_valid": val.get("valid"),
                "v1_1_1_errors": val.get("errors"),
            }
        )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
