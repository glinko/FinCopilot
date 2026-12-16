"""Real signed access tokens with an in-memory owned issuer transport."""

from urllib.parse import parse_qs, urlsplit

import httpx2 as httpx
import pytest
from fincopilot_api.oidc import CLIENT_ID, AuthenticationFailure
from fincopilot_api.settings import Settings
from pydantic import ValidationError
from test_credential_revocation_transport import credential, issuer
from test_identity import signing as signing


def phone_settings(settings):
    return Settings(
        **{**settings.model_dump(), "sandbox_phone": True, "sandbox_credential_revocation": True}
    )


def test_phone_only_available_in_disposable_profile_with_revocation(settings):
    assert settings.sandbox_phone is False
    with pytest.raises(ValidationError, match="Phone verification requires"):
        Settings(**{**settings.model_dump(), "sandbox_phone": True})
    values = phone_settings(settings).model_dump()
    with pytest.raises(ValidationError):
        Settings(**{**values, "data_mode": "real"})
    review = {
        **values,
        "app_env": "review",
        "database_url": settings.database_url.get_secret_value().replace(
            "/fincopilot_demo", "/fincopilot_review"
        ),
        "app_origin": "https://fincopilot.rootnode.cv",
        "oidc_issuer": "https://fincopilot.rootnode.cv/identity/realms/fincopilot-review",
        "cors_origins": ("https://fincopilot.rootnode.cv",),
    }
    with pytest.raises(ValidationError, match="Phone verification requires"):
        Settings(**review)


@pytest.mark.parametrize("phone_mode", [True, False])
async def test_scope_is_method_specific(settings, signing, phone_mode):
    profile = phone_settings(settings) if phone_mode else settings
    oidc, _, _ = issuer(profile, signing, lambda *_: httpx.Response(503))
    try:
        url = await oidc.authorization_url("state", "nonce", "v" * 64, False)
        assert parse_qs(urlsplit(url).query)["scope"] == [
            "openid" if phone_mode else "openid email"
        ]
    finally:
        await oidc.close()


async def test_signed_proof_is_bound_to_subject_no_email_enrollment_and_revocable(
    settings, signing
):
    profile = phone_settings(settings)
    marker = profile.instance_id + "." + "d" * 64
    token, active = credential(
        profile, signing, fc_phone=marker, email_verified=True, email="fixture@example.invalid"
    )
    oidc, calls, _ = issuer(
        profile,
        signing,
        lambda _, n: httpx.Response(200, json=active if n == 1 else {"active": False}),
    )
    try:
        identity = await oidc.access(token)
        assert identity.subject == active["sub"] and identity.email is None
        assert marker not in repr(identity)
        with pytest.raises(AuthenticationFailure):
            await oidc.access(token)
        assert len(calls) == 2
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "proof",
    [
        None,
        "",
        True,
        42,
        {},
        ["x"],
        "b" * 32 + "." + "a" * 64,
        "a" * 32 + "." + "a" * 63,
        "a" * 32 + "." + "a" * 65,
        "a" * 32 + "." + "A" * 64,
        "a" * 32 + ":" + "d" * 64,
        "a" * 32 + "." + "d" * 64 + "\n",
    ],
)
async def test_phone_mode_denies_bad_marker_before_introspection(settings, signing, proof):
    profile = phone_settings(settings)
    token, response = credential(profile, signing, fc_phone=proof)
    oidc, calls, _ = issuer(profile, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(token)
        assert not calls
    finally:
        await oidc.close()


@pytest.mark.parametrize("change", [None, "aud", "iss", "azp"])
async def test_phone_mode_requires_signed_marker_and_existing_oidc_contract(
    settings, signing, change
):
    profile = phone_settings(settings)
    fields = (
        {}
        if change is None
        else {
            "fc_phone": profile.instance_id + "." + "f" * 64,
            change: "unexpected",
        }
    )
    token, response = credential(profile, signing, **fields)
    oidc, calls, _ = issuer(profile, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(token)
        assert not calls
    finally:
        await oidc.close()


@pytest.mark.parametrize("audience", ["fincopilot-api", CLIENT_ID])
@pytest.mark.parametrize("marker", [None, "a" * 32 + "." + "b" * 64])
async def test_default_profile_rejects_marker_presence(settings, signing, audience, marker):
    token, response = credential(settings, signing, fc_phone=marker)
    oidc, calls, _ = issuer(settings, signing, lambda *_: httpx.Response(200, json=response))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.decode(token, audience)
        assert not calls
    finally:
        await oidc.close()


async def test_phone_intent_is_private_single_use_and_exclusive(settings):
    from fincopilot_api.sessions import Sessions
    from test_identity import MemoryCache

    store = Sessions(phone_settings(settings), MemoryCache())
    with pytest.raises(AuthenticationFailure):
        await store.begin("/settings/privacy", "private")
    state, _, _, browser = await store.begin("/today", "private")
    pending = await store.consume(state, browser)
    assert pending["phone_intent"] == settings.instance_id + ":fincopilot:closed:v1"
    with pytest.raises(AuthenticationFailure):
        await store.consume(state, browser)
    for change in ({"phone_intent": "other"}, {"privacy_action": {}}, {"auth_brand": {}}):
        await store.put("login", state, {**pending, **change}, 300)
        with pytest.raises(AuthenticationFailure):
            await store.consume(state, browser)


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/workspaces",
        "/api/auth/entry",
        "/api/auth/tenant",
        "/api/v1/management",
        "/api/v1/privacy",
    ],
)
async def test_phone_fixture_excludes_sensitive_operations(path):
    from fincopilot_api.app import OwnedPhoneBoundary
    from fincopilot_api.errors import RequestContextMiddleware
    from fincopilot_api.telemetry.metrics import Telemetry
    from starlette.responses import Response

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(
            app=RequestContextMiddleware(
                OwnedPhoneBoundary(Response(status_code=204)), Telemetry("api")
            )
        ),
        base_url="http://localhost",
    ) as client:
        assert (await client.get("/api/auth/session")).status_code == 204
        assert (await client.get(path)).status_code == 404
        assert (await client.post(path)).status_code == 404
