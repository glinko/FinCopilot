import asyncio
import json
import time
from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient
from fincopilot_api import auth_routes
from fincopilot_api.app import create_app
from fincopilot_api.auth_routes import set_cookie
from fincopilot_api.oidc import CLIENT_ID, OIDC, AuthenticationFailure, ProviderUnavailable
from fincopilot_api.sessions import Sessions
from starlette.requests import Request
from starlette.responses import RedirectResponse


@pytest.fixture
def signing():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def claims(settings, **changes):
    now = int(time.time())
    return {
        "iss": settings.oidc_issuer,
        "sub": "synthetic-subject",
        "aud": "fincopilot-api",
        "iat": now,
        "exp": now + 300,
        "typ": "Bearer",
        "azp": CLIENT_ID,
        "jti": "synthetic-jti",
        **changes,
    }


def token(signing, settings, **changes):
    return jwt.encode(
        claims(settings, **changes), signing, algorithm="RS256", headers={"kid": "test-key"}
    )


def provider(settings, signing, calls):
    key = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing.public_key()))
    key.update({"kid": "test-key", "alg": "RS256", "use": "sig"})

    def respond(request):
        calls.append(str(request.url))
        issuer = settings.oidc_issuer
        if request.url.path.endswith("openid-configuration"):
            return httpx.Response(
                200,
                json={
                    "issuer": issuer,
                    **{
                        name: issuer + "/protocol/openid-connect/" + suffix
                        for name, suffix in [
                            ("authorization_endpoint", "auth"),
                            ("token_endpoint", "token"),
                            ("jwks_uri", "certs"),
                            ("end_session_endpoint", "logout"),
                        ]
                    },
                },
            )
        return httpx.Response(200, json={"keys": [key]})

    return httpx.MockTransport(respond)


async def test_verified_access_pkce_and_id_nonce(settings, signing):
    calls = []
    oidc = OIDC(settings, provider(settings, signing, calls))
    try:
        access = token(signing, settings, email="verified@example.invalid", email_verified=True)
        identity = await oidc.access(access)
        assert identity.email == "verified@example.invalid"
        assert (
            await oidc.access(token(signing, settings, email="unverified@example.invalid"))
        ).email is None
        nonce = "a" * 64
        identity_token = token(signing, settings, aud=CLIENT_ID, nonce=nonce)
        await oidc.id_token(identity_token, nonce, access, identity)
        with pytest.raises(AuthenticationFailure):
            await oidc.id_token(identity_token, "b" * 64, access, identity)
        with pytest.raises(AuthenticationFailure):
            await oidc.access(identity_token)
        url = await oidc.authorization_url("c" * 64, nonce, "d" * 64, False)
        query = parse_qs(urlsplit(url).query)
        assert query["response_type"] == ["code"]
        assert query["code_challenge_method"] == ["S256"]
        assert query["nonce"] == [nonce]
        assert query["redirect_uri"] == [settings.app_origin + "/api/auth/callback"]
        assert len(calls) == 2
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "changes",
    [
        {"iss": "https://wrong.invalid"},
        {"aud": "wrong"},
        {"exp": 1},
        {"typ": "ID"},
        {"azp": "untrusted"},
        {"sub": ""},
        {"jti": ""},
        {"exp": int(time.time()) + 3600},
        {"iat": int(time.time()) + 100},
    ],
)
async def test_invalid_access_claims_rejected(settings, signing, changes):
    oidc = OIDC(settings, provider(settings, signing, []))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(token(signing, settings, **changes))
    finally:
        await oidc.close()


async def test_signature_unknown_key_singleflight_rotation_and_outage(settings, signing):
    calls = []
    oidc = OIDC(settings, provider(settings, signing, calls))
    try:
        encoded = token(signing, settings)
        await asyncio.gather(*(oidc.access(encoded) for _ in range(12)))
        assert len(calls) == 2
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        with pytest.raises(AuthenticationFailure):
            await oidc.access(token(other, settings))
        for _ in range(10):
            with pytest.raises(AuthenticationFailure):
                await oidc.key("unknown")
        assert len(calls) == 2
        # Actual key rotation after cooldown; stale keys disappear after refresh.
        await oidc.http.aclose()
        oidc.http = httpx.AsyncClient(transport=provider(settings, other, calls))
        oidc.expires = 0
        oidc.last_refresh = float("-inf")
        await oidc.access(token(other, settings))
        await oidc.http.aclose()
        oidc.http = httpx.AsyncClient(
            transport=httpx.MockTransport(lambda req: httpx.Response(503))
        )
        oidc.expires = 0
        oidc.last_refresh = float("-inf")
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
    finally:
        await oidc.close()


