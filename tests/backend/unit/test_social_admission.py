"""Synthetic P2-45/47 through the BFF and P2-41 join. No live SQL or issuer."""

import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api import auth_routes, browser_tenants, public_brand, sessions
from fincopilot_api import customer_enrollment as enrollment
from fincopilot_api.app import create_app
from fincopilot_api.identity import Principal
from fincopilot_api.oidc import CLIENT_ID
from fincopilot_api.settings import Settings
from pydantic import ValidationError
from test_credential_revocation_transport import credential, issuer
from test_customer_enrollment_contracts import Session, binding, join, service
from test_identity import MemoryCache, token
from test_identity import signing as signing


@pytest.mark.parametrize(
    "extra", [{"sandbox_credential_revocation": False}, {"sandbox_phone": True}]
)
def test_social_requires_own_revocation_fixture(settings, extra):
    with pytest.raises(ValidationError):
        Settings(
            **{
                **settings.model_dump(),
                "sandbox_social": True,
                "sandbox_credential_revocation": True,
                **extra,
            }
        )


@asynccontextmanager
async def journey(
    settings, signing, monkeypatch, *, bound=True, proof="current", changed=False, verified=True
):
    profile = Settings(
        **{**settings.model_dump(), "sandbox_social": True, "sandbox_credential_revocation": True}
    )
    app = create_app(profile)
    brand = binding()
    cache = MemoryCache()
    cache.exists = AsyncMock(return_value=False)
    store = sessions.Sessions(profile, cache)
    state, nonce, _, browser = await store.begin(
        "/today", "private", auth_brand=brand if bound else None
    )
    access, active = credential(
        profile,
        signing,
        email="local@example.invalid",
        email_verified=verified,
        **({"fc_local_password": nonce} if proof == "access-only" else {}),
    )
    oidc, requests, _ = issuer(profile, signing, lambda *_: httpx.Response(200, json=active))
    fields = (
        {}
        if proof in ("missing", "access-only")
        else {"fc_local_password": nonce if proof == "current" else proof}
    )
    signed = token(signing, profile, aud=CLIENT_ID, nonce=nonce, typ="ID", **fields)
    oidc.exchange = AsyncMock(return_value={"access_token": access, "id_token": signed})
    app.state.oidc = oidc
    app.state.sessions_store = store
    app.state.customer_enrollment = service()
    app.state.sessions = Session()
    app.state.sessions.begin = app.state.sessions.begin_nested

    @asynccontextmanager
    async def scope(database):
        yield database

    principal = AsyncMock(return_value=Principal(id=uuid4(), email="cached@example.invalid"))
    for module in (auth_routes, sessions, browser_tenants):
        monkeypatch.setattr(module, "session_scope", scope)
    for module in (auth_routes, sessions):
        monkeypatch.setattr(module, "principal_for_identity", principal)
    current = (
        brand.model_copy(update={"policy_revision": 2, "publication_revision": 2})
        if changed
        else brand
    )
    resolver = AsyncMock(return_value=current)
    monkeypatch.setattr(public_brand, "resolve_auth_binding", resolver)
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=profile.app_origin
        ) as client:
            client.cookies.set(sessions.TRANSACTION_COOKIE, browser)
            query = {"state": state, "code": "synthetic-code"}
            response = await client.get("/api/auth/callback", params=query)
            assert len(requests) == 1
            assert await store.get("login", state) is None
            assert signed not in str(response.headers) and nonce not in str(response.headers)
            assert (await client.get("/api/auth/callback", params=query)).status_code == 401
            oidc.exchange.assert_awaited_once()
            app.state.sessions.scalar.assert_not_awaited()
            session = await store.get("session", response.cookies.get(sessions.SESSION_COOKIE))
            yield SimpleNamespace(
                response=response,
                session=session,
                client=client,
                brand=brand,
                resolver=resolver,
                principal=principal,
                database=app.state.sessions,
                origin=profile.app_origin,
            )
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "proof", ["missing", "access-only", "0" * 64, "", True, 1, None, ["x"], {"nonce": "x"}, "é"]
)
async def test_branded_callback_needs_fresh_signed_password_proof(
    settings, signing, monkeypatch, proof
):
    async with journey(settings, signing, monkeypatch, proof=proof) as flow:
        assert flow.response.status_code == 401 and flow.session is None
        assert sessions.SESSION_COOKIE not in flow.response.cookies
        flow.principal.assert_not_awaited()
        flow.resolver.assert_not_awaited()


