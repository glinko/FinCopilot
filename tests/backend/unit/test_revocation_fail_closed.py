"""P2-42 L0. Real signed tokens, session store and policy client, synthetic wire replies."""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock

import httpx2 as httpx
import pytest
from fastapi import Depends, FastAPI
from fincopilot_api import sessions
from test_credential_revocation_transport import credential, enabled
from test_credential_revocation_transport import issuer as transport
from test_identity import MemoryCache
from test_identity import signing as signing
from test_revocation_native_controls import issuer as issuer
from test_revocation_native_controls import receipt


class Cache(MemoryCache):
    async def exists(self, key):
        return key in self.values


@pytest.mark.parametrize("channel", ["cookie", "bearer"])
@pytest.mark.parametrize(
    "failure,status",
    [
        ("timeout", 503),
        ("redirect", 503),
        ("outage", 503),
        ("malformed", 503),
        ("oversize", 503),
        ("inactive", 401),
        ("subject", 401),
        ("token", 401),
        ("audience", 401),
    ],
)
async def test_online_check_between_successful_requests_denies_before_principal_lookup(
    settings, signing, monkeypatch, channel, failure, status
):
    settings = enabled(settings)
    encoded, active = credential(settings, signing)
    marker = "synthetic-revocation-marker"

    def respond(request, count):
        # Initial session creation and successful requests before and after the fault.
        if count != 3:
            return httpx.Response(200, json=active)
        if failure == "timeout":
            return httpx.ReadTimeout(marker)
        if failure == "redirect":
            return httpx.Response(307, headers={"location": "https://example.invalid/" + marker})
        if failure == "outage":
            return httpx.Response(503, text=marker)
        if failure == "malformed":
            return httpx.Response(200, content=marker, headers={"content-type": "application/json"})
        if failure == "oversize":
            return httpx.Response(200, json={**active, "extra": marker * 1024})
        change = {
            "inactive": {"active": False},
            "subject": {"sub": marker},
            "token": {"jti": marker},
            "audience": {"aud": [marker]},
        }[failure]
        return httpx.Response(200, json={**active, **change})

    oidc, requests, discovery = transport(settings, signing, respond)
    store = sessions.Sessions(settings, Cache())
    lookup = AsyncMock(return_value=object())
    events = []

    @asynccontextmanager
    async def database_scope(_):
        events.append("database")
        yield object()

    monkeypatch.setattr(sessions, "session_scope", database_scope)
    monkeypatch.setattr(sessions, "principal_for_identity", lookup)
    app = FastAPI()
    app.state.sessions_store = store
    app.state.sessions = object()
    app.state.oidc = oidc

    @app.get("/protected", dependencies=[Depends(sessions.require_principal)])
    async def protected():
        events.append("handler")
        return {"authorized": True}

    try:
        identity = await oidc.access(encoded)
        cookie, _ = await store.create(encoded, identity)
        headers = (
            {"cookie": sessions.SESSION_COOKIE + "=" + cookie}
            if channel == "cookie"
            else {"authorization": "Bearer " + encoded}
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://localhost:13000"
        ) as client:
            assert (await client.get("/protected", headers=headers)).status_code == 200
            denied = await client.get("/protected", headers=headers)
            assert denied.status_code == status
            assert events == ["database", "handler"]
            assert lookup.await_count == 1
            assert "location" not in denied.headers and "set-cookie" not in denied.headers
            assert "authorized" not in denied.json()
            assert not any(value in denied.text for value in (marker, cookie, encoded))
            assert len(requests) == 3 and len(discovery) == 2
            assert (await client.get("/protected", headers=headers)).status_code == 200
            assert len(requests) == 4 and len(discovery) == 2
            assert events == ["database", "handler"] * 2
            assert lookup.await_count == 2
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "drift",
    [
        "extension_absent",
        "extension_version",
        "issuer_version",
        "realm_policy_missing",
        "realm_disabled",
        "owner_missing",
        "introspection_audience_disabled",
    ],
)
def test_policy_rechecked_after_success_without_using_prior_attestation(issuer, drift):
    state, run = issuer
    assert run("observe") == receipt()
    extensions = state["info"]["providers"]["eventsListener"]["providers"]
    if drift == "extension_absent":
        extensions.clear()
    elif drift == "extension_version":
        extensions["fincopilot-credential-revocation"]["operationalInfo"]["policy_version"] = (
            "stale"
        )
    elif drift == "issuer_version":
        state["info"]["systemInfo"]["version"] = "unexpected"
    elif drift == "realm_policy_missing":
        del state["realm"]["passwordPolicy"]
    elif drift == "realm_disabled":
        state["realm"]["enabled"] = False
    elif drift == "owner_missing":
        del state["realm"]["attributes"]["fincopilot.capture.instance"]
    elif drift == "introspection_audience_disabled":
        state["client"]["protocolMappers"][1]["config"]["introspection.token.claim"] = "false"
    for mode in ("observe", "before_remove"):
        with pytest.raises(SystemExit, match="^Owned capture issuer operation unavailable$"):
            run(mode)
    assert state["puts"] == []
