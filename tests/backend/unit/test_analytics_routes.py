"""P2-15 HTTP contracts over mocked service ports, not PostgreSQL authorization proof."""

from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from types import SimpleNamespace
from uuid import UUID

import httpx2 as httpx
import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fincopilot_api import analytics_routes as routes
from fincopilot_api.analytics_readiness import OwnerReadiness
from fincopilot_api.analytics_scope import AnalyticsQuery, OwnerSelection, OwnerWindow
from fincopilot_api.balance_analytics import OwnerBalances
from fincopilot_api.errors import (
    ErrorBoundaryMiddleware,
    RequestContextMiddleware,
    http_error,
    validation_error,
)
from fincopilot_api.identity import Principal
from fincopilot_api.income_cashflow import OwnerCashflow
from fincopilot_api.period_trends import OwnerTrends
from fincopilot_api.sessions import require_principal
from fincopilot_api.spending_analytics import OwnerSpending
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.tenancy import TenantScope
from fincopilot_financial_domain.balance_analytics import BalanceReport, BalanceRequest
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.income_cashflow import (
    CashflowReport,
    CashRequest,
    IncomeReport,
)
from fincopilot_financial_domain.metric_readiness import MetricProfile
from fincopilot_financial_domain.period_trends import DateWindow, PeriodPair, TrendReport
from fincopilot_financial_domain.spending_analytics import SpendingRequest, aggregate
from starlette.exceptions import HTTPException
from test_economic_contributions_invariants import contribution, record

USER, TENANT, WORKSPACE = UUID(int=1), UUID(int=2), UUID(int=1000)
SCOPE = TenantScope(USER, TENANT, 1, 1, "tenant_user")
NOW = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
PREFIX = "/api/v1/analytics/owner"
QUERY = {
    "view": "personal",
    "workspace_ids": [str(WORKSPACE)],
    "start": "2026-11-01",
    "end_exclusive": "2026-12-01",
}
ENDPOINTS = (
    "spending",
    "cashflow",
    "balances",
    "trends",
    "readiness",
    "evidence/page",
    "evidence/metric",
    "evidence/resolve",
)


def body(endpoint, **changes):
    extra = {
        "trends": {"previous_start": "2026-10-01", "previous_end_exclusive": "2026-11-01"},
        "readiness": {"metric_id": "gross_spending"},
        "evidence/metric": {
            "source_revision": "d" * 64,
            "transaction_ids": [str(UUID(int=4))],
        },
        "evidence/resolve": {
            "reference": {
                "kind": "owner",
                "object_id": str(UUID(int=4)),
                "scope_key": "a" * 64,
                "revision": "b" * 64,
            }
        },
    }.get(endpoint, {})
    return {"query": dict(QUERY), **extra, **changes}


def application(authenticated=True):
    app = FastAPI()
    app.include_router(routes.router)
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_middleware(ErrorBoundaryMiddleware)
    app.add_middleware(RequestContextMiddleware, telemetry=Telemetry("api"))
    # Missing-cookie authentication fails before calling these external ports.
    app.state.sessions_store = object()
    app.state.oidc = object()
    if authenticated:
        app.dependency_overrides[require_principal] = lambda: Principal(id=USER, email=None)
    return app


def install_ports(monkeypatch, *, failure=None):
    observed = []
    context = SimpleNamespace(scope=SCOPE)

    @asynccontextmanager
    async def operation(request, principal, tenant):
        assert request.method == "POST"
        assert principal.id == USER and tenant == TENANT
        observed.append(("transaction", context))
        yield context

    async def selected(actual, query):
        assert actual is context and isinstance(query, AnalyticsQuery)
        observed.append(("selection", query))
        if failure is not None:
            raise failure
        return OwnerSelection(query, SCOPE, (UUID(int=101),), "a" * 64, "b" * 64)

    async def enabled(actual):
        assert actual is context

    monkeypatch.setattr(routes.analytics_scope, "require_dashboard", enabled)
    monkeypatch.setattr(routes, "recipient_operation", operation)
    monkeypatch.setattr(routes.analytics_scope, "select_owner", selected)
    return context, observed


async def post(app, endpoint, data=None):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://localhost:18000"
    ) as client:
        return await client.post(
            PREFIX + "/" + endpoint,
            headers={"X-Tenant-ID": str(TENANT)},
            json=body(endpoint) if data is None else data,
        )


