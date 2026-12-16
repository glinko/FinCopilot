"""Offline broker contract for the owned Google-shaped signing fixture."""

import base64
import hashlib
import importlib.util
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import jwt
import pytest

spec = importlib.util.spec_from_file_location(
    "owned_google", Path(__file__).resolve().parents[3] / "scripts/owned-google.py"
)
assert spec and spec.loader
google = importlib.util.module_from_spec(spec)
spec.loader.exec_module(google)


@pytest.fixture
def provider():
    return google.Provider(secrets.token_hex(32))


@pytest.fixture
def flow():
    verifier = secrets.token_urlsafe(64)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    )
    return (
        dict(
            client_id=google.CLIENT,
            redirect_uri=google.CALLBACK,
            response_type="code",
            scope="email openid",
            prompt="login",
            state=secrets.token_hex(),
            nonce=secrets.token_hex(),
            code_challenge=challenge,
            code_challenge_method="S256",
        ),
        dict(redirect_uri=google.CALLBACK, grant_type="authorization_code", code_verifier=verifier),
    )


def exchange(provider, flow, actor):
    auth, request = flow
    response = provider.authorize(auth, actor)
    assert response == {"state": auth["state"], "code": response["code"]}
    result = provider.token(dict(request, code=response["code"]))
    assert set(result) == {"access_token", "id_token", "token_type", "expires_in", "scope"}
    (key,) = provider.jwks()["keys"]
    assert set(key) == {"kty", "e", "n", "kid", "alg", "use"}
    assert jwt.get_unverified_header(result["id_token"])["kid"] == key["kid"]
    return jwt.decode(
        result["id_token"],
        jwt.PyJWK.from_dict(key).key,
        algorithms=["RS256"],
        audience=google.CLIENT,
        issuer=google.ISSUER,
    )


@pytest.mark.parametrize(
    ("actor", "suffix"), [("twin", 1), ("upstream", 2), ("minimal", 3), ("only", 4), ("hd", 9)]
)
def test_signed_identity(provider, flow, actor, suffix):
    claims = exchange(provider, flow, actor)
    assert claims["sub"] == "000900719925474099" + str(suffix)
    assert claims["nonce"] == flow[0]["nonce"]
    assert claims["exp"] - claims["iat"] == 120
    extra = {
        k: v for k, v in claims.items() if k not in {"sub", "iss", "aud", "iat", "exp", "nonce"}
    }
    assert extra == {
        "twin": {"email": "same@owned.invalid", "email_verified": True},
        "hd": {"email": "same@owned.invalid", "hd": "owned.invalid", "email_verified": False},
    }.get(actor, {})


def test_negative_callbacks(provider, flow):
    auth, _ = flow
    assert provider.authorize(auth, "cancel") == {"error": "access_denied", "state": auth["state"]}
    assert exchange(provider, flow, "wrong-nonce")["nonce"] != auth["nonce"]
    for actor, error in (
        ("expired", jwt.ExpiredSignatureError),
        ("wrong-issuer", jwt.InvalidIssuerError),
        ("wrong-audience", jwt.InvalidAudienceError),
    ):
        with pytest.raises(error):
            exchange(provider, flow, actor)


def test_reject_invalid_requests(provider, flow):
    auth, request = flow
    for name in auth:
        with pytest.raises(ValueError):
            provider.authorize({k: v for k, v in auth.items() if k != name}, "minimal")
    for update in (
        {"scope": "openid email profile"},
        {"redirect_uri": google.CALLBACK + "/other"},
        {"prompt": "none"},
        {"code_challenge_method": "plain"},
        {"extra": "unexpected"},
    ):
        with pytest.raises(ValueError):
            provider.authorize(auth | update, "minimal")
    with pytest.raises(ValueError):
        provider.authorize(auth, "unrecognized")
    grant = dict(request, code=provider.authorize(auth, "upstream")["code"])
    for change in (
        {"client_id": "other"},
        {"redirect_uri": "https://other.invalid"},
        {"grant_type": "refresh_token"},
        {"code_verifier": secrets.token_urlsafe(64)},
        {},
    ):
        with pytest.raises(ValueError):
            provider.token(grant | change)


def test_single_redemption(provider, flow):
    auth, request = flow
    grant = dict(request, code=provider.authorize(auth, "only")["code"])

    def redeem(_):
        try:
            provider.token(grant)
        except ValueError:
            return False
        return True

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(redeem, range(8))) == 1


def test_expiry_and_capacity(provider, flow, monkeypatch):
    auth, request = flow
    now = 0
    monkeypatch.setattr(google, "time", SimpleNamespace(monotonic=lambda: now, time=time.time))
    monkeypatch.setattr(google, "MAX_PENDING", 1)
    code = provider.authorize(auth, "only")["code"]
    with pytest.raises(ValueError):
        provider.authorize(auth, "only")
    now += google.CODE_TTL
    with pytest.raises(ValueError):
        provider.token(dict(request, code=code))
    assert provider.authorize(auth, "only")["code"] != code
