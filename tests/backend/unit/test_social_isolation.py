"""Ensure identical opaque IDs never make two owned authorities interchangeable."""

import base64
import hashlib
import importlib.util
import secrets
from pathlib import Path

import jwt
import pytest


def load_fixture(name):
    path = Path(__file__).resolve().parents[3] / f"scripts/owned-{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_colliding_subjects_are_bound_to_different_authorities():
    google, facebook = map(load_fixture, ("google", "facebook"))
    g, f = (module.Provider(secrets.token_hex(32)) for module in (google, facebook))
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    )
    base = dict(
        response_type="code",
        state=secrets.token_hex(),
        code_challenge=challenge,
        code_challenge_method="S256",
    )
    ga = dict(
        base,
        client_id=google.CLIENT,
        redirect_uri=google.CALLBACK,
        scope="openid email",
        prompt="login",
        nonce=secrets.token_hex(),
    )
    fa = dict(base, client_id=facebook.CLIENT_ID, redirect_uri=facebook.CALLBACK, scope="email")
    for provider, own, other in ((g, ga, fa), (f, fa, ga)):
        for field in ("client_id", "redirect_uri"):
            with pytest.raises(ValueError):
                provider.authorize(own | {field: other[field]}, "twin")
    gc, fc = g.authorize(ga, "twin")["code"], f.authorize(fa, "twin")["code"]
    exchange = dict(grant_type="authorization_code", code_verifier=verifier)
    ge = dict(exchange, redirect_uri=google.CALLBACK)
    fe = dict(exchange, redirect_uri=facebook.CALLBACK)
    with pytest.raises(ValueError):
        g.token(dict(ge, code=fc))
    with pytest.raises(ValueError):
        f.token(dict(fe, code=gc))
    gt, ft = g.token(dict(ge, code=gc)), f.token(dict(fe, code=fc))
    assert not f.inspect(gt["access_token"])["data"]["is_valid"]
    with pytest.raises(ValueError):
        f.profile(gt["access_token"])
    claims = jwt.decode(
        gt["id_token"],
        jwt.PyJWK.from_dict(g.jwks()["keys"][0]).key,
        algorithms=["RS256"],
        issuer=google.ISSUER,
        audience=google.CLIENT,
    )
    profile = f.profile(ft["access_token"])
    assert claims["sub"] == profile["id"] == "0009007199254740991"
    assert claims["email"] == profile["email"]
    assert "id_token" not in ft
