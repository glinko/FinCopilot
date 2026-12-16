"""Isolated OAuth contract checks for the P2-47 carrier."""

import base64
import hashlib
import importlib.util
import secrets
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest

SOURCE = Path(__file__).resolve().parents[3] / "scripts/owned-facebook.py"
SPEC = importlib.util.spec_from_file_location("owned_facebook", SOURCE)
assert SPEC and SPEC.loader
fb = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fb)
AUTH = dict(
    client_id="owned-facebook",
    redirect_uri=fb.CALLBACK,
    response_type="code",
    scope="email",
    state="opaque.state",
)
EXCHANGE = dict(grant_type="authorization_code", redirect_uri=fb.CALLBACK)


@pytest.fixture
def provider():
    return fb.Provider(secrets.token_urlsafe(32))


def issue(provider, actor="minimal"):
    response = provider.authorize(AUTH, actor)
    assert response == {"state": AUTH["state"], "code": response["code"]}
    result = provider.token({**EXCHANGE, "code": response["code"]})
    assert result == {
        "access_token": result["access_token"],
        "token_type": "bearer",
        "expires_in": 180,
    }
    return result["access_token"]


@pytest.mark.parametrize(
    ("actor", "index"), [("twin", 1), ("upstream", 2), ("minimal", 3), ("only", 4)]
)
def test_minimal_app_scoped_subject(provider, actor, index):
    token = issue(provider, actor)
    assert token != issue(provider, actor)
    subject = "000900719925474099" + str(index)
    expected = {"id": subject}
    if actor == "twin":
        expected["email"] = "same@owned.invalid"
    assert provider.profile(token) == expected
    data = provider.inspect(token)["data"]
    assert data["is_valid"] and data["type"] == "USER"
    assert data["user_id"] == subject and data["app_id"] == AUTH["client_id"]
    assert data["scopes"] == ["public_profile", "email"]
    provider.revoke(token)
    assert not provider.inspect(token)["data"]["is_valid"]
    with pytest.raises(ValueError):
        provider.profile(token)


def test_distinct_negative_conditions(provider):
    assert provider.authorize(AUTH, "cancel") == {"error": "access_denied", "state": AUTH["state"]}
    assert provider.inspect(issue(provider, "wrong-app"))["data"]["app_id"] != AUTH["client_id"]
    token = issue(provider, "mismatch")
    assert provider.inspect(token)["data"]["user_id"] != provider.profile(token)["id"]
    partial = issue(provider, "partial")
    assert provider.inspect(partial)["data"]["scopes"] == ["public_profile"]
    assert "email" not in provider.profile(partial)
    for actor in ("revoked", "expired"):
        token = issue(provider, actor)
        data = provider.inspect(token)["data"]
        assert not data["is_valid"]
        assert (data["expires_at"] < fb.time.time()) == (actor == "expired")
        with pytest.raises(ValueError):
            provider.profile(token)


@pytest.mark.parametrize(
    "patch",
    [
        {"scope": "email friends"},
        {"redirect_uri": fb.CALLBACK + "/"},
        {"client_id": "other"},
        {"response_type": "token"},
        {"state": ""},
        {"state": "bad\nstate"},
        {"nonce": "oidc"},
        {"code_challenge_method": "plain", "code_challenge": "a" * 43},
        {"code_challenge_method": "S256"},
        {"code_challenge": "a" * 43},
    ],
)
def test_reject_invalid_authorization(provider, patch):
    with pytest.raises(ValueError):
        provider.authorize({**AUTH, **patch}, "twin")


@pytest.mark.parametrize(
    "patch",
    [
        {"client_id": "other"},
        {"client_secret": "wrong"},
        {"redirect_uri": fb.CALLBACK + "/"},
        {"grant_type": "refresh_token"},
        {"code_verifier": "a" * 43},
    ],
)
def test_reject_invalid_exchange(provider, patch):
    code = provider.authorize(AUTH, "twin")["code"]
    with pytest.raises(ValueError):
        provider.token({**EXCHANGE, "code": code, **patch})


def test_pkce_and_single_use(provider):
    verifier = secrets.token_urlsafe(32)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    )
    request = {**AUTH, "code_challenge_method": "S256", "code_challenge": challenge}
    for patch in ({}, {"code_verifier": "a" * 43}):
        code = provider.authorize(request, "upstream")["code"]
        with pytest.raises(ValueError):
            provider.token({**EXCHANGE, "code": code, **patch})
        with pytest.raises(ValueError):
            provider.token({**EXCHANGE, "code": code, "code_verifier": verifier})
    code = provider.authorize(request, "upstream")["code"]

    def exchange(_):
        try:
            return bool(provider.token({**EXCHANGE, "code": code, "code_verifier": verifier}))
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(exchange, range(8))) == 1


def test_time_bound(provider, monkeypatch):
    now = 1000
    monkeypatch.setattr(fb, "time", SimpleNamespace(monotonic=lambda: now, time=lambda: now))
    token = issue(provider)
    code = provider.authorize(AUTH, "twin")["code"]
    now += fb.CODE_TTL
    with pytest.raises(ValueError):
        provider.token({**EXCHANGE, "code": code})
    assert provider.inspect(token)["data"]["is_valid"]
    now += fb.TOKEN_TTL - fb.CODE_TTL
    assert not provider.inspect(token)["data"]["is_valid"]
    with pytest.raises(ValueError):
        provider.profile(token)
