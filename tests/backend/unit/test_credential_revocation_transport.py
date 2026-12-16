"""Real signed JWTs and private mocked wire transport; no issuer or database started."""

import asyncio
import base64
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from urllib.parse import parse_qs

import httpx2 as httpx
import jwt
import pytest
from fastapi import HTTPException
from fincopilot_api import browser_tenants
from fincopilot_api.oidc import CLIENT_ID, OIDC, AuthenticationFailure, ProviderUnavailable
from fincopilot_api.sessions import SESSION_COOKIE, Sessions
from fincopilot_api.settings import Settings
from pydantic import ValidationError
from starlette.requests import Request
from test_identity import MemoryCache, claims, provider
from test_identity import signing as signing


def enabled(settings):
    return Settings(**{**settings.model_dump(), "sandbox_credential_revocation": True})


def credential(settings, signing, **changes):
    value = claims(settings, **{"aud": ["fincopilot-api", CLIENT_ID], **changes})
    encoded = jwt.encode(value, signing, algorithm="RS256", headers={"kid": "test-key"})
    return encoded, {"active": True, **value, "client_id": CLIENT_ID}


def issuer(settings, signing, respond):
    discovery = []
    fallback = provider(settings, signing, discovery)
    requests = []

    async def transport(request):
        if request.url.path.endswith("/token/introspect"):
            requests.append(request)
            result = respond(request, len(requests))
            if isinstance(result, Exception):
                raise result
            return result
        return await fallback.handle_async_request(request)

    return OIDC(settings, httpx.MockTransport(transport)), requests, discovery


async def test_each_authorization_is_uncached_and_revocation_takes_effect(settings, signing):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    oidc, requests, discovery = issuer(
        settings,
        signing,
        lambda request, count: httpx.Response(
            200, json=response if count < 3 else {"active": False}
        ),
    )
    try:
        first = await oidc.access(encoded)
        assert await oidc.access(encoded) == first
        with pytest.raises(AuthenticationFailure):
            await oidc.access(encoded)
        assert len(requests) == 3 and len(discovery) == 2
        for request in requests:
            assert request.method == "POST"
            assert str(request.url) == (
                settings.internal_issuer + "/protocol/openid-connect/token/introspect"
            )
            assert not request.url.query
            auth = request.headers["authorization"]
            assert auth.startswith("Basic ")
            assert base64.b64decode(auth[6:]).decode() == (
                CLIENT_ID + ":" + settings.oidc_client_secret.get_secret_value()
            )
            assert parse_qs(request.content.decode()) == {
                "token": [encoded],
                "token_type_hint": ["access_token"],
            }
    finally:
        await oidc.close()


async def test_concurrent_access_never_shares_a_positive_introspection(settings, signing):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    oidc, requests, discovery = issuer(
        settings, signing, lambda *_: httpx.Response(200, json=response)
    )
    try:
        results = await asyncio.gather(*(oidc.access(encoded) for _ in range(8)))
        assert len(results) == len(requests) == 8
        assert len(discovery) == 2  # Public signing-key caching is still independent.
        assert {result.token_id for result in results} == {response["jti"]}
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "change",
    [
        {"iss": "https://foreign.invalid/realm"},
        {"sub": "different-subject"},
        {"jti": "different-token"},
        {"exp": 1},
        {"exp": 1.0},
        {"exp": True},
        {"iat": False},
        {"iat": "1"},
        {"aud": [CLIENT_ID]},
        {"aud": [CLIENT_ID, "fincopilot-api", "foreign-client"]},
        {"aud": "fincopilot-api"},
        {"client_id": "foreign-client"},
        {"azp": "foreign-client"},
        {"jti": None},
    ],
)
async def test_active_response_cannot_replace_signed_authority(settings, signing, change):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    oidc, requests, _ = issuer(
        settings, signing, lambda *_: httpx.Response(200, json={**response, **change})
    )
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(encoded)
        assert len(requests) == 1
    finally:
        await oidc.close()


