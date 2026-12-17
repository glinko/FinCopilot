"""P2-48 HTTP and service contract. SQL and session locking use test doubles."""

import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from fincopilot_api import platform_tenant_routes as routes
from fincopilot_api.errors import RequestContextMiddleware, validation_error
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import Sessions, require_principal
from fincopilot_api.telemetry.metrics import Telemetry
from sqlalchemy.exc import DBAPIError

BASE = "/api/v1/platform-management"


@pytest.fixture
def api(settings, monkeypatch):
    app = FastAPI()
    app.state.settings = settings
    app.add_exception_handler(RequestValidationError, validation_error)
    app.add_middleware(RequestContextMiddleware, telemetry=Telemetry("api"))
    app.include_router(routes.router)
    principal = Principal(id=uuid4(), email=None)
    app.dependency_overrides[require_principal] = lambda: principal
    store = Sessions(settings, None)
    data = {"generation": "a" * 64, "csrf": "b" * 64, "active_tenant": None}
    tenant = dict(
        tenant_id=str(uuid4()),
        slug="owned",
        display_name="Owned",
        status="draft",
        revision=1,
        bootstrap_id=None,
        bootstrap_expires_at=None,
        has_admin=False,
    )
    state = SimpleNamespace(
        grant=str(uuid4()),
        proofs=[],
        payloads=[],
        row=tenant,
        tenant=tenant,
        revoked=False,
        profile=app.state,
        actor=principal,
        headers={
            "origin": settings.app_origin,
            "x-csrf-token": data["csrf"],
            "x-session-generation": data["generation"],
        },
    )

    async def scalar(statement, params):
        payload = json.loads(params["value"])
        if "platform_management_context" in str(statement):
            state.proofs.append(payload)
            revision = 2 if state.revoked and len(state.proofs) > 1 else 1
            return dict(payload, grant_id=state.grant, revision=revision)
        assert "app.platform_tenants(" in str(statement)
        state.payloads.append(payload)
        if isinstance(state.row, Exception):
            raise state.row
        return state.row

    database = SimpleNamespace(in_transaction=lambda: True, scalar=scalar, execute=AsyncMock())
    state.database = database

    @asynccontextmanager
    async def locked(request, actor):
        assert actor == principal
        yield SimpleNamespace(data=data, database=database, store=store)

    monkeypatch.setattr(routes, "locked_session", locked)
    with TestClient(app, base_url=settings.app_origin) as client:
        state.client = client
        yield state


def test_minimum_registry_holds_current_grant_across_page_read(api):
    api.row = {"items": [api.tenant], "next_offset": 25}
    result = api.client.get(BASE + "/tenants?status=draft&q=own&sort=newest", headers=api.headers)
    assert result.status_code == 200 and result.json() == api.row
    assert (
        result.headers["cache-control"] == "no-store"
        and result.headers["referrer-policy"] == "no-referrer"
    )
    assert (
        api.proofs == [dict(capability="registry_read", scope_kind="platform", tenant_id=None)] * 2
    )
    assert api.payloads == [
        dict(
            action="list",
            q="own",
            offset=0,
            status="draft",
            sort="newest",
            grant_id=api.grant,
            grant_revision=1,
        )
    ]


@pytest.mark.parametrize(
    "query,status",
    [
        ("status=draft&status=active", 400),
        ("offset=10001", 422),
        ("offset=-1", 422),
        ("role=admin", 422),
        ("q=abc%0A", 422),
        ("q=%3Cscript%3E", 422),
        ("q=" + "x" * 65, 422),
        ("sort=financial_count", 422),
    ],
)
def test_unknown_registry_filters_do_not_widen_search(api, query, status):
    assert api.client.get(BASE + "/tenants?" + query, headers=api.headers).status_code == status
    assert not api.proofs and not api.payloads


@pytest.mark.parametrize(
    "extra",
    [
        {"email": "private@example.invalid"},
        {"financial_count": 1},
        {"tenant_id": str(uuid4())},
        {"bootstrap_id": str(uuid4())},
    ],
)
def test_never_return_unexpected_or_wrong_tenant_data(api, extra):
    api.row = api.tenant | extra
    result = api.client.get(BASE + "/tenants/" + api.tenant["tenant_id"], headers=api.headers)
    assert result.status_code == 404 and "private" not in result.text


@pytest.mark.parametrize(
    "action", ["create", "suspend", "archive", "reactivate", "issue", "revoke"]
)
def test_lifecycle_and_bootstrap_resolve_separate_platform_grants(api, action):
    base = BASE + "/tenants"
    request_id = str(uuid4())
    tenant_id = api.tenant["tenant_id"]
    if action == "create":
        url = base
        body = dict(request_id=request_id, slug="owned", display_name="Owned")
    else:
        url = base + "/" + tenant_id
        body = dict(request_id=request_id, expected_revision=1)
        if action == "issue":
            url += "/bootstrap"
            body["recipient_subject"] = "000CaseSensitive"
        elif action == "revoke":
            url += "/bootstrap/revoke"
            body["invitation_id"] = str(uuid4())
        else:
            url += "/lifecycle"
            body.update(action=action, confirmed=True, reason="security")
    result = api.client.post(url, headers=api.headers, json=body)
    assert result.status_code == 200 and result.json() == api.tenant
    expected = "first_admin_bootstrap" if action in ("issue", "revoke") else "tenant_lifecycle"
    assert api.proofs == [dict(capability=expected, scope_kind="platform", tenant_id=None)] * 2
    payload = body | dict(action=action, grant_id=api.grant, grant_revision=1)
    if action != "create":
        payload["tenant_id"] = tenant_id
    assert api.payloads == [payload]


