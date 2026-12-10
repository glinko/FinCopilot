"""Staff HTTP shape/dispatch checks; authority/RLS are tested on real PostgreSQL."""

from contextlib import asynccontextmanager
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from fincopilot_api import staff_authority as authority
from fincopilot_api import staff_routes as routes
from fincopilot_api.app import create_app
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)

BASE = "/api/v1/staff-analysis"
PURPOSE = "customer_financial_analysis"
PERIOD = {"start": "2026-12-01", "end_exclusive": "2027-01-01"}


@pytest.fixture
def staff_http(settings, monkeypatch):
    principal = Principal(id=uuid4(), email=None)
    tenant, customer, workspace, account, transaction, specialist = (uuid4() for _ in range(6))
    document = authority.StaffDocument(
        document_id="sandbox-human-review-v1",
        document_version=1,
        document_digest="a" * 64,
        tenant_id=tenant,
        purpose=PURPOSE,
        content="Synthetic-only identified human review by administrators and authorized specialists.",
    )
    context = object()
    calls = []

    @asynccontextmanager
    async def browser(request, actor, selected):
        assert actor == principal and selected == tenant
        calls.append(("browser", request.method))
        yield context

    async def read_document(actual):
        assert actual is context
        calls.append(("document", None))
        return document

    async def current_authority(actual):
        assert actual is context
        calls.append(("current_authority", None))
        return authority.StaffAuthorityState(agreement=None, source_rights=None)

    async def agreement(actual, value):
        assert actual is context
        calls.append(("agreement", value))
        return authority.AgreementState.model_validate(
            {
                "customer_id": str(principal.id),
                "revision": value.expected_revision + 1,
                "state": {"accept": "accepted", "refuse": "refused", "withdraw": "withdrawn"}[
                    value.action
                ],
                "workspace_ids": value.workspace_ids,
                "account_ids": [str(account)],
                "fields": value.fields,
                **PERIOD,
                "later_sources": value.later_sources,
                "document_id": value.document_id,
                "document_version": value.document_version,
                "document_digest": value.document_digest,
                "recorded_at": "2026-12-09T12:00:00Z",
            }
        )

    async def source_rights(actual, value):
        assert actual is context
        calls.append(("source_rights", value))
        return authority.SourceRightsState.model_validate(
            {
                "customer_id": str(principal.id),
                "revision": value.expected_revision + 1,
                "active": value.active,
                "workspace_ids": value.workspace_ids,
                **PERIOD,
                "purpose": PURPOSE,
                "provider": "mock",
                "environment": "synthetic",
            }
        )

    async def delegate(actual, value):
        assert actual is context
        calls.append(("delegate", value))
        return authority.DelegationState.model_validate(
            {
                "recipient_id": value.recipient_id,
                "customer_id": value.customer_id,
                "profile": value.profile,
                "revision": value.expected_revision + 1,
                "active": value.active,
                "account_ids": value.account_ids,
                "fields": value.fields,
                **PERIOD,
            }
        )

    async def read(actual, value):
        assert actual is context
        calls.append(("read", value))
        if value.kind == "statistics":
            items = []
            statistics = [
                {
                    "currency": "USD",
                    "currency_exponent": 2,
                    "amount_minor": "9007199254740993",
                    "count": 3,
                }
            ]
        else:
            item = {
                "id": str(account if value.kind == "accounts" else transaction),
                "customer_id": str(customer),
                "workspace_id": str(workspace),
            }
            values = {
                "label": "Synthetic account",
                "account_type": "checking",
                "date": "2026-12-03",
                "amount_minor": "-9007199254740993",
                "currency": "USD",
                "currency_exponent": 2,
                "merchant": "Synthetic shop",
                "status": "posted",
            }
            item.update({key: values[key] for key in value.fields})
            items, statistics = [item], []
        return authority.StaffReadPage.model_validate(
            {
                "items": items,
                "statistics": statistics,
                "total_count": 3,
                "next_offset": value.offset + value.limit
                if value.offset + value.limit < 3
                else None,
                "revision": "b" * 64,
                "coverage": "authorized_selected_scope",
                "purpose": PURPOSE,
            }
        )

    async def audit_page(actual, limit, offset):
        assert actual is context
        calls.append(("audit", {"limit": limit, "offset": offset}))
        return authority.StaffAuditPage.model_validate(
            {
                "items": [
                    {
                        "id": str(uuid4()),
                        "actor_id": str(principal.id),
                        "customer_id": str(customer),
                        "action": "read_accounts",
                        "outcome": "allowed",
                        "revision": 1,
                        "recorded_at": "2026-12-09T12:00:00Z",
                    }
                ],
                "next_offset": None,
            }
        )

    def no_owner(*args, **kwargs):
        raise AssertionError("Staff must not use source Owner scope or impersonation")

    monkeypatch.setattr(routes, "browser_tenant_transaction", browser)
    for name, handler in (
        ("document", read_document),
        ("agreement", agreement),
        ("source_rights", source_rights),
        ("delegate", delegate),
        ("read", read),
        ("audit_page", audit_page),
    ):
        monkeypatch.setattr(authority, name, handler)
    monkeypatch.setattr("fincopilot_api.workspace_authorization.resolve_scope", no_owner)
    monkeypatch.setattr("fincopilot_api.analytics_scope.select_owner", no_owner)
    app = create_app(settings)
    monkeypatch.setattr(authority, "current_authority", current_authority)
    app.include_router(routes.router)
    app.dependency_overrides[require_principal] = lambda: principal
    headers = {"X-Tenant-Id": str(tenant), "X-Session-Generation": "d" * 64}
    identities = {
        "principal": principal.id,
        "customer": customer,
        "workspace": workspace,
        "account": account,
        "transaction": transaction,
        "specialist": specialist,
    }
    with TestClient(app) as client:
        yield client, headers, identities, document, calls