@pytest.mark.parametrize("field", ["iss", "sub", "jti", "exp", "iat", "aud", "azp", "client_id"])
async def test_incomplete_active_result_is_not_accepted(settings, signing, field):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    del response[field]
    oidc, _, _ = issuer(settings, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(encoded)
    finally:
        await oidc.close()


@pytest.mark.parametrize("active", [None, 1, 0, "true", [], {}])
async def test_active_must_be_a_json_boolean(settings, signing, active):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    response["active"] = active
    oidc, _, _ = issuer(settings, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "raw",
    [b"null", b"[]", b"not-json", b"\xff", b'{"active":true} trailing'],
)
async def test_malformed_documents_fail_without_offline_fallback(settings, signing, raw):
    settings = enabled(settings)
    encoded, _ = credential(settings, signing)
    oidc, requests, _ = issuer(
        settings,
        signing,
        lambda *_: httpx.Response(200, content=raw, headers={"content-type": "application/json"}),
    )
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
        assert len(requests) == 1
    finally:
        await oidc.close()


@pytest.mark.parametrize("suffix", ['"active":true', '"extra":{"key":1,"key":2}'])
async def test_duplicate_json_members_are_rejected_at_every_depth(settings, signing, suffix):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    raw = json.dumps(response)[:-1] + "," + suffix + "}"
    oidc, _, _ = issuer(
        settings,
        signing,
        lambda *_: httpx.Response(200, content=raw, headers={"content-type": "application/json"}),
    )
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
    finally:
        await oidc.close()


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
async def test_non_json_numeric_constants_fail_even_in_unrelated_fields(
    settings, signing, constant
):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    raw = json.dumps(response)[:-1] + ',"unrelated":' + constant + "}"
    oidc, _, _ = issuer(
        settings,
        signing,
        lambda *_: httpx.Response(200, content=raw, headers={"content-type": "application/json"}),
    )
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
    finally:
        await oidc.close()


@pytest.mark.parametrize("status", [301, 302, 307, 401, 403, 429, 500, 503])
async def test_http_failure_and_redirect_never_follow_or_fall_back(settings, signing, status):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    oidc, requests, _ = issuer(
        settings,
        signing,
        lambda *_: httpx.Response(
            status, json=response, headers={"location": "https://foreign.invalid/introspect"}
        ),
    )
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
        assert len(requests) == 1
        assert requests[0].url.host == "keycloak"
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "content_type", ["", "text/html", "application/jwt", "application/json, text/plain"]
)
async def test_wrong_content_type_is_unavailable(settings, signing, content_type):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    oidc, _, _ = issuer(
        settings,
        signing,
        lambda *_: httpx.Response(200, json=response, headers={"content-type": content_type}),
    )
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
    finally:
        await oidc.close()


@pytest.mark.parametrize("failure", [httpx.ReadTimeout, httpx.ConnectError])
async def test_transport_errors_are_generic_and_do_not_reflect_secrets(
    settings, signing, failure, caplog
):
    settings = enabled(settings)
    encoded, _ = credential(settings, signing)
    secret = "synthetic-private-response-marker"
    oidc, _, _ = issuer(settings, signing, lambda *_: failure(secret))
    try:
        with pytest.raises(ProviderUnavailable) as caught:
            await oidc.access(encoded)
        assert caught.value.args == () and caught.value.__cause__ is None
        assert secret not in caplog.text + str(caught.value) + repr(caught.value)
        assert encoded not in caplog.text
    finally:
        await oidc.close()


async def test_stream_bound_stops_reading_and_closes_response(settings, signing):
    settings = enabled(settings)
    encoded, _ = credential(settings, signing)

    class Body(httpx.AsyncByteStream):
        chunks = 0
        closed = False

        async def __aiter__(self):
            for chunk in [b" " * 16384, b"x", b"never-read"]:
                self.chunks += 1
                yield chunk

        async def aclose(self):
            self.closed = True

    body = Body()
    oidc, _, _ = issuer(
        settings,
        signing,
        lambda *_: httpx.Response(200, stream=body, headers={"content-type": "application/json"}),
    )
    try:
        with pytest.raises(ProviderUnavailable):
            await oidc.access(encoded)
        assert body.chunks == 2 and body.closed
    finally:
        await oidc.close()


async def test_exact_response_limit_accepts_a_complete_valid_document(settings, signing):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    body = json.dumps(response).encode()
    body += b" " * (16384 - len(body))
    oidc, _, _ = issuer(
        settings,
        signing,
        lambda *_: httpx.Response(
            200, content=body, headers={"content-type": "Application/JSON; charset=utf-8"}
        ),
    )
    try:
        assert (await oidc.access(encoded)).token_id == response["jti"]
    finally:
        await oidc.close()