async def test_signed_password_cannot_override_changed_brand(settings, signing, monkeypatch):
    async with journey(settings, signing, monkeypatch, changed=True) as flow:
        assert flow.response.status_code == 401 and flow.session is None
        flow.resolver.assert_awaited_once()


async def admit(flow, body):
    return await flow.client.post(
        "/api/v1/customer-enrollment/join",
        json=body,
        headers={
            "origin": flow.origin,
            "x-session-generation": flow.session["generation"],
            "x-csrf-token": flow.session["csrf"],
        },
    )


@pytest.mark.parametrize("bound", [True, False])
async def test_unverified_contact_or_unbound_social_identity_has_no_admission(
    settings, signing, monkeypatch, bound
):
    async with journey(
        settings,
        signing,
        monkeypatch,
        bound=bound,
        verified=not bound,
        proof="current" if bound else "missing",
    ) as flow:
        assert flow.response.status_code == 303 and flow.session["active_tenant"] is None
        if not bound:
            assert flow.response.headers["location"] == flow.origin + "/today"
            assert "auth_brand" not in flow.session
            flow.resolver.assert_not_awaited()
        result = await admit(flow, join().model_dump(mode="json"))
        assert result.status_code == 404
        flow.database.scalar.assert_not_awaited()


async def test_local_proof_requires_separate_confirmed_join(settings, signing, monkeypatch):
    async with journey(settings, signing, monkeypatch) as flow:
        assert flow.response.status_code == 303
        assert flow.response.headers["location"] == flow.origin + "/t/synthetic-harbor/continue"
        assert flow.session["active_tenant"] is None and "fc_local_password" not in flow.session
        assert flow.session["auth_brand"] == flow.brand.model_dump(mode="json")
        flow.resolver.assert_awaited_once()
        body = join().model_dump(mode="json")
        assert (await admit(flow, {**body, "confirmed": False})).status_code == 422
        flow.database.scalar.assert_not_awaited()
        workspace = uuid4()
        view = dict(
            request_id=body["request_id"],
            revision=1,
            state="joining",
            tenant_id=flow.brand.tenant_id,
            policy_revision=1,
            workspace_id=None,
            expires_at=None,
        )
        flow.database.scalar.side_effect = [
            None,
            view,
            {**view, "state": "completed", "revision": 2, "workspace_id": workspace},
            None,
        ]

        @asynccontextmanager
        async def tenant(database, principal, tenant_id):
            assert (
                database is flow.database
                and principal == flow.principal.return_value
                and tenant_id == flow.brand.tenant_id
            )
            yield SimpleNamespace()

        monkeypatch.setattr(enrollment, "tenant_context", tenant)
        monkeypatch.setattr(
            enrollment, "create_workspace", AsyncMock(return_value=SimpleNamespace(id=workspace))
        )
        result = await admit(flow, body)
        assert result.status_code == 200 and result.json()["state"] == "completed"
        calls = flow.database.scalar.await_args_list
        assert len(calls) == 4
        for call, operation in zip(calls, ("bind", "join", "complete", "release"), strict=True):
            assert operation in str(call.args[0])
        assert json.loads(calls[0].args[1]["value"])["binding"] == flow.session["auth_brand"]
        assert json.loads(calls[1].args[1]["value"])["confirmed"] is True
        assert json.loads(calls[2].args[1]["value"])["workspace_id"] == str(workspace)