@pytest.mark.parametrize("failure", ["issuer", "oversized", "too-many-keys"])
async def test_provider_documents_are_bounded_and_fixed(settings, failure):
    def respond(request):
        issuer = settings.oidc_issuer
        if failure == "oversized":
            return httpx.Response(200, content=b" " * 65537)
        if request.url.path.endswith("openid-configuration"):
            return httpx.Response(
                200,
                json={
                    "issuer": "https://untrusted.invalid" if failure == "issuer" else issuer,
                    **{
                        name: issuer + "/protocol/openid-connect/" + suffix
                        for name, suffix in [
                            ("authorization_endpoint", "auth"),
                            ("token_endpoint", "token"),
                            ("jwks_uri", "certs"),
                            ("end_session_endpoint", "logout"),
                        ]
                    },
                },
            )
        return httpx.Response(200, json={"keys": [{}] * 21})

    oidc = OIDC(settings, httpx.MockTransport(respond))
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.available()
        assert not oidc.keys
    finally:
        await oidc.close()


class MemoryCache:
    def __init__(self):
        self.values = {}

    async def set(self, key, value, ex):
        self.values[key] = value

    async def get(self, key):
        return self.values.get(key)

    async def getdel(self, key):
        return self.values.pop(key, None)

    async def delete(self, key):
        self.values.pop(key, None)

    async def eval(self, *args):
        return 1


async def test_state_one_use_browser_binding_encryption_and_csrf(settings):
    cache = MemoryCache()
    store = Sessions(settings, cache)
    state, nonce, verifier, browser = await store.begin("/today", "private")
    assert nonce.encode() not in next(iter(cache.values.values()))
    data = await store.consume(state, browser)
    assert data["verifier"] == verifier
    with pytest.raises(AuthenticationFailure):
        await store.consume(state, browser)
    state, _, _, _ = await store.begin("/today", "private")
    with pytest.raises(AuthenticationFailure):
        await store.consume(state, "f" * 64)
    for return_to in [
        "https://evil.invalid",
        "//evil.invalid",
        "/today?next=evil",
        "/api/auth/callback",
    ]:
        with pytest.raises(AuthenticationFailure):
            await store.begin(return_to, "private")
    csrf = "e" * 64

    def request(origin, value, site="same-origin"):
        return Request(
            {
                "type": "http",
                "headers": [
                    (b"origin", origin.encode()),
                    (b"x-csrf-token", value.encode()),
                    (b"sec-fetch-site", site.encode()),
                ],
            }
        )

    store.check_csrf(request(settings.app_origin, csrf), {"csrf": csrf})
    for origin, value, site in [
        ("https://evil.invalid", csrf, "same-origin"),
        (settings.app_origin, "a" * 64, "same-origin"),
        (settings.app_origin, csrf, "cross-site"),
    ]:
        with pytest.raises(HTTPException) as error:
            store.check_csrf(request(origin, value, site), {"csrf": csrf})
        assert error.value.status_code == 403


def test_unauthenticated_routes_and_unsafe_redirects_fail_closed(settings):
    with TestClient(create_app(settings)) as client:
        for path in ["/api/auth/session", "/api/v1/users/me", "/api/v1/workspaces"]:
            assert client.get(path).status_code == 401
        assert client.post("/api/auth/logout").status_code == 401
        assert client.get("/api/auth/callback?state=invalid&code=invalid").status_code == 401
        assert client.get("/api/auth/login?return_to=https://evil.invalid").status_code == 400
        assert client.get("/api/auth/login?mode=evil").status_code == 422


