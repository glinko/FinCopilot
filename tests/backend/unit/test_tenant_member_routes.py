"""Membership HTTP contract checks; actual administration authority uses PostgreSQL."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from fincopilot_api import tenant_member_routes as routes
from fincopilot_api import tenant_members as members
from fincopilot_api.app import create_app
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)


@pytest.fixture
def member_http(settings, monkeypatch):
    actor = Principal(id=uuid4(), email=None)
    tenant, user = uuid4(), uuid4()
    context = object()
    real_operation = routes.member_operation
    calls = []
    state = members.TenantMember(
        tenant_id=tenant, user_id=user, role="tenant_user", active=True, version=7
    )

    @asynccontextmanager
    async def operation(request, principal, selected, *, write=False):
        assert principal == actor and selected == tenant
        calls.append(("context", request.method, write))
        yield context

    async def read_members(current, *, limit, offset):
        assert current is context
        calls.append(("list", limit, offset))
        return members.TenantMemberPage(
            tenant_id=tenant, items=[state], limit=limit, offset=offset, has_more=False
        )

    async def read_member(current, selected_user):
        assert current is context and selected_user == user
        calls.append(("detail", selected_user))
        return state

    async def change_member(current, selected_user, value):
        assert current is context and selected_user == user
        calls.append(("change", value))
        return members.TenantMember(
            tenant_id=tenant,
            user_id=user,
            role=value.role,
            active=value.active,
            version=value.expected_version + 1,
        )

    async def read_audit(current, *, limit, offset):
        assert current is context
        calls.append(("audit", limit, offset))
        return members.TenantMemberAuditPage(
            tenant_id=tenant, items=[], limit=limit, offset=offset, has_more=False
        )

    monkeypatch.setattr(routes, "member_operation", operation)
    for name, function in (
        ("read_members", read_members),
        ("read_member", read_member),
        ("change_member", change_member),
        ("read_audit", read_audit),
    ):
        monkeypatch.setattr(members, name, function)
    app = create_app(settings)
    app.dependency_overrides[require_principal] = lambda: actor
    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client,
            tenant=tenant,
            user=user,
            actor=actor,
            state=state,
            context=context,
            calls=calls,
            base="/api/v1/tenants/" + str(tenant) + "/members",
            operation=operation,
            real_operation=real_operation,
        )


def body(**updates):
    return {
        "expected_version": 7,
        "role": "tenant_user",
        "active": False,
        "idempotency_key": str(uuid4()),
        **updates,
    }


def test_member_reads_use_selected_browser_context_and_closed_minimal_shapes(member_http):
    fixture = member_http
    response = fixture.client.get(fixture.base, params={"limit": 1, "offset": 2})
    assert response.status_code == 200, response.text
    assert response.json() == {
        "tenant_id": str(fixture.tenant),
        "items": [fixture.state.model_dump(mode="json")],
        "limit": 1,
        "offset": 2,
        "has_more": False,
    }
    assert fixture.calls == [("context", "GET", False), ("list", 1, 2)]
    assert response.headers["cache-control"] == "no-store"
    fixture.calls.clear()
    detail = fixture.client.get(fixture.base + "/" + str(fixture.user))
    assert detail.status_code == 200 and detail.json() == fixture.state.model_dump(mode="json")
    assert fixture.calls == [("context", "GET", False), ("detail", fixture.user)]
    fixture.calls.clear()
    audit = fixture.client.get(fixture.base + "/audit", params={"limit": 2, "offset": 3})
    assert audit.status_code == 200 and audit.json()["items"] == []
    assert fixture.calls == [("context", "GET", False), ("audit", 2, 3)]


def test_member_change_uses_write_context_exact_version_and_client_key(member_http):
    fixture = member_http
    value = body(role="tenant_admin")
    response = fixture.client.post(fixture.base + "/" + str(fixture.user), json=value)
    assert response.status_code == 200, response.text
    assert response.json() == {
        "tenant_id": str(fixture.tenant),
        "user_id": str(fixture.user),
        "role": "tenant_admin",
        "active": False,
        "version": 8,
    }
    assert fixture.calls[0] == ("context", "POST", True)
    assert fixture.calls[1][0] == "change"
    assert fixture.calls[1][1].model_dump(mode="json") == value
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "updates",
    [
        {"role": "Owner"},
        {"role": "platform_operator"},
        {"active": "false"},
        {"active": 1},
        {"expected_version": True},
        {"expected_version": 0},
        {"expected_version": "7"},
        {"expected_version": 2147483647},
        {"idempotency_key": "private-invalid-key"},
        {"tenant_id": str(uuid4())},
        {"user_id": str(uuid4())},
        {"delete": True},
        {"owner_user_id": str(uuid4())},
        {"workspace_ids": [str(uuid4())]},
    ],
)
def test_invalid_membership_authority_or_ownership_inputs_never_dispatch(member_http, updates):
    fixture = member_http
    response = fixture.client.post(fixture.base + "/" + str(fixture.user), json=body(**updates))
    assert response.status_code == 422
    assert fixture.calls == []
    assert "private-invalid-key" not in response.text


@pytest.mark.parametrize("suffix", ["", "/audit"])
@pytest.mark.parametrize("query", ["limit=0", "limit=26", "offset=-1", "offset=10001"])
def test_unbounded_membership_queries_never_dispatch(member_http, suffix, query):
    fixture = member_http
    assert fixture.client.get(fixture.base + suffix + "?" + query).status_code == 422
    assert fixture.calls == []


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (FinancialAccessDenied("private-membership-coordinate"), 404),
        (TenantAccessDenied("private-membership-coordinate"), 404),
        (FinancialConflict("private-membership-coordinate"), 409),
        (FinancialValidation("private-membership-coordinate"), 422),
    ],
)
def test_read_error_mapping_does_not_disclose_private_context(
    member_http, monkeypatch, error, status
):
    fixture = member_http
    # Exercise the real route context manager's mapping rather than replacing it
    # with a pre-mapped HTTP exception in the test double.
    monkeypatch.setattr(routes, "member_operation", fixture.real_operation)

    @asynccontextmanager
    async def denied(*args, **kwargs):
        raise error
        yield  # pragma: no cover - establishes an async context manager

    monkeypatch.setattr(routes, "browser_tenant_transaction", denied)
    response = fixture.client.get(fixture.base)
    assert response.status_code == status and "private-membership" not in response.text


def test_membership_openapi_has_no_destructive_or_source_management_route(settings):
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(routes.router)
    schema = app.openapi()
    expected = "/api/v1/tenants/{tenant_id}/members"
    assert set(schema["paths"]) == {expected, expected + "/audit", expected + "/{user_id}"}
    assert set(schema["paths"][expected + "/{user_id}"]) == {"get", "post"}
    models = schema["components"]["schemas"]
    assert set(models["TenantMember"]["properties"]) == {
        "tenant_id",
        "user_id",
        "role",
        "active",
        "version",
    }
    assert set(models["TenantMemberUpdate"]["properties"]) == {
        "expected_version",
        "role",
        "active",
        "idempotency_key",
    }
    for name in (
        "TenantMember",
        "TenantMemberPage",
        "TenantMemberUpdate",
        "TenantMemberAudit",
        "TenantMemberAuditPage",
    ):
        assert models[name]["additionalProperties"] is False
