"""HTTP contracts with mocked financial authority; real RLS proof is integration-only."""

from contextlib import asynccontextmanager
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from fincopilot_api import analytics_scope
from fincopilot_api import recipient_analytics_routes as routes
from fincopilot_api.analytics_scope import EvidenceRef, RecipientSelection, RecipientSummary
from fincopilot_api.app import create_app
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_api.tenancy import TenantScope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)

BASE = "/api/v1/analytics/recipient"
FIELDS = {
    "id",
    "business_id",
    "amount_minor",
    "currency",
    "currency_exponent",
    "date",
    "merchant",
    "purpose",
}


@pytest.fixture
def recipient_http(settings, monkeypatch):
    principal = Principal(id=uuid4(), email=None)
    tenant = TenantScope(principal.id, uuid4(), 1, 1, "tenant_user")
    business = uuid4()
    items = [
        {
            "id": str(uuid4()),
            "business_id": str(business),
            "amount_minor": amount,
            "currency": "USD",
            "currency_exponent": 2,
            "date": "2026-12-01",
            "merchant": "Synthetic shop",
            "purpose": "business",
        }
        for amount in ("-9007199254740993", "-30")
    ]
    query = analytics_scope.RecipientQuery(
        business_id=business, projection_ids=tuple(row["id"] for row in items)
    )
    selection = RecipientSelection(query, tenant, "a" * 64, "b" * 64)
    evidence = tuple(
        EvidenceRef(
            kind="recipient",
            object_id=row["id"],
            scope_key=selection.scope_key,
            revision=analytics_scope.digest("recipient-evidence-v1", selection.scope_key, row),
        )
        for row in items
    )
    total = {
        "business_id": str(business),
        "currency": "USD",
        "currency_exponent": 2,
        "amount_minor": "9007199254741023",
        "count": 2,
    }
    value = RecipientSummary(
        {
            "status": "ready",
            "reason": None,
            "metric": "granted_business_expenses_v1",
            "coverage": "selected_grants_only",
            "items": items,
            "totals": [total],
            "groups": [{**total, "date": "2026-12-01", "merchant": "Synthetic shop"}],
            "revision": "b" * 64,
        },
        evidence,
        selection.scope_key,
        "c" * 64,
    )
    context = object()
    calls = []

    @asynccontextmanager
    async def operation(request, actor, selected_tenant):
        assert request.method == "POST" and actor == principal
        assert selected_tenant == tenant.tenant_id
        calls.append("recipient")
        yield context

    async def select(actual_context, requested):
        assert actual_context is context and requested == query
        calls.append("select")
        return selection

    async def summary(actual_context, selected):
        assert actual_context is context and selected == selection
        calls.append("current_summary")
        return value

    def no_owner(*args, **kwargs):
        raise AssertionError("Recipient route must never enter source Owner resolver")

    async def enabled(actual):
        assert actual is context

    monkeypatch.setattr(routes.analytics_scope, "require_dashboard", enabled)
    monkeypatch.setattr(routes, "recipient_operation", operation)
    monkeypatch.setattr(analytics_scope, "select_recipient", select)
    monkeypatch.setattr(analytics_scope, "recipient_summary", summary)
    monkeypatch.setattr(analytics_scope, "select_owner", no_owner)
    monkeypatch.setattr(analytics_scope, "resolve_read_scope", no_owner)
    app = create_app(settings)
    app.include_router(routes.router)
    app.dependency_overrides[require_principal] = lambda: principal
    headers = {"X-Tenant-Id": str(tenant.tenant_id), "X-Session-Generation": "d" * 64}
    with TestClient(app) as client:
        yield client, headers, query.model_dump(mode="json"), value, calls


def test_summary_is_current_granted_only_exact_and_minimized(recipient_http):
    client, headers, selection, value, calls = recipient_http
    response = client.post(BASE + "/summary", headers=headers, json=selection)
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"data", "evidence", "scope_key", "cache_key"}
    assert body["data"]["totals"][0]["amount_minor"] == "9007199254741023"
    assert body["data"]["items"][0]["amount_minor"] == "-9007199254740993"
    assert all(set(item) == FIELDS for item in body["data"]["items"])
    assert body["scope_key"] == value.scope_key
    assert calls == ["recipient", "select", "current_summary"]
    assert response.headers["cache-control"] == "no-store"


def test_evidence_page_has_matching_current_references_and_no_hidden_count(recipient_http):
    client, headers, selection, value, _ = recipient_http
    page = client.post(
        BASE + "/evidence/page", headers=headers, json={"selection": selection, "limit": 1}
    ).json()
    assert set(page) == {
        "items",
        "evidence",
        "scope_key",
        "revision",
        "cache_key",
        "offset",
        "limit",
        "next_offset",
        "coverage",
    }
    assert len(page["items"]) == len(page["evidence"]) == 1
    assert set(page["items"][0]) == FIELDS
    assert page["items"][0]["id"] == page["evidence"][0]["object_id"]
    assert page["revision"] == value.data["revision"] and page["next_offset"] == 1
    tail = client.post(
        BASE + "/evidence/page",
        headers=headers,
        json={"selection": selection, "limit": 1, "offset": 1},
    )
    assert tail.status_code == 200 and tail.json()["next_offset"] is None
    empty = client.post(
        BASE + "/evidence/page", headers=headers, json={"selection": selection, "offset": 100}
    )
    assert empty.status_code == 200 and empty.json()["items"] == []