@pytest.mark.parametrize("tls", [False, True])
def test_cookie_flags_follow_fixed_origin(settings, tls):
    if tls:
        settings.app_origin = "https://localhost:13000"
    app = create_app(settings)
    app.state.settings = settings
    response = RedirectResponse("/today")
    set_cookie(response, Request({"type": "http", "app": app}), "fc_session", "a" * 64, 300)
    header = response.headers["set-cookie"]
    assert "HttpOnly" in header and "SameSite=lax" in header and "Max-Age=300" in header
    assert "Domain=" not in header
    assert ("Secure" in header) is tls


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"accept": "application/json"},
        {"accept": "text/html"},
        {"accept": "text/html", "sec-fetch-mode": "cors", "sec-fetch-dest": "document"},
        {"accept": "text/html", "sec-fetch-mode": "cors", "sec-fetch-dest": "iframe"},
        {"accept": "text/html", "sec-fetch-mode": "navigate", "sec-fetch-dest": "image"},
        {"accept": "text/html", "sec-fetch-mode": "navigate", "sec-fetch-dest": ""},
        {"accept": "application/json", "sec-fetch-mode": "navigate", "sec-fetch-dest": "document"},
        {"accept": "application/json", "sec-fetch-mode": "navigate", "sec-fetch-dest": "iframe"},
    ],
)
def test_failed_callback_retains_default_json_401(settings, headers):
    with TestClient(create_app(settings)) as client:
        response = client.get(
            "/api/auth/callback?state=invalid&code=private-code",
            headers=headers,
            follow_redirects=False,
        )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert response.headers["www-authenticate"] == "Bearer"
    assert "location" not in response.headers
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("tls", [False, True])
@pytest.mark.parametrize("destination", ["document", "iframe"])
def test_document_callback_failure_has_fixed_recovery_and_only_clears_login_cookie(
    settings, tls, destination
):
    if tls:
        settings.app_origin = "https://localhost:13000"
    with TestClient(create_app(settings)) as client:
        response = client.get(
            "/api/auth/callback?state=invalid&code=private-code"
            "&error=private-issuer-error&return_to=https://foreign.invalid/",
            headers={
                "accept": "text/html,application/xhtml+xml;q=0.9",
                "sec-fetch-mode": "navigate",
                "sec-fetch-dest": destination,
                "cookie": "fc_session=private-existing-session; fc_login=private-login",
            },
            follow_redirects=False,
        )
    assert response.status_code == 303
    assert response.headers["location"] == settings.app_origin + "/login?auth=retry"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["referrer-policy"] == "no-referrer"
    cookies = response.headers.get_list("set-cookie")
    assert len(cookies) == 1 and cookies[0].startswith('fc_login="";')
    assert "Max-Age=0" in cookies[0] and "Path=/" in cookies[0]
    assert "HttpOnly" in cookies[0] and "SameSite=lax" in cookies[0]
    assert ("Secure" in cookies[0]) is tls
    assert "Domain=" not in cookies[0]
    public = str(response.headers) + response.text
    for private in (
        "private-code",
        "private-issuer-error",
        "foreign.invalid",
        "private-existing-session",
        "private-login",
        "fc_session",
    ):
        assert private not in public


@pytest.mark.parametrize("stage", ["consume", "exchange", "access", "id_token"])
def test_callback_recovery_never_creates_principal_or_session(settings, monkeypatch, stage):
    store = AsyncMock()
    store.consume.return_value = {"nonce": "a" * 64, "verifier": "b" * 64, "return_to": "/today"}
    oidc = AsyncMock()
    oidc.exchange.return_value = {"access_token": "private-access", "id_token": "private-id"}
    getattr(store if stage == "consume" else oidc, stage).side_effect = AuthenticationFailure
    principal = AsyncMock()
    monkeypatch.setattr(auth_routes, "principal_for_identity", principal)
    with TestClient(create_app(settings)) as client:
        client.app.state.sessions_store = store
        client.app.state.oidc = oidc
        response = client.get(
            "/api/auth/callback?state=" + "c" * 64 + "&code=private-code",
            headers={
                "accept": "text/html",
                "sec-fetch-mode": "navigate",
                "sec-fetch-dest": "document",
            },
            follow_redirects=False,
        )
    assert response.status_code == 303
    assert response.headers["location"] == settings.app_origin + "/login?auth=retry"
    store.consume.assert_awaited_once()
    principal.assert_not_awaited()
    store.create.assert_not_awaited()


@pytest.mark.parametrize("verified", [False, "true", True])
async def test_phone_claim_alone_cannot_authorize_email_enrollment(settings, signing, verified):
    from uuid import uuid4

    from fincopilot_api.customer_enrollment import EnrollmentUnavailable
    from fincopilot_api.identity import Principal
    from test_customer_enrollment_contracts import Session, binding, service

    oidc = OIDC(settings, provider(settings, signing, []))
    try:
        # Standard OIDC hints do not establish the issuer's recovery assurance
        # or prove possession of a separately supplied email.
        number = "+12025550123"
        access = token(
            signing,
            settings,
            phone_number=number,
            phone_number_verified=verified,
            email="unverified@example.invalid",
            email_verified=False,
        )
        identity = await oidc.access(access)
        assert identity.subject == "synthetic-subject"
        assert identity.email is None and number not in repr(identity)
        database = Session()
        principal = Principal(id=uuid4(), email="cached@example.invalid")
        with pytest.raises(EnrollmentUnavailable):
            await service().status(database, principal, identity, binding())
        database.execute.assert_not_called()
        database.scalar.assert_not_called()
    finally:
        await oidc.close()
