"""Private browser intent, real encrypted state and callback policy fencing."""

import time
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from fincopilot_api import auth_routes
from fincopilot_api.app import create_app
from fincopilot_api.oidc import AccessIdentity, AuthenticationFailure
from fincopilot_api.public_brand import AuthBrandBinding, BrandChanged, BrandUnavailable
from fincopilot_api.sessions import Sessions
from test_identity import MemoryCache


def binding(**changes):
    return AuthBrandBinding.model_validate(
        {
            "slug": "harbor",
            "tenant_id": uuid4(),
            "tenant_version": 1,
            "publication_revision": 1,
            "policy_revision": 1,
            "enrollment_mode": "open_customer",
            "method": "username_password",
            "purpose": "register",
            **changes,
        }
    )


async def test_branded_intent_is_private_browser_bound_one_use_and_not_membership(settings):
    store = Sessions(settings, MemoryCache())
    brand = binding()
    state, _, _, browser = await store.begin("/today", "private", auth_brand=brand)
    ciphertext = next(iter(store.cache.values.values()))
    assert b"harbor" not in ciphertext and str(brand.tenant_id).encode() not in ciphertext
    pending = await store.consume(state, browser)
    assert pending["auth_brand"] == brand.model_dump(mode="json")
    with pytest.raises(AuthenticationFailure):
        await store.consume(state, browser)
    identity = AccessIdentity("owned-issuer", "owned-subject", None, int(time.time()) + 300, "jti")
    cookie, _ = await store.create("private-token", identity, auth_brand=brand)
    session = await store.get("session", cookie)
    assert session["active_tenant"] is None
    assert session["auth_brand"] == pending["auth_brand"]


@pytest.mark.parametrize(
    "change",
    [
        {"slug": "//foreign.invalid"},
        {"policy_revision": 2},
        {"method": "google"},
        {"purpose": "register", "enrollment_mode": "closed"},
    ],
)
async def test_tampered_private_descriptor_cannot_be_consumed(settings, change):
    store = Sessions(settings, MemoryCache())
    state, _, _, browser = await store.begin("/today", "private")
    pending = await store.get("login", state)
    pending["auth_brand"] = {**binding().model_dump(mode="json"), **change}
    await store.put("login", state, pending, 300)
    with pytest.raises(AuthenticationFailure):
        await store.consume(state, browser)
    with pytest.raises(AuthenticationFailure):
        await store.consume(state, browser)


@asynccontextmanager
async def database(_factory):
    class Transaction:
        @asynccontextmanager
        async def begin(self):
            yield self

    yield Transaction()


@pytest.mark.parametrize("changed", [False, True])
def test_callback_revalidates_policy_before_issuing_unselected_session(
    settings, monkeypatch, changed
):
    brand = binding()
    store, oidc = AsyncMock(), AsyncMock()
    store.consume.return_value = {
        "nonce": "a" * 64,
        "verifier": "b" * 64,
        "return_to": "/today",
        "auth_brand": brand.model_dump(mode="json"),
    }
    store.create.return_value = ("c" * 64, 300)
    oidc.exchange.return_value = {"access_token": "private-access", "id_token": "private-id"}
    checked = AsyncMock(side_effect=BrandChanged if changed else None)
    monkeypatch.setattr(auth_routes, "session_scope", database)
    monkeypatch.setattr(auth_routes, "principal_for_identity", AsyncMock())
    monkeypatch.setattr(auth_routes, "revalidate_auth_binding", checked)
    with TestClient(create_app(settings), base_url=settings.app_origin) as client:
        client.app.state.sessions_store, client.app.state.oidc = store, oidc
        response = client.get(
            "/api/auth/callback?state=" + "d" * 64 + "&code=private-code",
            headers={
                "accept": "text/html",
                "sec-fetch-mode": "navigate",
                "sec-fetch-dest": "document",
            },
            follow_redirects=False,
        )
    checked.assert_awaited_once()
    assert response.status_code == 303
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    if changed:
        store.create.assert_not_awaited()
        assert response.headers["location"] == settings.app_origin + "/t/harbor/error"
        assert "fc_session" not in str(response.headers)
    else:
        store.create.assert_awaited_once_with(
            "private-access", oidc.access.return_value, auth_brand=brand
        )
        assert response.headers["location"] == settings.app_origin + "/t/harbor/continue"
    assert "private-code" not in str(response.headers)
    assert str(brand.tenant_id) not in str(response.headers)


@pytest.mark.parametrize("failure,status", [(BrandUnavailable, 404), (BrandChanged, 409)])
def test_branded_begin_does_not_allocate_state_for_unknown_or_changed_brand(
    settings, monkeypatch, failure, status
):
    resolver = AsyncMock(side_effect=failure)
    monkeypatch.setattr(auth_routes, "session_scope", database)
    monkeypatch.setattr(auth_routes, "resolve_auth_binding", resolver)
    with TestClient(create_app(settings), base_url=settings.app_origin) as client:
        store = AsyncMock()
        client.app.state.sessions_store = store
        response = client.get("/api/auth/login?tenant=harbor", follow_redirects=False)
        assert response.status_code == status
        store.begin.assert_not_awaited()


def test_branded_login_rejects_foreign_host_and_unsafe_return(settings):
    with TestClient(create_app(settings)) as client:
        assert (
            client.get(
                "/api/auth/login?tenant=harbor", headers={"host": "foreign.invalid"}
            ).status_code
            == 400
        )

        assert (
            client.get("/api/auth/login?tenant=harbor&return_to=//foreign.invalid").status_code
            == 400
        )


@pytest.mark.parametrize("failure", [BrandUnavailable, BrandChanged])
def test_changed_begin_has_reachable_fixed_browser_recovery(settings, monkeypatch, failure):
    monkeypatch.setattr(auth_routes, "session_scope", database)
    monkeypatch.setattr(auth_routes, "resolve_auth_binding", AsyncMock(side_effect=failure))
    with TestClient(create_app(settings), base_url=settings.app_origin) as client:
        store = AsyncMock()
        client.app.state.sessions_store = store
        response = client.get(
            "/api/auth/login?tenant=harbor",
            headers={
                "accept": "text/html",
                "sec-fetch-mode": "navigate",
                "sec-fetch-dest": "document",
            },
            follow_redirects=False,
        )
    assert response.status_code == 303
    assert response.headers["location"] == settings.app_origin + "/t/harbor/error"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert "set-cookie" not in response.headers
    store.begin.assert_not_awaited()