def query(kind="accounts", **updates):
    fields = (
        ["label", "currency"]
        if kind == "accounts"
        else ["amount_minor", "currency", "currency_exponent"]
    )
    return {"kind": kind, **PERIOD, "fields": fields, **updates}


def agreement_body(ids, document, action="accept", **updates):
    return {
        "workspace_ids": [str(ids["workspace"])],
        "expected_revision": 0,
        "action": action,
        "document_id": document.document_id,
        "document_version": document.document_version,
        "document_digest": document.document_digest,
        **PERIOD,
        "fields": ["label"],
        "later_sources": False,
        "request_id": str(uuid4()),
        **updates,
    }


def test_document_is_tenant_bound_sandbox_disclosure(staff_http):
    client, headers, _, document, calls = staff_http
    response = client.get(BASE + "/document", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json() == document.model_dump(mode="json")
    assert calls == [("browser", "GET"), ("document", None)]
    assert response.headers["cache-control"] == "no-store"


def test_current_authority_uses_only_verified_actor_and_selected_tenant(staff_http):
    client, headers, _, _, calls = staff_http
    response = client.get(BASE + "/authority", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json() == {"agreement": None, "source_rights": None}
    assert calls == [("browser", "GET"), ("current_authority", None)]
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "action,state",
    [
        ("accept", "accepted"),
        ("refuse", "refused"),
        ("withdraw", "withdrawn"),
    ],
)
def test_customer_decisions_preserve_revision_document_and_actual_actor(staff_http, action, state):
    client, headers, ids, document, calls = staff_http
    body = agreement_body(ids, document, action)
    response = client.post(BASE + "/agreement", headers=headers, json=body)
    assert response.status_code == 200, response.text
    assert response.json()["state"] == state
    assert response.json()["customer_id"] == str(ids["principal"])
    assert response.json()["document_digest"] == body["document_digest"]
    assert calls[0] == ("browser", "POST")
    assert str(calls[1][1].request_id) == body["request_id"]


@pytest.mark.parametrize("active", [True, False])
def test_source_rights_are_a_separate_explicit_mock_decision(staff_http, active):
    client, headers, ids, _, calls = staff_http
    body = {
        "workspace_ids": [str(ids["workspace"])],
        "expected_revision": 0,
        "active": active,
        **PERIOD,
        "request_id": str(uuid4()),
    }
    response = client.post(BASE + "/source-rights", headers=headers, json=body)
    assert response.status_code == 200, response.text
    assert response.json()["provider"] == "mock" and response.json()["environment"] == "synthetic"
    assert response.json()["active"] is active
    assert [name for name, _ in calls] == ["browser", "source_rights"]


@pytest.mark.parametrize("active", [True, False])
def test_delegation_and_revoke_forward_exact_scope_without_owner_resolution(staff_http, active):
    client, headers, ids, _, calls = staff_http
    body = {
        "recipient_id": str(ids["specialist"]),
        "customer_id": str(ids["customer"]),
        "expected_revision": 1,
        "profile": "account_reviewer",
        "active": active,
        "account_ids": [str(ids["account"])],
        "fields": ["label"],
        **PERIOD,
        "request_id": str(uuid4()),
    }
    response = client.post(BASE + "/delegations", headers=headers, json=body)
    assert response.status_code == 200, response.text
    assert response.json()["revision"] == 2 and response.json()["active"] is active
    assert response.json()["account_ids"] == body["account_ids"]
    assert [name for name, _ in calls] == ["browser", "delegate"]


@pytest.mark.parametrize("kind", ["accounts", "transactions"])
def test_identified_reads_omit_unrequested_fields_and_preserve_exact_units(staff_http, kind):
    client, headers, _, _, calls = staff_http
    response = client.post(BASE + f"/{kind}/query", headers=headers, json=query(kind))
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body["items"][0]) == {"id", "customer_id", "workspace_id", *query(kind)["fields"]}
    assert body["statistics"] == []
    assert body["coverage"] == "authorized_selected_scope" and body["purpose"] == PURPOSE
    if kind == "transactions":
        assert body["items"][0]["amount_minor"] == "-9007199254740993"
    assert [name for name, _ in calls] == ["browser", "read"]
    assert response.headers["cache-control"] == "no-store"


