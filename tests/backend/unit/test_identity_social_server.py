"""Loopback transport checks with fresh synthetic credentials per case."""

import base64
import hashlib
import importlib.util
import json
import re
import secrets
import threading
from http.client import HTTPConnection
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode

import pytest


def load(name):
    path = Path(__file__).resolve().parents[3] / "scripts" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


transport = load("identity-social-server")


@pytest.fixture(params=["google", "facebook"])
def flow(request):
    name = request.param
    client = "owned-" + name
    module = load(client)
    secret = secrets.token_hex(32)
    password = secrets.token_urlsafe(24)
    env = dict(
        FINCOPILOT_APP_ENV="development",
        FINCOPILOT_DATA_MODE="synthetic",
        FC_SOCIAL_PROVIDER=name,
        FC_SOCIAL_SECRET=secret,
        FC_SOCIAL_ACTORS=json.dumps({"minimal": password}),
    )
    fixture = transport.Fixture(env, module)
    verifier = secrets.token_urlsafe(48)
    auth = dict(
        client_id=client,
        redirect_uri=module.CALLBACK,
        response_type="code",
        state=secrets.token_urlsafe(),
        scope="email",
        code_challenge_method="S256",
        code_challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("="),
    )
    if name == "google":
        auth.update(scope="openid email", prompt="login", nonce=secrets.token_urlsafe())
    basic = "Basic " + base64.b64encode(f"{client}:{secret}".encode()).decode()
    with transport.PrivateServer(("127.0.0.1", 0), fixture) as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()

        def call(path, data=None, header=None, status=200):
            conn = HTTPConnection(*server.server_address, timeout=3)
            headers = {} if header is None else {"Authorization": header}
            if data is not None:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            try:
                conn.request(
                    "GET" if data is None else "POST",
                    f"/{client}/{path}",
                    None if data is None else urlencode(data),
                    headers,
                )
                response = conn.getresponse()
                body = response.read().decode()
                assert response.status == status
                assert response.getheader("Cache-Control") == "no-store"
                if status == 400:
                    assert json.loads(body) == {"error": "invalid_request"}
                if status == 303:
                    return response.getheader("Location")
                return body
            finally:
                conn.close()

        try:
            yield SimpleNamespace(
                name=name,
                auth=auth,
                call=call,
                basic=basic,
                env=env,
                fixture=fixture,
                module=module,
                password=password,
                verifier=verifier,
            )
        finally:
            server.shutdown()
            thread.join(timeout=3)


def login(flow):
    html = flow.call("authorize?" + urlencode(flow.auth))
    for identifier in ("kc-form-login", "username", "password", "kc-login"):
        assert f'id="{identifier}"' in html
    assert flow.auth["state"] not in html
    handle = re.search(r'name="handle" value="([^"]+)"', html).group(1)
    return dict(handle=handle, username="minimal", password=flow.password)


@pytest.mark.parametrize("auth_mode", ["basic", "post"])
def test_browser_and_backchannel(flow, auth_mode, capsys):
    call = flow.call
    form = login(flow)
    location = call("authorize", form, status=303)
    call("authorize", form, status=400)
    callback, query = location.split("?")
    assert callback == flow.module.CALLBACK
    params = parse_qs(query)
    assert params["state"] == [flow.auth["state"]]
    grant = dict(
        code=params["code"][0],
        grant_type="authorization_code",
        code_verifier=flow.verifier,
        redirect_uri=callback,
    )
    call("token", grant, status=400)
    call("token", grant, "Basic !!!", 400)
    credentials = dict(client_id=flow.fixture.client, client_secret=flow.env["FC_SOCIAL_SECRET"])
    call("token", grant | credentials, flow.basic, 400)
    if auth_mode == "post":
        grant.update(credentials)
    header = flow.basic if auth_mode == "basic" else None
    result = json.loads(call("token", grant, header))
    call("token", grant, header, 400)
    token = dict(token=result["access_token"])
    for route in ("inspect", "me"):
        call(route, token, status=400)
        call(route + "?token=unexpected", token, flow.basic, 400)
    if flow.name == "google":
        assert result["id_token"] and json.loads(call("certs"))["keys"]
        call("inspect", token, flow.basic, 400)
    else:
        call("certs", status=400)
        data = json.loads(call("inspect", token, flow.basic))["data"]
        assert data["is_valid"] and data["app_id"] == flow.fixture.client
        assert json.loads(call("me", token, flow.basic)) == {"id": data["user_id"]}
    assert capsys.readouterr() == ("", "")


def test_reject_wrong_binding_and_stale_forms(flow, monkeypatch):
    for update in (dict(client_id="other"), dict(redirect_uri="https://other.invalid")):
        flow.call("authorize?" + urlencode(flow.auth | update), status=400)
    flow.call("authorize?" + urlencode(flow.auth) + "&state=other", status=400)
    form = login(flow)
    flow.call("authorize", form | {"password": "wrong"}, status=400)
    flow.call("authorize", form, status=400)
    form = login(flow)
    monkeypatch.setattr(transport, "time", SimpleNamespace(monotonic=lambda: float("inf")))
    flow.call("authorize", form, status=400)


def test_environment_guards(flow):
    for key in flow.env:
        with pytest.raises((KeyError, ValueError)):
            transport.Fixture({k: v for k, v in flow.env.items() if k != key}, flow.module)
