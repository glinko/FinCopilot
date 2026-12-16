"""Owned P2-46 bridge contract over loopback. TLS and real navigation are separate."""

import base64
import html
import json
import re
import secrets
from http.client import HTTPConnection
from threading import Thread
from types import SimpleNamespace
from urllib.parse import parse_qsl, urlencode, urlsplit

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from test_identity_social_server import transport
from test_owned_apple import apple, assertion, request
from test_owned_apple import key as key

NATIVE = "http://localhost:18080/realms/fincopilot-dev/broker/owned-apple/endpoint"


def registration(key):
    der = key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    return dict(kid="test-1", public_key=base64.b64encode(der).decode())


@pytest.fixture
def bridge(key):
    secret = secrets.token_hex(32)
    actors = {name: secrets.token_urlsafe(32) for name in ("upstream", "minimal", "cancel")}
    env = dict(
        FC_SOCIAL_PROVIDER="apple",
        FC_SOCIAL_SECRET=secret,
        FC_SOCIAL_ACTORS=json.dumps(actors),
        FINCOPILOT_APP_ENV="development",
        FINCOPILOT_DATA_MODE="synthetic",
    )
    service = transport.Fixture(env, apple)
    auth = {"Authorization": "Basic " + base64.b64encode(f"owned-apple:{secret}".encode()).decode()}
    with transport.PrivateServer(("127.0.0.1", 0), service) as server:
        thread = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()

        def call(path, body=None, headers=None, status=200):
            client = HTTPConnection(*server.server_address, timeout=3)
            try:
                extra = (
                    {} if body is None else {"Content-Type": "application/x-www-form-urlencoded"}
                )
                client.request(
                    "GET" if body is None else "POST",
                    "/owned-apple/" + path,
                    None if body is None else urlencode(body),
                    extra | (headers or {}),
                )
                response = client.getresponse()
                data = response.read().decode()
                assert response.status == status
                assert response.getheader("Cache-Control") == "no-store"
                if status == 400:
                    assert json.loads(data) == {"error": "invalid_request"}
                return response.headers, data
            finally:
                client.close()

        try:
            yield SimpleNamespace(call=call, auth=auth, key=key, actors=actors)
        finally:
            server.shutdown()
            thread.join(timeout=3)


def prepare(bridge, actor="upstream"):
    call = bridge.call
    _, body = call("register", registration(bridge.key), bridge.auth)
    assert json.loads(body) == {}
    params, verifier = request()
    params.update(redirect_uri=NATIVE, scope="openid email", prompt="login")
    del params["response_mode"]
    first, _ = call("authorize?" + urlencode(params), status=303)
    start = first["Location"]
    assert start.startswith("https://broker.invalid/start?handle=")
    entry = "start?" + urlsplit(start).query
    second, _ = call(entry, status=303)
    call(entry, status=400)
    cookie = second["Set-Cookie"]
    assert "Domain" not in cookie
    assert all(flag in cookie for flag in ("HttpOnly", "Secure", "SameSite=None", "Path=/"))
    target = second["Location"]
    assert target.startswith("https://apple.invalid/authorize?")
    query = urlsplit(target).query
    upstream = dict(parse_qsl(query))
    assert re.fullmatch("[A-Za-z0-9_-]{43}", upstream["state"])
    assert cookie.startswith("__Host-apple-" + upstream["state"] + "=")
    assert upstream["scope"] == "name email" and upstream["response_mode"] == "form_post"
    assert upstream["state"] != params["state"] and upstream["nonce"] == params["nonce"]
    assert (
        upstream["redirect_uri"] == apple.CALLBACK
        and upstream["code_challenge"] == params["code_challenge"]
    )
    _, login = call("form?" + query)
    assert 'action="/authorize"' in login
    call("form?" + query, status=400)
    handle = re.search(r'name="handle" value="([^"]+)"', login).group(1)
    credentials = dict(handle=handle, username=actor, password=bridge.actors[actor])
    post, response = call("form", credentials)
    call("form", credentials, status=400)
    assert post["Referrer-Policy"] == "origin" and 'id="apple-return"' in response
    assert f'method="post" action="{apple.CALLBACK}"' in response
    values = {
        key: html.unescape(value)
        for key, value in re.findall(r'name="([^"]+)" value="([^"]+)"', response)
    }
    assert values["state"] == upstream["state"]
    headers = {
        "Origin": apple.ISSUER,
        "Sec-Fetch-Site": "cross-site",
        "Cookie": cookie.split(";")[0],
    }
    return values, headers, params, verifier


def test_one_key_registration_only(bridge):
    call = bridge.call
    form = registration(bridge.key)
    call("certs", status=400)
    call("register", form, status=400)
    call("register", form | {"public_key": "bad"}, bridge.auth, 400)
    call("register", form, bridge.auth)
    _, first = call("certs")
    call("register", form, bridge.auth)
    call("register", form | {"kid": "another"}, bridge.auth, 400)
    call("register", registration(ec.generate_private_key(ec.SECP256R1())), bridge.auth, 400)
    assert first == call("certs")[1]


