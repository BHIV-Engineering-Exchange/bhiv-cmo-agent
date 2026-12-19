"""Functional and unit tests for ARTHA read-only integration and write-contract governance."""
import json
from typing import Any, Dict, List, Tuple
import httpx
import pytest
from fastapi.testclient import TestClient

from evidence_rag.api.app import create_app
from evidence_rag.api.artha_client import (
    ArthaClient,
    ArthaContractViolationError,
    parse_approved_write_contracts,
)
from evidence_rag.api.artha_schemas import ArthaContractSpec
from evidence_rag.api.dependencies import get_artha_client

AUTH_HEADERS = {"Authorization": "Bearer mock-rs256-test-token"}


def _make_mock_artha_client(
    *,
    read_only: bool = True,
    write_contract_approved: bool = False,
    approved_write_contracts: List[ArthaContractSpec] | None = None,
    recorded_calls: List[Tuple[str, str, Dict[str, str], Any]] | None = None,
    fail_with_error: bool = False,
) -> ArthaClient:
    """Build an ArthaClient backed by an offline httpx.MockTransport."""

    def handler(request: httpx.Request) -> httpx.Response:
        if recorded_calls is not None:
            body = json.loads(request.content.decode("utf-8")) if request.content else None
            recorded_calls.append(
                (request.method, str(request.url.path), dict(request.headers), body)
            )
        if fail_with_error:
            raise httpx.ConnectError("ARTHA connection refused", request=request)

        path = request.url.path
        if request.method == "GET" and path == "/api/health":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "message": "ARTHA API is running",
                    "version": "0.1.0",
                    "uptime": 128.4,
                },
            )
        if request.method == "GET" and path == "/api/v1/ledger/summary":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {
                        "assets": "500000.00",
                        "liabilities": "200000.00",
                        "equity": "250000.00",
                        "income": "100000.00",
                        "expenses": "50000.00",
                        "netIncome": "50000.00",
                        "isBalanced": True,
                        "balanceDifference": "0.00",
                    },
                },
            )
        if request.method == "GET" and path == "/api/v1/reports/dashboard":
            return httpx.Response(
                200,
                json={"success": True, "data": {"totalRevenue": "100000.00", "totalExpenses": "50000.00"}},
            )
        if request.method == "GET" and path == "/api/v1/expenses":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": [
                        {
                            "_id": "exp-mkt-01",
                            "category": "marketing",
                            "vendor": "LinkedIn Ads",
                            "amount": "15000.00",
                            "status": "approved",
                        }
                    ],
                },
            )
        if request.method == "GET" and path == "/api/v1/ledger/verify-chain":
            return httpx.Response(
                200,
                json={
                    "success": True,
                    "data": {"isValid": True, "totalEntries": 100, "chainLength": 100, "errors": []},
                },
            )
        if request.method == "GET" and path == "/api/v1/reports/profit-loss":
            return httpx.Response(
                200,
                json={"success": True, "data": {"revenue": "100000.00", "expenses": "50000.00", "netProfit": "50000.00"}},
            )
        if request.method == "POST" and path == "/api/v1/expenses":
            return httpx.Response(
                201,
                json={"success": True, "data": {"_id": "exp-new-99", "status": "pending_approval"}},
            )
        return httpx.Response(404, json={"success": False, "message": "Route not found"})

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    return ArthaClient(
        artha_url="http://artha.local:5000",
        api_token="artha-service-jwt",
        read_only=read_only,
        write_contract_approved=write_contract_approved,
        approved_write_contracts=approved_write_contracts or [],
        http_client=http_client,
    )


def test_parse_approved_write_contracts_fail_closed() -> None:
    assert parse_approved_write_contracts("") == []
    assert parse_approved_write_contracts("not-valid-json[") == []
    # JSON syntax error should fail closed
    assert parse_approved_write_contracts("[{bad json") == []

    # Comma-separated contract IDs do not grant write permissions
    plain_specs = parse_approved_write_contracts("cmo.artha_expense.v1, cmo.artha_budget.v1")
    assert len(plain_specs) == 2
    assert all(spec.allows_write is False and spec.allowed_paths == [] for spec in plain_specs)

    json_specs = parse_approved_write_contracts(
        json.dumps([
            {
                "contract_id": "cmo.artha_expense_proposal.v1",
                "approved": True,
                "allows_write": True,
                "allowed_methods": ["POST"],
                "allowed_paths": ["/api/v1/expenses"],
                "approved_by": "Pratik Bhuwad (PO)",
            }
        ])
    )
    assert len(json_specs) == 1
    assert json_specs[0].contract_id == "cmo.artha_expense_proposal.v1"
    assert json_specs[0].allows_write is True
    assert json_specs[0].allowed_paths == ["/api/v1/expenses"]


def test_artha_endpoints_require_bearer_auth() -> None:
    app = create_app()
    client = TestClient(app)
    for path in (
        "/api/v1/artha/status",
        "/api/v1/artha/economics",
        "/api/v1/artha/resources/ledger_summary",
    ):
        resp = client.get(path)
        assert resp.status_code == 401

    resp_write = client.post(
        "/api/v1/artha/write",
        json={"contract_id": "any", "method": "POST", "upstream_path": "/api/v1/expenses", "payload": {}},
    )
    assert resp_write.status_code == 401