@pytest.mark.parametrize("endpoint", ENDPOINTS)
async def test_owner_analytics_requires_authentication_before_using_financial_ports(endpoint):
    response = await post(application(authenticated=False), endpoint)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "endpoint,data",
    [
        ("spending", body("spending", period="year")),
        ("spending", body("spending", profile={"status": "ready"})),
        ("spending", body("spending", evaluated_at=NOW.isoformat())),
        ("cashflow", body("cashflow", query={**QUERY, "coverage": "complete"})),
        ("balances", body("balances", calendar={"zone": "UTC"})),
        ("balances", body("balances", query={**QUERY, "workspace_ids": []})),
        ("spending", body("spending", query={**QUERY, "end_exclusive": QUERY["start"]})),
        ("readiness", body("readiness", freshness_hours=24)),
        ("evidence/page", body("evidence/page", limit=0)),
        ("evidence/page", body("evidence/page", limit=26)),
        ("evidence/page", body("evidence/page", limit=True)),
        ("evidence/page", body("evidence/page", cursor="not-a-uuid")),
        (
            "evidence/resolve",
            body(
                "evidence/resolve",
                reference={
                    **body("evidence/resolve")["reference"],
                    "kind": "recipient",
                },
            ),
        ),
    ],
    ids=[
        "bad-bucket",
        "caller-policy",
        "caller-clock",
        "caller-coverage",
        "caller-calendar",
        "empty-scope",
        "empty-period",
        "caller-freshness",
        "zero-limit",
        "oversize-limit",
        "boolean-limit",
        "invalid-cursor",
        "recipient-reference-on-owner-port",
    ],
)
async def test_closed_owner_requests_reject_caller_authority_and_invalid_bounds(
    monkeypatch, endpoint, data
):
    _, calls = install_ports(monkeypatch)
    response = await post(application(), endpoint, data)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert not calls
    assert "complete" not in response.text and "not-a-uuid" not in response.text


@pytest.mark.parametrize(
    "error,status,code",
    [
        (FinancialAccessDenied("private-scope"), 404, "not_found"),
        (FinancialConflict("private-revision"), 409, "conflict"),
        (FinancialValidation("private-request"), 422, "validation_error"),
    ],
)
@pytest.mark.parametrize("endpoint", ENDPOINTS)
async def test_owner_denial_or_revision_conflict_is_an_error_never_a_zero_metric(
    monkeypatch, endpoint, error, status, code
):
    install_ports(monkeypatch, failure=error)
    response = await post(application(), endpoint)
    assert response.status_code == status
    assert set(response.json()) == {"error"}
    assert response.json()["error"]["code"] == code
    assert "private-" not in response.text and "amount_minor" not in response.text
    assert response.headers["cache-control"] == "no-store"


async def test_spending_routes_actual_typed_large_money_and_server_policy(monkeypatch):
    context, calls = install_ports(monkeypatch)
    app = application()
    profile = MetricProfile("http-contract-fixture", "v1", ())
    app.state.analytics_profile = profile
    captured = []

    async def producer(actual, selection, evaluated_at, *, profile, period):
        assert actual is context and selection.query.start == date(2026, 11, 1)
        assert evaluated_at.tzinfo is not None
        captured.append((evaluated_at, profile, period))
        report = aggregate(
            (contribution(record(1, -9007199254740993, economic_type="expense", confirmed=True)),),
            SpendingRequest(selection.query.start, selection.query.end_exclusive, period=period),
        )
        return OwnerSpending(
            report,
            selection.scope_key,
            selection.authority_revision,
            "c" * 64,
            "d" * 64,
            evaluated_at,
        )

    monkeypatch.setattr(routes.spending_analytics, "owner", producer)
    response = await post(app, "spending", body("spending", period="day"))
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["report"]["groups"][0]["observed"]["gross"]["amount_minor"] == "9007199254740993"
    assert result["report"]["groups"][0]["complete"] is None
    assert result["report"]["request"]["start"] == QUERY["start"]
    assert result["scope_key"] == "a" * 64 and result["source_revision"] == "d" * 64
    assert captured[0][1:] == (profile, "day")
    assert [item[0] for item in calls] == ["transaction", "selection"]