def test_customer_audit_page_is_bounded_and_has_no_financial_payload(staff_http):
    client, headers, _, _, calls = staff_http
    response = client.get(BASE + "/audit", headers=headers, params={"limit": 1, "offset": 2})
    assert response.status_code == 200, response.text
    assert set(response.json()["items"][0]) == {
        "id",
        "actor_id",
        "customer_id",
        "action",
        "outcome",
        "revision",
        "recorded_at",
    }
    assert calls[-1] == ("audit", {"limit": 1, "offset": 2})


@pytest.mark.parametrize(
    "kind,other",
    [
        ("accounts", "transactions"),
        ("transactions", "accounts"),
    ],
)
def test_route_kind_cannot_select_another_capability(staff_http, kind, other):
    client, headers, _, _, calls = staff_http
    response = client.post(BASE + f"/{kind}/query", headers=headers, json=query(other))
    assert response.status_code == 422 and calls == []


@pytest.mark.parametrize(
    "updates",
    [
        {"limit": 26},
        {"limit": True},
        {"offset": 10001},
        {"offset": -1},
        {"fields": ["provider_token"]},
        {"fields": ["label", "label"]},
        {"start": "2027-01-01"},
        {"source_owner_id": str(uuid4())},
    ],
)
def test_invalid_or_escalated_reads_fail_before_private_service(staff_http, updates):
    client, headers, _, _, calls = staff_http
    response = client.post(BASE + "/accounts/query", headers=headers, json=query(**updates))
    assert response.status_code == 422 and calls == []


@pytest.mark.parametrize(
    "fields",
    [
        ["amount_minor"],
        ["amount_minor", "currency"],
        ["amount_minor", "currency_exponent"],
    ],
)
def test_amount_without_explicit_currency_units_is_rejected(staff_http, fields):
    client, headers, _, _, calls = staff_http
    response = client.post(
        BASE + "/transactions/query", headers=headers, json=query("transactions", fields=fields)
    )
    assert response.status_code == 422 and calls == []


def test_deferred_statistics_has_no_public_staff_read_route(staff_http):
    client, headers, _, _, calls = staff_http
    response = client.post(BASE + "/statistics/query", headers=headers, json=query("transactions"))
    assert response.status_code == 404 and calls == []


def test_agreement_cannot_name_another_customer_or_fake_policy_parameters(staff_http):
    client, headers, ids, document, calls = staff_http
    for updates in (
        {"customer_id": str(ids["customer"])},
        {"later_sources": "true"},
        {"bank_token": "private-value-never-echo"},
    ):
        response = client.post(
            BASE + "/agreement", headers=headers, json=agreement_body(ids, document, **updates)
        )
        assert response.status_code == 422 and "private-value-never-echo" not in response.text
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
def test_current_browser_and_authority_errors_never_turn_into_zero(
    staff_http, monkeypatch, error, status
):
    client, headers, _, _, calls = staff_http

    @asynccontextmanager
    async def denied(*args):
        raise error
        yield

    monkeypatch.setattr(routes, "browser_tenant_transaction", denied)
    response = client.post(BASE + "/accounts/query", headers=headers, json=query())
    assert response.status_code == status and "private" not in response.text
    assert "total_count" not in response.text and calls == []


