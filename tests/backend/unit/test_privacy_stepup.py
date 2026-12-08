"""Actual signed OIDC authentication time, not a fresh access-token issue time."""

import time
from urllib.parse import parse_qs, urlsplit

import pytest
from fincopilot_api.oidc import CLIENT_ID, OIDC, AuthenticationFailure
from test_identity import provider, token
from test_identity import signing as signing


async def test_stepup_requests_actual_login_and_validates_signed_authentication_time(
    settings, signing
):
    oidc = OIDC(settings, provider(settings, signing, []))
    try:
        started = int(time.time())
        access = token(signing, settings)
        identity = await oidc.access(access)
        nonce = "a" * 64
        signed = token(signing, settings, aud=CLIENT_ID, nonce=nonce, auth_time=started)
        await oidc.id_token(signed, nonce, access, identity, authenticated_after=started)
        url = await oidc.authorization_url("b" * 64, nonce, "c" * 64, False, reauthenticate=True)
        query = parse_qs(urlsplit(url).query)
        assert query["prompt"] == ["login"] and query["max_age"] == ["0"]
        assert query["code_challenge_method"] == ["S256"]
    finally:
        await oidc.close()


@pytest.mark.parametrize("authentication", [None, "old", "future", True, "text", 1.2])
async def test_fresh_iat_does_not_replace_missing_old_future_or_malformed_auth_time(
    settings, signing, authentication
):
    oidc = OIDC(settings, provider(settings, signing, []))
    try:
        started = int(time.time())
        access = token(signing, settings)
        identity = await oidc.access(access)
        value = (
            started - 1
            if authentication == "old"
            else started + 100
            if authentication == "future"
            else authentication
        )
        changes = {} if authentication is None else {"auth_time": value}
        signed = token(signing, settings, aud=CLIENT_ID, nonce="a" * 64, **changes)
        with pytest.raises(AuthenticationFailure):
            await oidc.id_token(signed, "a" * 64, access, identity, authenticated_after=started)
    finally:
        await oidc.close()