def test_one_use_opaque_translation_and_signed_exchange(bridge, capsys):
    call = bridge.call
    values, headers, native, verifier = prepare(bridge)
    assert json.loads(values["user"])["email"] == apple.RELAY
    values["user"] = '{"sub":"different","email":"other@owned.invalid"}'
    result, _ = call("return", values, headers, 303)
    assert "Max-Age=0" in result["Set-Cookie"]
    call("return", values, headers, 400)
    destination = result["Location"]
    assert destination.startswith(NATIVE + "?")
    callback = dict(parse_qsl(urlsplit(destination).query))
    assert callback.keys() == {"state", "code"} and callback["state"] == native["state"]
    assert (
        re.fullmatch("[A-Za-z0-9_-]{43}", callback["code"]) and callback["code"] != values["code"]
    )
    token = dict(
        code=callback["code"],
        grant_type="authorization_code",
        code_verifier=verifier,
        redirect_uri=NATIVE,
        apple_assertion=assertion(bridge.key),
    )
    call("token", token, status=400)
    call("token", token | {"code": values["code"]}, bridge.auth, 400)
    _, body = call("token", token, bridge.auth)
    call("token", token, bridge.auth, 400)
    keys = json.loads(call("certs")[1])
    subject = apple.verify_identity(json.loads(body)["id_token"], keys, native["nonce"])[-1]
    assert subject == apple.SUBJECTS["upstream"]
    assert "user" not in prepare(bridge)[0]
    assert capsys.readouterr() == ("", "")


def test_cancel_returns_no_code(bridge):
    values, headers, native, _ = prepare(bridge, "cancel")
    response, _ = bridge.call("return", values, headers, 303)
    assert dict(parse_qsl(urlsplit(response["Location"]).query)) == {
        "state": native["state"],
        "error": "access_denied",
    }
    bridge.call("return", values, headers, 400)


def test_cookie_origin_state_and_authorization_code_are_bound(bridge):
    call = bridge.call
    first, headers, _, _ = prepare(bridge, "minimal")
    second, other, _, _ = prepare(bridge)
    assert "user" not in first
    for name in headers:
        call("return", first, {k: v for k, v in headers.items() if k != name}, 400)
    call("return", first, other, 400)
    incorrect = headers["Cookie"].partition("=")[0] + "=" + other["Cookie"].partition("=")[2]
    denied, _ = call("return", first, headers | {"Cookie": incorrect}, 400)
    assert "Set-Cookie" not in denied
    call("return", first, headers, 303)
    call("return", first, headers, 400)
    call("return", second | {"code": first["code"]}, other, 400)
    call("return", second, other, 303)
    call("return", second, other, 400)


def test_two_tabs_can_finish_in_reverse_order_and_only_clear_their_own_cookie(bridge):
    first, headers, native, _ = prepare(bridge, "minimal")
    second, other, cancel, _ = prepare(bridge, "cancel")
    assert first["state"] != second["state"]
    shared = "extra=unrelated; " + other["Cookie"] + "; " + headers["Cookie"]
    finished, _ = bridge.call("return", second, other | {"Cookie": shared}, 303)
    assert len(finished.get_all("Set-Cookie")) == 1
    assert finished["Set-Cookie"].startswith("__Host-apple-" + second["state"] + "=;")
    assert "Max-Age=0" in finished["Set-Cookie"]
    assert dict(parse_qsl(urlsplit(finished["Location"]).query)) == {
        "state": cancel["state"],
        "error": "access_denied",
    }
    bridge.call("return", second, other | {"Cookie": shared}, 400)
    remaining = headers | {"Cookie": headers["Cookie"] + "; extra=unrelated"}
    result, _ = bridge.call("return", first, remaining, 303)
    assert result["Set-Cookie"].startswith("__Host-apple-" + first["state"] + "=;")
    assert dict(parse_qsl(urlsplit(result["Location"]).query))["state"] == native["state"]
    bridge.call("return", first, remaining, 400)


def test_invalid_form_or_cookie_rejected_before_exchange(bridge):
    call = bridge.call
    values, headers, _, _ = prepare(bridge)
    call("return", status=400)
    call("return", list(values.items()) + [("state", "extra")], headers, 400)
    call("return", values, headers | {"Origin": "https://broker.invalid"}, 400)
    call("return", values, headers | {"Sec-Fetch-Site": "same-site"}, 400)
    call("return", values | {"state": "unknown"}, headers, 400)
    call("return", values, headers | {"Cookie": headers["Cookie"] + "; " + headers["Cookie"]}, 400)
    call("return", values, headers | {"Cookie": headers["Cookie"] + "; other=1; other=2"}, 400)
    call("return", values, headers, 303)
    call("return", values, headers, 400)


@pytest.mark.parametrize("state", ["x" * 42, "x" * 44, "=" * 43, "x" * 42 + ";", "x" * 43 + "\n"])
def test_cookie_name_rejects_non_opaque_state(state):
    with pytest.raises(ValueError):
        transport.apple_cookie_name(state)


def test_stale_return_handle_and_missing_assertion(bridge, monkeypatch):
    call = bridge.call
    clock = 0
    monkeypatch.setattr(transport, "time", SimpleNamespace(monotonic=lambda: clock))
    values, headers, _, _ = prepare(bridge)
    clock += apple.CODE_TTL
    call("return", values, headers, 400)
    values, headers, _, verifier = prepare(bridge)
    response, _ = call("return", values, headers, 303)
    code = dict(parse_qsl(urlsplit(response["Location"]).query))["code"]
    token = dict(
        code=code, redirect_uri=NATIVE, grant_type="authorization_code", code_verifier=verifier
    )
    call("token", token, bridge.auth, 400)
    call("token", token | {"apple_assertion": assertion(bridge.key)}, bridge.auth, 400)