def test_artha_unconfigured_or_unreachable_degrades_to_unknown() -> None:
    app = create_app()
    unconfigured = ArthaClient(artha_url="")
    app.dependency_overrides[get_artha_client] = lambda: unconfigured
    try:
        client = TestClient(app)
        status_resp = client.get("/api/v1/artha/status", headers=AUTH_HEADERS)
        assert status_resp.status_code == 200
        status_data = status_resp.json()
        assert status_data["connection_status"] == "ARTHA_UNCONNECTED"
        assert status_data["mode"] == "READ_ONLY"
        assert status_data["read_only"] is True
        assert status_resp.headers["X-ARTHA-Connection-Status"] == "ARTHA_UNCONNECTED"

        econ_resp = client.get("/api/v1/artha/economics", headers=AUTH_HEADERS)
        assert econ_resp.status_code == 200
        econ_data = econ_resp.json()
        assert econ_data["connection_status"] == "ARTHA_UNCONNECTED"
        assert econ_data["live_balance_status"] == "UNKNOWN"
        assert econ_data["ledger_summary"] is None
        assert econ_data["marketing_expenses"] == []
    finally:
        app.dependency_overrides.clear()

    unreachable = _make_mock_artha_client(fail_with_error=True)
    app.dependency_overrides[get_artha_client] = lambda: unreachable
    try:
        client = TestClient(app)
        econ_resp = client.get("/api/v1/artha/economics", headers=AUTH_HEADERS)
        assert econ_resp.status_code == 200
        econ_data = econ_resp.json()
        assert econ_data["connection_status"] == "ARTHA_UNCONNECTED"
        assert econ_data["live_balance_status"] == "UNKNOWN"
        assert econ_data["warnings"]
    finally:
        app.dependency_overrides.clear()


def test_artha_live_read_only_integration_and_default_write_block() -> None:
    recorded_calls: List[Tuple[str, str, Dict[str, str], Any]] = []
    artha = _make_mock_artha_client(recorded_calls=recorded_calls)
    app = create_app()
    app.dependency_overrides[get_artha_client] = lambda: artha

    try:
        client = TestClient(app)

        status_resp = client.get("/artha/status", headers=AUTH_HEADERS)
        assert status_resp.status_code == 200
        assert status_resp.json()["connection_status"] == "ARTHA_CONNECTED"
        assert status_resp.json()["read_only"] is True
        assert status_resp.headers["X-ARTHA-Mode"] == "READ_ONLY"

        econ_resp = client.get("/api/v1/artha/economics", headers=AUTH_HEADERS)
        assert econ_resp.status_code == 200
        econ = econ_resp.json()
        assert econ["connection_status"] == "ARTHA_CONNECTED"
        assert econ["live_balance_status"] == "LIVE"
        assert econ["ledger_summary"]["netIncome"] == "50000.00"
        assert econ["dashboard_summary"]["totalRevenue"] == "100000.00"
        assert len(econ["marketing_expenses"]) == 1
        assert econ["marketing_expenses"][0]["vendor"] == "LinkedIn Ads"
        assert econ["chain_integrity"]["isValid"] is True

        pl_resp = client.get(
            "/api/v1/artha/resources/reports_profit_loss?startDate=2026-01-01&endDate=2026-03-31",
            headers=AUTH_HEADERS,
        )
        assert pl_resp.status_code == 200
        assert pl_resp.json()["data"]["netProfit"] == "50000.00"

        bad_resource = client.get("/api/v1/artha/resources/unknown_table", headers=AUTH_HEADERS)
        assert bad_resource.status_code == 400

        # Attempt write with no approved write contract -> must be blocked 403 and NEVER reach ARTHA
        write_attempt = client.post(
            "/api/v1/artha/write",
            headers=AUTH_HEADERS,
            json={
                "contract_id": "cmo.artha_expense_proposal.v1",
                "method": "POST",
                "upstream_path": "/api/v1/expenses",
                "payload": {"vendor": "Meta Ads", "amount": "5000.00"},
            },
        )
        assert write_attempt.status_code == 403
        detail = write_attempt.json()["detail"]
        assert detail["error_code"] == "ARTHA_READ_ONLY_CONTRACT_REQUIRED"
        assert detail["read_only"] is True

        # Every upstream call made to ARTHA must be strictly GET with Authorization and X-Trace-Id
        assert recorded_calls
        assert all(method == "GET" for method, _, _, _ in recorded_calls)
        assert all("authorization" in hdrs and "x-trace-id" in hdrs for _, _, hdrs, _ in recorded_calls)
        assert len(artha.violation_log) == 1
    finally:
        app.dependency_overrides.clear()