def test_bootstrap_is_recipient_only_and_requires_real_confirmation(api):
    api.row = {"items": []}
    assert api.client.get(BASE + "/bootstrap", headers=api.headers).json() == api.row
    invitation = str(uuid4())
    url = BASE + "/bootstrap/" + invitation + "/accept"
    data = dict(request_id=str(uuid4()), confirmed=True)
    for invalid in (
        {"confirmed": 1},
        {"confirmed": False},
        {"grant_id": api.grant},
        {"user_id": str(uuid4())},
        {"role": "tenant_admin"},
    ):
        assert api.client.post(url, json=data | invalid, headers=api.headers).status_code == 422
    api.row = api.tenant | dict(status="active", has_admin=True)
    assert api.client.post(url, json=data, headers=api.headers).status_code == 200
    assert not api.proofs
    assert api.payloads == [
        {"action": "inbox"},
        dict(data, action="accept", invitation_id=invitation),
    ]
    assert api.database.execute.await_count == 2
    assert all(
        call.args[1] == {"id": str(api.actor.id)} for call in api.database.execute.await_args_list
    )


@pytest.mark.parametrize(
    "change,status",
    [
        ({"origin": "https://foreign.invalid"}, 403),
        ({"x-csrf-token": "9" * 64}, 403),
        ({"x-session-generation": "3" * 64}, 409),
        ({"sec-fetch-site": "cross-site"}, 403),
    ],
)
def test_stale_tabs_and_foreign_writes_fail_before_management(api, change, status):
    body = dict(request_id=str(uuid4()), slug="owned", display_name="Owned")
    result = api.client.post(BASE + "/tenants", json=body, headers=api.headers | change)
    assert result.status_code == status and not api.proofs and not api.payloads


def test_current_grant_revision_rechecked_on_write(api):
    api.revoked = True
    result = api.client.post(
        BASE + "/tenants",
        headers=api.headers,
        json=dict(request_id=str(uuid4()), slug="owned", display_name="Owned"),
    )
    assert result.status_code == 409 and len(api.proofs) == 2 and len(api.payloads) == 1


@pytest.mark.parametrize(
    "code,status", [("42501", 404), ("40001", 409), ("23514", 422), ("57014", 503)]
)
def test_sanitized_sql_error(api, code, status):
    error = RuntimeError("private-database-record")
    error.sqlstate = code
    api.row = DBAPIError("private-sql", {}, error)
    result = api.client.get(BASE + "/tenants", headers=api.headers)
    assert result.status_code == status and "private" not in result.text


def test_preferences_keep_order_and_only_current_filter_conditions(api):
    pins = [str(uuid4()), str(uuid4())]
    view = dict(schema_version=1, name="Attention", q="North", sort="name", status="suspended")
    body = dict(
        request_id=str(uuid4()), expected_revision=0, pinned_tenant_ids=pins, saved_views=[view]
    )
    url = BASE + "/preferences"
    for invalid in (
        {"pinned_tenant_ids": pins * 2},
        {"pinned_tenant_ids": [str(uuid4()) for _ in range(21)]},
        {"saved_views": [view, view]},
        {"saved_views": [view, view | {"name": "attention"}]},
        {"saved_views": [view | {"schema_version": True}]},
        {"saved_views": [view | {"schema_version": 2}]},
        {"saved_views": [view | {"items": [api.tenant]}]},
        {"saved_views": [view | {"status": "unsupported"}]},
        {"grant_revision": 1},
        {"expected_revision": False},
    ):
        assert api.client.post(url, json=body | invalid, headers=api.headers).status_code == 422
    assert not api.payloads
    api.row = dict(revision=1, incompatible_views=0, pinned_tenant_ids=pins, saved_views=[view])
    assert api.client.post(url, json=body, headers=api.headers).json() == api.row
    api.row.update(incompatible_views=1)
    assert api.client.get(url, headers=api.headers).json() == api.row
    assert api.payloads == [
        body | dict(action="save_preferences", grant_id=api.grant, grant_revision=1),
        dict(action="preferences", grant_id=api.grant, grant_revision=1),
    ]
    assert all(p["capability"] == "registry_read" for p in api.proofs)


def test_non_development_profile_cannot_access_management_registry(api):
    api.profile.settings = api.profile.settings.model_copy(update={"app_env": "review"})
    assert api.client.get(BASE + "/tenants", headers=api.headers).status_code == 404
    assert not api.proofs and not api.payloads


@pytest.mark.parametrize(
    "path,body",
    [
        ("lifecycle", dict(action="suspend", reason="security", confirmed=1)),
        ("lifecycle", dict(action="archive", reason="recovery", confirmed=False)),
        ("lifecycle", dict(action="activate", reason="recovery", confirmed=True)),
        ("lifecycle", dict(action="suspend", reason="free text", confirmed=True)),
        ("bootstrap", dict(recipient_subject="hidden", issuer="https://foreign.invalid")),
        ("bootstrap", dict(recipient_subject="hidden", expected_revision=True)),
        ("bootstrap", dict(recipient_subject="hidden", grant_id=str(uuid4()))),
        ("bootstrap", dict(recipient_subject=" hidden")),
        ("bootstrap", dict(recipient_subject="hidden", tenant_id=str(uuid4()))),
        ("bootstrap/revoke", dict(invitation_id=str(uuid4()), grant_revision=1)),
    ],
)
def test_explicit_commands_reject_injected_authority_or_missing_confirmation(api, path, body):
    url = BASE + "/tenants/" + api.tenant["tenant_id"] + "/" + path
    value = {"request_id": str(uuid4()), "expected_revision": 1, **body}
    result = api.client.post(url, json=value, headers=api.headers)
    assert result.status_code == 422 and "hidden" not in result.text
    assert not api.payloads and not api.proofs