@pytest.mark.parametrize("endpoint", ["cashflow", "balances", "trends", "readiness"])
async def test_owner_producers_receive_current_selection_and_absent_policy_is_not_invented(
    monkeypatch, endpoint
):
    context, calls = install_ports(monkeypatch)
    captured = []

    async def producer(actual, selection, *arguments, **kwargs):
        assert actual is context
        captured.append((selection, arguments, kwargs))
        if endpoint == "cashflow":
            evaluated_at = arguments[0]
            request = SpendingRequest(selection.query.start, selection.query.end_exclusive)
            return OwnerCashflow(
                IncomeReport(request, ()),
                CashflowReport(CashRequest(request.start, request.end_exclusive), ()),
                selection.scope_key,
                selection.authority_revision,
                "c" * 64,
                "d" * 64,
                evaluated_at,
            )
        if endpoint == "balances":
            evaluated_at = arguments[0]
            return OwnerBalances(
                BalanceReport(BalanceRequest(evaluated_at), (), (), ()),
                selection.scope_key,
                selection.authority_revision,
                "c" * 64,
                evaluated_at,
                False,
                (),
            )
        if endpoint == "trends":
            periods, evaluated_at = arguments
            assert periods == PeriodPair(
                DateWindow(date(2026, 11, 1), date(2026, 12, 1)),
                DateWindow(date(2026, 10, 1), date(2026, 11, 1)),
                "custom",
            )
            return OwnerTrends(
                TrendReport(periods, (), ()),
                selection.scope_key,
                selection.authority_revision,
                "c" * 64,
                "d" * 64,
                "e" * 64,
                evaluated_at,
                "f" * 64,
                "1" * 64,
                "2" * 64,
                selection.query.model_copy(
                    update={
                        "start": periods.previous.start,
                        "end_exclusive": periods.previous.end_exclusive,
                    }
                ),
            )
        metric_id, evaluated_at = arguments
        assert metric_id == "gross_spending"
        return OwnerReadiness(
            metric_id,
            "not_ready",
            (),
            selection.scope_key,
            selection.authority_revision,
            "c" * 64,
            evaluated_at,
        )

    module = {
        "cashflow": routes.income_cashflow,
        "balances": routes.balance_analytics,
        "trends": routes.period_trends,
        "readiness": routes.analytics_readiness,
    }[endpoint]
    monkeypatch.setattr(module, "evaluate_owner" if endpoint == "readiness" else "owner", producer)
    response = await post(application(), endpoint)
    assert response.status_code == 200, response.text
    assert captured[0][2]["profile"] is None
    assert captured[0][0].query.workspace_ids == (WORKSPACE,)
    assert response.json()["authority_revision"] == "b" * 64
    if endpoint == "readiness":
        assert response.json()["status"] == "not_ready" and response.json()["value"] is None
    assert [item[0] for item in calls] == ["transaction", "selection"]


async def test_owner_evidence_page_retains_current_revisions_and_bounded_continuation(monkeypatch):
    context, _ = install_ports(monkeypatch)
    cursor, following = UUID(int=90), UUID(int=91)

    async def page(actual, selection, cursor, limit):
        assert actual is context and cursor == UUID(int=90) and limit == 7
        return OwnerWindow(
            (), (), selection.scope_key, "c" * 64, "d" * 64, cursor, limit, following
        )

    monkeypatch.setattr(routes.analytics_scope, "owner_records", page)
    response = await post(
        application(), "evidence/page", body("evidence/page", cursor=str(cursor), limit=7)
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["items"] == [] and result["evidence"] == []
    assert result["coverage"] == "bounded_local_window"
    assert result["next_cursor"] == str(following)
    assert result["revision"] == "c" * 64 and result["cache_key"] == "d" * 64


def test_owner_openapi_declares_closed_typed_read_contracts_and_error_envelopes():
    document = application().openapi()
    assert set(document["paths"]) == {PREFIX + "/" + item for item in ENDPOINTS}
    schemas = document["components"]["schemas"]
    for endpoint in ENDPOINTS:
        operation = document["paths"][PREFIX + "/" + endpoint]["post"]
        assert operation["requestBody"]["required"] is True
        ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
        assert schemas[ref.rsplit("/", 1)[-1]]["additionalProperties"] is False
        assert operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
        for status in ("401", "403", "404", "409", "422", "503"):
            assert operation["responses"][status]["content"]["application/json"]["schema"][
                "$ref"
            ].endswith("/ErrorEnvelope")
    money = schemas["MoneyValue"]["properties"]["amount_minor"]
    assert money["type"] == "string"


@pytest.mark.parametrize("endpoint", ["trends", "insights/refresh"])
@pytest.mark.parametrize(
    "field,value",
    [
        ("previous_start", "2026-10-01T00:00:00Z"),
        ("previous_start", 1790812800),
        ("previous_end_exclusive", "2026-11-01T00:00:00Z"),
        ("previous_end_exclusive", 1793491200),
    ],
)
async def test_comparison_http_rejects_datetime_and_epoch_coercion_before_financial_reads(
    monkeypatch, endpoint, field, value
):
    from fincopilot_api.analytics_lifecycle_routes import router as lifecycle_router

    _, observed = install_ports(monkeypatch)
    app = application()
    app.include_router(lifecycle_router)
    payload = {
        "query": QUERY,
        "previous_start": "2026-10-01",
        "previous_end_exclusive": "2026-11-01",
        field: value,
    }
    if endpoint == "insights/refresh":
        payload["confirmed"] = True
    response = await post(app, endpoint, payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert observed == []


async def test_disabled_dashboard_denies_before_owner_selection(monkeypatch):
    _, observed = install_ports(monkeypatch)

    async def denied(context):
        raise routes.FinancialAccessDenied()

    monkeypatch.setattr(routes.analytics_scope, "require_dashboard", denied)
    response = await post(application(authenticated=True), "spending")
    assert response.status_code == 404
    assert [name for name, _ in observed] == ["transaction"]