def test_artha_contract_gated_write_allows_only_explicit_approved_scope() -> None:
    approved_contract = ArthaContractSpec(
        contract_id="cmo.artha_expense_proposal.v1",
        version="1.0.0",
        approved=True,
        allows_write=True,
        allowed_methods=["POST"],
        allowed_paths=["/api/v1/expenses"],
        approved_by="Pratik Bhuwad (PO)",
    )
    unapproved_contract = ArthaContractSpec(
        contract_id="cmo.artha_draft.v1",
        approved=False,
        allows_write=True,
        allowed_methods=["POST"],
        allowed_paths=["/api/v1/expenses"],
    )

    recorded_calls: List[Tuple[str, str, Dict[str, str], Any]] = []
    artha = _make_mock_artha_client(
        read_only=False,
        write_contract_approved=True,
        approved_write_contracts=[approved_contract, unapproved_contract],
        recorded_calls=recorded_calls,
    )
    app = create_app()
    app.dependency_overrides[get_artha_client] = lambda: artha

    try:
        client = TestClient(app)

        # 1. Exact approved contract + method + path succeeds
        ok_resp = client.post(
            "/api/v1/artha/write",
            headers=AUTH_HEADERS,
            json={
                "contract_id": "cmo.artha_expense_proposal.v1",
                "method": "POST",
                "upstream_path": "/api/v1/expenses",
                "payload": {"category": "marketing", "vendor": "Google Ads", "amount": "2500.00"},
            },
        )
        assert ok_resp.status_code == 200
        ok_body = ok_resp.json()
        assert ok_body["allowed"] is True
        assert ok_body["executed"] is True
        assert ok_body["result"]["_id"] == "exp-new-99"
        assert ok_resp.headers["X-ARTHA-Mode"] == "APPROVED_WRITE_ENABLED"

        # 2. Approved contract cannot hit unapproved ledger mutation path
        wrong_path = client.post(
            "/api/v1/artha/write",
            headers=AUTH_HEADERS,
            json={
                "contract_id": "cmo.artha_expense_proposal.v1",
                "method": "POST",
                "upstream_path": "/api/v1/ledger/entries",
                "payload": {},
            },
        )
        assert wrong_path.status_code == 403
        assert wrong_path.json()["detail"]["error_code"] == "ARTHA_CONTRACT_PATH_DENIED"

        # 3. Approved contract cannot use disallowed HTTP method (DELETE)
        wrong_method = client.post(
            "/api/v1/artha/write",
            headers=AUTH_HEADERS,
            json={
                "contract_id": "cmo.artha_expense_proposal.v1",
                "method": "DELETE",
                "upstream_path": "/api/v1/expenses",
                "payload": {},
            },
        )
        assert wrong_method.status_code == 403
        assert wrong_method.json()["detail"]["error_code"] == "ARTHA_CONTRACT_METHOD_DENIED"

        # 4. Unapproved contract ID is rejected
        unapproved = client.post(
            "/api/v1/artha/write",
            headers=AUTH_HEADERS,
            json={
                "contract_id": "cmo.artha_draft.v1",
                "method": "POST",
                "upstream_path": "/api/v1/expenses",
                "payload": {},
            },
        )
        assert unapproved.status_code == 403
        assert unapproved.json()["detail"]["error_code"] == "ARTHA_CONTRACT_NOT_APPROVED"

        # 5. Path traversal attempt is rejected before sending
        with pytest.raises(ArthaContractViolationError):
            artha.execute_contract_write(
                contract_id="cmo.artha_expense_proposal.v1",
                method="POST",
                upstream_path="/api/v1/expenses/../ledger/entries",
                payload={},
            )

        # Only the single authorized POST call hit ARTHA
        assert len(recorded_calls) == 1
        assert recorded_calls[0][0] == "POST"
        assert recorded_calls[0][1] == "/api/v1/expenses"
    finally:
        app.dependency_overrides.clear()


def test_artha_dashboard_url_normalization_html_fallback_and_token_precedence() -> None:
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), dict(request.headers)))
        if request.url.path == "/api/health":
            return httpx.Response(200, text="<!doctype html><html></html>", headers={"content-type": "text/html"})
        if request.url.path == "/api/v1/ledger/summary":
            return httpx.Response(
                401,
                json={"success": False, "message": "User not found", "trace_id": "TRC-20261212-TEST"},
            )
        return httpx.Response(404, json={"message": "not found"})

    client = ArthaClient(
        artha_url="https://artha.example.com/dashboard",
        api_token="scoped-artha-viewer-jwt",
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert client.artha_url == "https://artha.example.com"

    status = client.get_status(bearer_token="cmo-caller-token")
    assert status.connection_status.value == "ARTHA_UNCONNECTED"
    assert "HTML SPA fallback" in (status.fallback_reason or "")
    assert seen[0][0] == "https://artha.example.com/api/health"
    assert seen[0][1]["authorization"] == "Bearer scoped-artha-viewer-jwt"

    read_res = client.read_resource("ledger_summary", bearer_token="cmo-caller-token")
    assert read_res.connection_status.value == "ARTHA_UNCONNECTED"
    assert "User not found" in (read_res.fallback_reason or "")
    assert "TRC-20261212-TEST" in (read_res.fallback_reason or "")