@pytest.mark.parametrize("change", [{"aud": "foreign-client"}, {"iss": "https://foreign.invalid"}])
async def test_signature_claim_rejection_precedes_online_authority(settings, signing, change):
    settings = enabled(settings)
    encoded, response = credential(settings, signing, **change)
    oidc, requests, _ = issuer(settings, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(encoded)
        assert requests == []
    finally:
        await oidc.close()


async def test_tampered_signature_cannot_be_rescued_by_active_reply(settings, signing):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    parts = encoded.split(".")
    parts[2] = ("A" if parts[2][0] != "A" else "B") + parts[2][1:]
    oidc, requests, _ = issuer(settings, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(".".join(parts))
        assert requests == []
    finally:
        await oidc.close()


async def test_bff_audience_is_required_even_if_introspection_says_active(settings, signing):
    settings = enabled(settings)
    encoded, response = credential(settings, signing, aud="fincopilot-api")
    oidc, requests, _ = issuer(settings, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(encoded)
        assert len(requests) == 1
    finally:
        await oidc.close()


async def test_default_disabled_preserves_offline_validation_without_online_probe(
    settings, signing
):
    assert settings.sandbox_credential_revocation is False
    encoded, response = credential(settings, signing)
    oidc, requests, _ = issuer(settings, signing, lambda *_: httpx.Response(503))
    try:
        assert (await oidc.access(encoded)).subject == response["sub"]
        assert requests == []
    finally:
        await oidc.close()


def test_review_profile_cannot_enable_isolated_issuer_policy(settings):
    review = {
        **settings.model_dump(),
        "app_env": "review",
        "database_url": settings.database_url.get_secret_value().replace(
            "/fincopilot_demo", "/fincopilot_review"
        ),
        "app_origin": "https://fincopilot.rootnode.cv",
        "oidc_issuer": "https://fincopilot.rootnode.cv/identity/realms/fincopilot-review",
        "cors_origins": ("https://fincopilot.rootnode.cv",),
    }
    assert Settings(**review).sandbox_credential_revocation is False
    with pytest.raises(ValidationError, match="requires an owned local fixture"):
        Settings(**{**review, "sandbox_credential_revocation": True})


@pytest.mark.parametrize("final", ["inactive", "unavailable"])
async def test_locked_browser_write_rechecks_online_authority_before_commit(
    settings, signing, monkeypatch, final
):
    settings = enabled(settings)
    encoded, response = credential(settings, signing)
    oidc, requests, _ = issuer(
        settings,
        signing,
        lambda request, count: (
            httpx.Response(200, json=response)
            if count <= 2
            else httpx.Response(200, json={"active": False})
            if final == "inactive"
            else httpx.Response(503)
        ),
    )

    class Cache(MemoryCache):
        async def exists(self, key):
            return key in self.values

    events = []

    class Database:
        async def execute(self, statement, parameters):
            events.append("advisory-lock")

        @asynccontextmanager
        async def begin(self):
            try:
                yield
            except BaseException:
                events.append("rollback")
                raise
            else:
                events.append("commit")

    @asynccontextmanager
    async def database_scope(_sessions):
        yield Database()

    monkeypatch.setattr(browser_tenants, "session_scope", database_scope)
    try:
        identity = await oidc.access(encoded)
        store = Sessions(settings, Cache())
        cookie, _ = await store.create(encoded, identity)
        app = SimpleNamespace(
            state=SimpleNamespace(
                settings=settings, oidc=oidc, sessions_store=store, sessions=object()
            )
        )
        request = Request(
            {
                "type": "http",
                "app": app,
                "headers": [
                    (b"host", b"localhost:13000"),
                    (b"cookie", (SESSION_COOKIE + "=" + cookie).encode()),
                ],
            }
        )
        with pytest.raises(HTTPException) as caught:
            async with browser_tenants.locked_session(request):
                events.append("protected-write")
        assert caught.value.status_code == (401 if final == "inactive" else 503)
        assert events == ["advisory-lock", "protected-write", "rollback"]
        assert len(requests) == 3
    finally:
        await oidc.close()
