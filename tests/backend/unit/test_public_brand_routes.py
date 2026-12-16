"""Publication routes retain actual browser guards with unit-only SQL transport."""

import json
import time
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from fincopilot_api import platform_management, public_brand
from fincopilot_api import public_brand_routes as routes
from fincopilot_api.identity import Principal
from fincopilot_api.identity_enrollment import ManagementScope
from fincopilot_api.sessions import SESSION_COOKIE, Sessions, require_principal


@pytest.fixture
def publication_http(settings, monkeypatch):
    actor, tenant = Principal(id=uuid4(), email=None), uuid4()
    record = {
        "expires_at": int(time.time()) + 120,
        "generation": "a" * 64,
        "csrf": "b" * 64,
        "active_tenant": None,
        "jti": "synthetic-brand-jti",
        "token": "synthetic-brand-token",
    }
    cache = SimpleNamespace(get=AsyncMock(), exists=AsyncMock(return_value=False))
    store = Sessions(settings, cache)
    cache.get.return_value = store.cipher.encrypt(json.dumps(record).encode())

    class Session:
        def __init__(self):
            self.execute = AsyncMock()
            self.rollback = AsyncMock()

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        @asynccontextmanager
        async def begin(self):
            yield

    database = Session()
    app = FastAPI()
    app.state.settings = settings
    app.state.sessions = lambda: database
    app.state.sessions_store = store
    app.include_router(routes.router)

    async def authenticated(request: Request):
        # OIDC/principal persistence is separate scope. Every browser transport,
        # encrypted record, revocation, generation and CSRF check below is real.
        request.state.auth_identity = SimpleNamespace(token_id=record["jti"])
        request.state.auth_session = record
        return actor

    app.dependency_overrides[require_principal] = authenticated
    entered = []
    context = object()

    @asynccontextmanager
    async def management(session, principal, scope):
        assert session is database and principal == actor
        assert scope == ManagementScope(
            capability="configuration_publish", scope_kind="tenant", tenant_id=tenant
        )
        entered.append("management")
        yield context

    monkeypatch.setattr(platform_management, "management_context", management)
    value = public_brand.BrandPublish(
        expected_revision=0,
        request_id=uuid4(),
        published=True,
        payload={
            "display_name": "Synthetic Harbor",
            "logo_asset": "orbit",
            "accent_color": "#245cbd",
            "canvas_color": "#f6f8fb",
            "text_color": "#16283f",
            "allowed_methods": ["username_password"],
        },
    )
    publication = public_brand.PublicationView(
        tenant_id=tenant, revision=1, policy_revision=1, published=True, payload=value.payload
    )
    publish = AsyncMock(return_value=publication)
    monkeypatch.setattr(public_brand, "publish", publish)
    with TestClient(app, base_url=settings.app_origin) as client:
        yield SimpleNamespace(
            client=client,
            path=f"/api/v1/platform-management/tenants/{tenant}/brand-publications",
            value=value.model_dump(mode="json"),
            headers={
                "Cookie": f"{SESSION_COOKIE}={'c' * 64}",
                "Origin": settings.app_origin,
                "X-CSRF-Token": record["csrf"],
                "X-Session-Generation": record["generation"],
                "Sec-Fetch-Site": "same-origin",
            },
            entered=entered,
            publish=publish,
            cache=cache,
            store=store,
            record=record,
            context=context,
            actor=actor,
            tenant=tenant,
        )


def test_publisher_passes_real_browser_guards_before_management_and_write(publication_http):
    fixture = publication_http
    response = fixture.client.post(fixture.path, headers=fixture.headers, json=fixture.value)
    assert response.status_code == 200
    assert fixture.entered == ["management"]
    fixture.publish.assert_awaited_once()
    assert fixture.publish.call_args.args[:2] == (fixture.context, fixture.tenant)
    fixture.cache.get.assert_awaited_once()
    fixture.cache.exists.assert_awaited_once()


@pytest.mark.parametrize(
    "header,value,status",
    [
        ("Origin", None, 403),
        ("Origin", "https://foreign.invalid", 403),
        ("X-CSRF-Token", None, 403),
        ("X-CSRF-Token", "d" * 64, 403),
        ("X-CSRF-Token", "untrusted-private-marker", 403),
        ("Sec-Fetch-Site", "cross-site", 403),
        ("X-Session-Generation", None, 404),
        ("X-Session-Generation", "d" * 64, 409),
        ("X-Session-Generation", "untrusted-private-marker", 409),
        ("Host", "foreign.invalid", 400),
        ("Cookie", None, 401),
        ("Authorization", "Bearer untrusted-private-marker", 401),
    ],
)
def test_publication_rejects_browser_substitution_before_authority_or_sql(
    publication_http, header, value, status
):
    fixture = publication_http
    headers = dict(fixture.headers)
    if value is None:
        headers.pop(header)
    else:
        headers[header] = value
    response = fixture.client.post(fixture.path, headers=headers, json=fixture.value)
    assert response.status_code == status
    assert fixture.entered == []
    fixture.publish.assert_not_awaited()
    assert "untrusted-private-marker" not in response.text


@pytest.mark.parametrize("header", ["X-CSRF-Token", "X-Session-Generation"])
def test_publication_rejects_repeated_security_headers(publication_http, header):
    fixture = publication_http
    headers = list(fixture.headers.items()) + [(header, fixture.headers[header])]
    response = fixture.client.post(fixture.path, headers=headers, json=fixture.value)
    assert response.status_code == (403 if header == "X-CSRF-Token" else 404)
    assert fixture.entered == []
    fixture.publish.assert_not_awaited()


@pytest.mark.parametrize("state", ["missing", "expired", "revoked", "different-token"])
def test_publication_rechecks_current_encrypted_session(publication_http, state):
    fixture = publication_http
    if state == "missing":
        fixture.cache.get.return_value = None
    elif state == "revoked":
        fixture.cache.exists.return_value = True
    else:
        changed = {
            **fixture.record,
            **({"expires_at": 0} if state == "expired" else {"token": "different-token"}),
        }
        fixture.cache.get.return_value = fixture.store.cipher.encrypt(json.dumps(changed).encode())
    response = fixture.client.post(fixture.path, headers=fixture.headers, json=fixture.value)
    assert response.status_code == 401
    assert fixture.entered == []
    fixture.publish.assert_not_awaited()
