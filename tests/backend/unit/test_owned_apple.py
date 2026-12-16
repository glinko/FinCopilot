"""Offline synthetic P2-46 protocol checks, no browser or real Apple traffic."""

import base64
import hashlib
import importlib.util
import json
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

spec = importlib.util.spec_from_file_location(
    "owned_apple", Path(__file__).resolve().parents[3] / "scripts/owned-apple.py"
)
assert spec and spec.loader
apple = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apple)


def assertion(key, kid="test-1", **changes):
    now = int(time.time())
    claims = {
        "iss": apple.TEAM,
        "sub": apple.CLIENT,
        "aud": apple.ISSUER,
        "iat": now,
        "exp": now + 90,
    }
    return jwt.encode(claims | changes, key, algorithm="ES256", headers={"kid": kid})


@pytest.fixture
def key():
    return ec.generate_private_key(ec.SECP256R1())


@pytest.fixture
def provider(key):
    return apple.Provider("test-1", key.public_key())


def request():
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    )
    return dict(
        client_id=apple.CLIENT,
        redirect_uri=apple.CALLBACK,
        response_type="code",
        response_mode="form_post",
        scope="name email",
        state=secrets.token_hex(32),
        nonce=secrets.token_hex(32),
        code_challenge=challenge,
        code_challenge_method="S256",
    ), verifier


def grant(provider, key, actor):
    auth, verifier = request()
    fields = provider.authorize(auth, actor)
    code = apple.callback_code("POST", apple.CALLBACK, fields, auth["state"])
    return (
        fields,
        auth["nonce"],
        dict(
            client_id=apple.CLIENT,
            redirect_uri=apple.CALLBACK,
            client_secret=assertion(key),
            grant_type="authorization_code",
            code=code,
            code_verifier=verifier,
        ),
    )


def exchange(provider, key, actor):
    fields, nonce, params = grant(provider, key, actor)
    response = provider.token(params)
    assert set(response) == {"access_token", "expires_in", "token_type", "id_token"}
    signed = response["id_token"]
    jwks = provider.jwks()
    identity = apple.verify_identity(signed, jwks, nonce)
    (public,) = jwks["keys"]
    assert set(public) == {"kid", "use", "kty", "n", "e", "alg"}
    claims = jwt.decode(
        signed,
        jwt.PyJWK.from_dict(public).key,
        algorithms=["RS256"],
        issuer=apple.ISSUER,
        audience=apple.CLIENT,
    )
    assert claims["nonce"] == nonce and "name" not in claims
    return fields, identity, claims


def test_relay_repeat_change_and_same_address_are_scoped_by_subject(provider, key):
    first, identity, claims = exchange(provider, key, "upstream")
    user = json.loads(first["user"])
    assert user["name"] and user["email"] == claims["email"] == apple.RELAY
    assert claims["is_private_email"] == "true"
    repeated, again, missing = exchange(provider, key, "upstream")
    assert again == identity and "user" not in repeated
    assert not {"email", "email_verified", "is_private_email"} & missing.keys()
    changed, stable, updated = exchange(provider, key, "changed")
    assert stable == identity and updated["email"] != claims["email"] and "user" not in changed
    _, another, twin = exchange(provider, key, "relay-twin")
    assert twin["email"] == claims["email"] and another != identity
    _, mixed, _ = exchange(provider, key, "relay")
    assert another != mixed and another[-1].casefold() == mixed[-1].casefold()


@pytest.mark.parametrize(
    ("actor", "index"), [("twin", 1), ("upstream", 2), ("minimal", 3), ("only", 4)]
)
def test_opaque_subject_is_not_a_google_or_facebook_key(provider, key, actor, index):
    _, identity, claims = exchange(provider, key, actor)
    subject = "000900719925474099" + str(index)
    assert identity == (apple.ISSUER, apple.TEAM, apple.CLIENT, subject)
    assert claims["sub"] == subject
    if actor == "upstream":
        assert claims["email"] == apple.RELAY
    elif actor == "twin":
        assert claims["email"] == "same@owned.invalid"
    else:
        assert "email" not in claims


def test_cancellation_and_unsigned_profile_cannot_choose_an_account(provider, key):
    auth, _ = request()
    result = provider.authorize(auth, "cancel")
    assert result == {"state": auth["state"], "error": "user_cancelled_authorize"}
    with pytest.raises(ValueError):
        apple.callback_code("POST", apple.CALLBACK, result, auth["state"])
    fields, nonce, params = grant(provider, key, "relay")
    fields["user"] = json.dumps({"sub": apple.SUBJECTS["only"], "email": "same@owned.invalid"})
    params["code"] = apple.callback_code("POST", apple.CALLBACK, fields, fields["state"])
    signed = provider.token(params)["id_token"]
    assert apple.verify_identity(signed, provider.jwks(), nonce)[-1] == apple.SUBJECTS["relay"]