def test_missing_tenant_and_out_of_bounds_audit_are_denied(staff_http):
    client, headers, _, _, calls = staff_http
    assert client.get(BASE + "/document").status_code == 404
    for bounds in ({"limit": 26}, {"offset": 10001}, {"offset": -1}):
        assert client.get(BASE + "/audit", headers=headers, params=bounds).status_code == 422
    assert calls == []


@pytest.mark.parametrize(
    "error,status",
    [
        (FinancialAccessDenied("private"), 404),
        (FinancialConflict("private"), 409),
        (FinancialValidation("private"), 422),
    ],
)
def test_denied_read_audit_uses_a_new_transaction_after_rollback(
    staff_http, monkeypatch, error, status
):
    client, headers, _, _, _ = staff_http
    contexts = [object(), object()]
    events = []
    attempts = 0

    @asynccontextmanager
    async def browser(*args):
        nonlocal attempts
        index = attempts
        attempts += 1
        events.append(("begin", index))
        try:
            yield contexts[index]
        except Exception:
            events.append(("rollback", index))
            raise
        else:
            events.append(("commit", index))

    async def denied_read(context, value):
        assert context is contexts[0]
        events.append(("read", value.kind))
        raise error

    async def record(context, action):
        assert context is contexts[1]
        events.append(("audit", action))

    monkeypatch.setattr(routes, "browser_tenant_transaction", browser)
    monkeypatch.setattr(authority, "read", denied_read)
    monkeypatch.setattr(authority, "denied", record)
    response = client.post(BASE + "/accounts/query", headers=headers, json=query())
    assert response.status_code == status and "private" not in response.text
    assert attempts == 2
    assert events == [
        ("begin", 0),
        ("read", "accounts"),
        ("rollback", 0),
        ("begin", 1),
        ("audit", "read.accounts"),
        ("commit", 1),
    ]


@pytest.mark.parametrize("audit_failure", ["revoked_browser", "storage_unavailable"])
def test_failed_denial_audit_never_masks_original_denial_or_retries(
    staff_http, monkeypatch, audit_failure, caplog
):
    client, headers, _, _, _ = staff_http
    context = object()
    attempts = 0
    audit_calls = []

    @asynccontextmanager
    async def browser(*args):
        nonlocal attempts
        attempts += 1
        if attempts == 2 and audit_failure == "revoked_browser":
            raise HTTPException(401)
        yield context

    async def denied_read(*args):
        raise FinancialAccessDenied("private-source-identity")

    async def record(current, action):
        assert current is context
        audit_calls.append(action)
        raise RuntimeError("private-storage-diagnostics")

    monkeypatch.setattr(routes, "browser_tenant_transaction", browser)
    monkeypatch.setattr(authority, "read", denied_read)
    monkeypatch.setattr(authority, "denied", record)
    response = client.post(
        BASE + "/transactions/query", headers=headers, json=query("transactions")
    )
    assert response.status_code == 404 and attempts == 2
    assert audit_calls == ([] if audit_failure == "revoked_browser" else ["read.transactions"])
    assert "private-" not in response.text + caplog.text


def test_staff_schema_is_closed_and_keeps_source_credentials_out():
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(routes.router)
    schema = app.openapi()
    assert set(schema["paths"]) == {
        BASE + suffix
        for suffix in (
            "/document",
            "/authority",
            "/agreement",
            "/source-rights",
            "/delegations",
            "/accounts/query",
            "/transactions/query",
            "/audit",
        )
    }
    models = schema["components"]["schemas"]
    for name in (
        "AgreementDecision",
        "SourceRightsDecision",
        "DelegationDecision",
        "StaffReadQuery",
        "StaffRecord",
        "StaffStatistic",
        "StaffAuditItem",
    ):
        assert models[name]["additionalProperties"] is False
    assert not (
        {"provider_token", "account_number", "external_id", "oidc_subject"}
        & models["StaffRecord"]["properties"].keys()
    )
    assert models["StaffReadQuery"]["properties"]["limit"]["maximum"] == 25