def test_resolve_uses_current_recipient_authority_and_exact_eight_fields(recipient_http):
    client, headers, selection, value, calls = recipient_http
    response = client.post(
        BASE + "/evidence/resolve",
        headers=headers,
        json={"selection": selection, "reference": value.evidence[0].model_dump(mode="json")},
    )
    assert response.status_code == 200, response.text
    assert set(response.json()) == FIELDS
    assert response.json() == value.data["items"][0]
    assert calls == ["recipient", "select", "current_summary"]


@pytest.mark.parametrize(
    "changed,status",
    [
        ({"kind": "owner"}, 404),
        ({"scope_key": "f" * 64}, 404),
        ({"object_id": str(uuid4())}, 404),
        ({"revision": "f" * 64}, 409),
    ],
)
def test_wrong_or_stale_reference_is_not_a_source_resolver(recipient_http, changed, status):
    client, headers, selection, value, _ = recipient_http
    reference = {**value.evidence[0].model_dump(mode="json"), **changed}
    response = client.post(
        BASE + "/evidence/resolve",
        headers=headers,
        json={"selection": selection, "reference": reference},
    )
    assert response.status_code == status
    assert "amount_minor" not in response.text


@pytest.mark.parametrize(
    "bounds",
    [
        {"limit": 26},
        {"limit": 0},
        {"offset": 101},
        {"offset": -1},
        {"limit": True},
        {"offset": "1"},
        {"source_workspace_id": str(uuid4())},
    ],
)
def test_closed_body_and_strict_paging_reject_before_financial_reads(recipient_http, bounds):
    client, headers, selection, _, calls = recipient_http
    response = client.post(
        BASE + "/evidence/page", headers=headers, json={"selection": selection, **bounds}
    )
    assert response.status_code == 422
    assert calls == []


def test_selection_is_closed_missing_tenant_denied_and_errors_do_not_echo(recipient_http):
    client, headers, selection, _, calls = recipient_http
    response = client.post(
        BASE + "/summary",
        headers=headers,
        json={**selection, "bank_token": "synthetic-secret-never-echo"},
    )
    assert response.status_code == 422
    assert "synthetic-secret-never-echo" not in response.text
    assert client.post(BASE + "/summary", json=selection).status_code == 404
    assert client.get(BASE + "/summary", headers=headers).status_code == 405
    assert calls == []


@pytest.mark.parametrize(
    "error,status",
    [
        (FinancialAccessDenied("private"), 404),
        (FinancialConflict("private"), 409),
        (FinancialValidation("private"), 422),
        (RuntimeError("private"), 500),
        (HTTPException(403), 403),
        (HTTPException(401), 401),
    ],
)
def test_current_authority_and_browser_denials_are_preserved(
    recipient_http, monkeypatch, error, status
):
    client, headers, selection, _, calls = recipient_http

    @asynccontextmanager
    async def denied(*args):
        raise error
        yield

    monkeypatch.setattr(routes, "recipient_operation", denied)
    response = client.post(BASE + "/summary", headers=headers, json=selection)
    assert response.status_code == status and "private" not in response.text
    assert calls == []


def test_schema_uses_closed_selected_grant_contracts_only():
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(routes.router)
    document = app.openapi()
    assert set(document["paths"]) == {
        BASE + suffix
        for suffix in (
            "/summary",
            "/evidence/page",
            "/evidence/resolve",
        )
    }
    schemas = document["components"]["schemas"]
    assert set(schemas["BusinessProjection"]["properties"]) == FIELDS
    for name in (
        "RecipientQuery",
        "RecipientEvidencePageRequest",
        "RecipientEvidenceResolveRequest",
        "EvidenceRef",
    ):
        assert schemas[name]["additionalProperties"] is False
    assert schemas["RecipientEvidencePageRequest"]["properties"]["limit"]["maximum"] == 25
    assert schemas["RecipientEvidencePageRequest"]["properties"]["offset"]["maximum"] == 100


def test_disabled_dashboard_denies_before_recipient_selection(recipient_http, monkeypatch):
    client, headers, selection, _, calls = recipient_http

    async def denied(context):
        raise routes.FinancialAccessDenied()

    monkeypatch.setattr(analytics_scope, "require_dashboard", denied)
    response = client.post(BASE + "/summary", headers=headers, json=selection)
    assert response.status_code == 404
    assert calls == ["recipient"]