def test_reject_malformed_authorizations_and_callback_substitution(provider):
    auth, _ = request()
    for name in auth:
        with pytest.raises(ValueError):
            provider.authorize({k: v for k, v in auth.items() if k != name}, "relay")
    for change in (
        {"client_id": "owned-google"},
        {"redirect_uri": apple.CALLBACK + "/extra"},
        {"scope": "name email profile"},
        {"response_mode": "query"},
        {"response_type": "id_token"},
        {"code_challenge_method": "plain"},
        {"nonce": ""},
        {"extra": "x"},
    ):
        with pytest.raises(ValueError):
            provider.authorize(auth | change, "relay")
    fields = provider.authorize(auth, "relay")
    assert "user" in fields
    for method, url, body, state in (
        ("GET", apple.CALLBACK, fields, auth["state"]),
        ("POST", apple.CALLBACK + "?query", fields, auth["state"]),
        ("POST", apple.CALLBACK, fields, "other"),
        ("POST", apple.CALLBACK, fields | {"error": "cancel"}, auth["state"]),
    ):
        with pytest.raises(ValueError):
            apple.callback_code(method, url, body, state)


@pytest.mark.parametrize("actor", ["wrong-nonce", "wrong-issuer", "wrong-audience", "expired"])
def test_reject_invalid_signed_response(provider, key, actor):
    _, nonce, params = grant(provider, key, actor)
    signed = provider.token(params)["id_token"]
    with pytest.raises(ValueError):
        apple.verify_identity(signed, provider.jwks(), nonce)


def test_wrong_client_assertion_issuer_audience_time_key_or_group(provider, key):
    _, _, params = grant(provider, key, "only")
    now = int(time.time())
    for change in (
        {"iss": "another-team"},
        {"sub": "other-service"},
        {"aud": "https://other.invalid"},
        {"aud": [apple.ISSUER, "other"]},
        {"iat": now - 200, "exp": now - 20},
        {"exp": now + 600},
        {"iat": now + 60},
        {"kid": "unknown"},
    ):
        with pytest.raises(ValueError):
            provider.token(params | {"client_secret": assertion(key, **change)})
    other = ec.generate_private_key(ec.SECP256R1())
    for invalid in (
        assertion(other),
        "bad",
        jwt.encode(
            {"sub": apple.CLIENT},
            secrets.token_bytes(32),
            algorithm="HS256",
            headers={"kid": "test-1"},
        ),
    ):
        with pytest.raises(ValueError):
            provider.token(params | {"client_secret": invalid})
    with pytest.raises(ValueError):
        apple.Provider("test-1", other)
    with pytest.raises(ValueError):
        apple.Provider("test-1", ec.generate_private_key(ec.SECP384R1()).public_key())


def test_client_and_issuer_rotation(provider, key):
    _, nonce, params = grant(provider, key, "upstream")
    fresh = ec.generate_private_key(ec.SECP256R1())
    provider.rotate_client_key("test-2", fresh.public_key())
    with pytest.raises(ValueError):
        provider.rotate_client_key("test-1", key.public_key())
    with pytest.raises(ValueError):
        provider.token(params)
    signed = provider.token(params | {"client_secret": assertion(fresh, "test-2")})["id_token"]
    previous = provider.jwks()
    assert apple.verify_identity(signed, previous, nonce)[-1] == apple.SUBJECTS["upstream"]
    provider.rotate_issuer_key()
    with pytest.raises(ValueError):
        apple.verify_identity(signed, provider.jwks(), nonce)
    _, current, params = grant(provider, fresh, "upstream")
    rotated = provider.token(params | {"client_secret": assertion(fresh, "test-2")})["id_token"]
    with pytest.raises(ValueError):
        apple.verify_identity(rotated, previous, current)
    with pytest.raises(ValueError):
        apple.verify_identity(rotated, provider.jwks(), nonce)
    assert (
        apple.verify_identity(rotated, provider.jwks(), current)[-1] == apple.SUBJECTS["upstream"]
    )


def test_single_use_code_and_bound_exchange(provider, key):
    _, _, params = grant(provider, key, "minimal")
    other = apple.Provider("test-1", key.public_key())
    with pytest.raises(ValueError):
        other.token(params)
    for mutation in (
        dict(client_id="owned-facebook"),
        dict(redirect_uri=apple.CALLBACK + "/other"),
        dict(grant_type="refresh_token"),
        dict(code_verifier=secrets.token_urlsafe(48)),
        {},
    ):
        with pytest.raises(ValueError):
            provider.token(params | mutation)
    _, _, params = grant(provider, key, "only")

    def attempt(_):
        try:
            provider.token(params)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(attempt, range(8))) == 1


def test_code_expiry_and_capacity(provider, key, monkeypatch):
    now = 0
    monkeypatch.setattr(apple, "time", SimpleNamespace(monotonic=lambda: now, time=time.time))
    monkeypatch.setattr(apple, "MAX_PENDING", 1)
    _, _, params = grant(provider, key, "only")
    with pytest.raises(ValueError):
        grant(provider, key, "minimal")
    now += apple.CODE_TTL
    with pytest.raises(ValueError):
        provider.token(params)
    assert exchange(provider, key, "minimal")[1][-1] == apple.SUBJECTS["minimal"]


def test_wrong_issuer_key_even_with_matching_identifier(provider, key):
    _, nonce, params = grant(provider, key, "upstream")
    signed = provider.token(params)["id_token"]
    other = apple.Provider("test-1", key.public_key())
    substituted = other.jwks()
    substituted["keys"][0]["kid"] = provider.jwks()["keys"][0]["kid"]
    with pytest.raises(ValueError):
        apple.verify_identity(signed, substituted, nonce)


def test_no_signing_fallback_when_assertion_unavailable(provider, key):
    _, _, params = grant(provider, key, "minimal")
    del params["client_secret"]
    with pytest.raises(ValueError):
        provider.token(params)
    with pytest.raises(ValueError):
        provider.token(params | {"client_secret": ""})
