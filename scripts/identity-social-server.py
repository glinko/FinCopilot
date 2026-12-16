"""Single-run synthetic OAuth transport on a private container network only."""

import base64
import hmac
import html
import json
import os
import re
import secrets
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlencode

FORM = """<!doctype html><html lang="en"><title>Owned test provider</title>
<h1>Synthetic sign-in</h1><p>Use only the generated test credentials.</p>
<form id="kc-form-login" action="{action}" method="post" autocomplete="off">
<input type="hidden" name="handle" value="{handle}">
<label>Username <input id="username" name="username" required></label>
<label>Password <input id="password" name="password" type="password" required></label>
<button id="kc-login" type="submit">Sign in</button></form></html>"""


def require(condition):
    if not condition:
        raise ValueError("Denied synthetic request")


def fields(body):
    pairs = parse_qsl(
        body, keep_blank_values=True, strict_parsing=True, max_num_fields=16, errors="strict"
    )
    result = dict(pairs)
    require(
        len(result) == len(pairs)
        and all(v.isascii() and v.isprintable() and v for v in result.values())
    )
    return result


def apple_cookie_name(state):
    require(re.fullmatch("[A-Za-z0-9_-]{43}", state))
    return "__Host-apple-" + state


def browser_cookie(headers, name):
    lines = headers.get_all("Cookie", [])
    require(len(lines) == 1 and lines[0].isascii())
    # Cookie parsers that keep only the last value hide duplicate names.
    values = {}
    for item in lines[0].split(";"):
        key, sep, value = item.strip().partition("=")
        require(sep and key and key.strip() == key and key not in values)
        values[key] = value
    return values[name]


class AppleBridge:
    """One private issuer, one registered public key and short-lived single-use hops."""

    def __init__(self, module, native_callback):
        require(
            module.CLIENT == "owned-apple"
            and module.ISSUER == "https://apple.invalid"
            and module.CALLBACK
            == "https://broker.invalid/realms/fincopilot-dev/broker/owned-apple/endpoint"
        )
        self.module = module
        self.native_callback = native_callback
        self.registration = None
        self.provider = None
        self.pending = {}

    def register(self, form):
        from cryptography.exceptions import UnsupportedAlgorithm
        from cryptography.hazmat.primitives import serialization

        require(form.keys() == {"kid", "public_key"})
        der = base64.b64decode(form["public_key"], validate=True)
        fingerprint = (form["kid"], der)
        if self.registration is not None:
            require(self.registration == fingerprint)
            return {}
        try:
            key = serialization.load_der_public_key(der)
        except UnsupportedAlgorithm:
            raise ValueError("Unsupported test key") from None
        require(
            key.public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            == der
        )
        self.provider = self.module.Provider(form["kid"], key)
        self.registration = fingerprint
        return {}

    def _put(self, step, data, *, key=None, ttl=120):
        now = time.monotonic()
        self.pending = {k: v for k, v in self.pending.items() if v[0] > now}
        require(len(self.pending) < 64)
        handle = key or secrets.token_urlsafe(32)
        require((step, handle) not in self.pending)
        self.pending[step, handle] = (now + ttl, data)
        return handle

    def _take(self, step, handle):
        value = self.pending.pop((step, handle), None)
        require(value and value[0] > time.monotonic())
        return value[1]

    def authorize(self, params):
        require(self.provider is not None)
        require(
            params.keys()
            == {
                "client_id",
                "redirect_uri",
                "scope",
                "response_type",
                "nonce",
                "state",
                "prompt",
                "code_challenge",
                "code_challenge_method",
            }
        )
        require(
            params["client_id"] == self.module.CLIENT
            and params["redirect_uri"] == self.native_callback
        )
        require(
            sorted(params["scope"].split(" ")) == ["email", "openid"]
            and params["prompt"] == "login"
        )
        upstream = {
            k: params[k]
            for k in (
                "client_id",
                "response_type",
                "nonce",
                "code_challenge",
                "code_challenge_method",
            )
        }
        upstream.update(
            response_mode="form_post",
            redirect_uri=self.module.CALLBACK,
            scope="name email",
            state=secrets.token_urlsafe(32),
        )
        self.provider.authorize(upstream, "cancel")
        handle = self._put("start", (params["state"], upstream))
        return "https://broker.invalid/start?handle=" + handle

    def start(self, params):
        require(params.keys() == {"handle"})
        state, upstream = self._take("start", params["handle"])
        browser = secrets.token_urlsafe(32)
        name = apple_cookie_name(upstream["state"])
        self._put("form", (state, upstream, browser), key=upstream["state"])
        return self.module.ISSUER + "/authorize?" + urlencode(upstream), (name, browser)

    def form(self, params):
        item = self._take("form", params["state"])
        require(params == item[1])
        return FORM.format(action="/authorize", handle=self._put("login", item))

    def submit(self, form, authenticate):
        state, upstream, browser = self._take("login", form["handle"])
        result = self.provider.authorize(upstream, authenticate(form))
        self._put(
            "return",
            (state, browser, result.get("code")),
            key=upstream["state"],
            ttl=self.module.CODE_TTL,
        )
        inputs = "".join(
            f'<input type="hidden" name="{k}" value="{html.escape(v, quote=True)}">'
            for k, v in result.items()
        )
        return f"""<!doctype html><html lang="en"><title>Owned test response</title>
<form id="apple-post" method="post" action="{self.module.CALLBACK}">
{inputs}<button id="apple-return" type="submit">Return to test broker</button></form></html>"""

    def returned(self, form, headers):
        require(headers.get_all("Origin") == [self.module.ISSUER])
        require(headers.get_all("Sec-Fetch-Site") == ["cross-site"])
        name = apple_cookie_name(form["state"])
        pending = self.pending.get(("return", form["state"]))
        require(pending and pending[0] > time.monotonic())
        state, browser, original = pending[1]
        require(hmac.compare_digest(browser_cookie(headers, name), browser))
        if original is None:
            require(form == {"state": form["state"], "error": "user_cancelled_authorize"})
        else:
            code = self.module.callback_code("POST", self.module.CALLBACK, form, form["state"])
            require(hmac.compare_digest(code, original))
        # HTTPServer serializes requests. Only an authenticated callback consumes the handle.
        self._take("return", form["state"])
        result = {"state": state}
        if original is None:
            result["error"] = "access_denied"
        else:
            result["code"] = self._put("exchange", original, ttl=self.module.CODE_TTL)
        return self.native_callback + "?" + urlencode(result), (name, "")

    def token(self, form):
        require(self.provider is not None)
        require(form.get("client_id", self.module.CLIENT) == self.module.CLIENT)
        require(form.get("redirect_uri") == self.native_callback)
        original = self._take("exchange", form["code"])
        params = dict(
            form, client_id=self.module.CLIENT, redirect_uri=self.module.CALLBACK, code=original
        )
        params["client_secret"] = params.pop("apple_assertion")
        return self.provider.token(params)


class Fixture:
    """The single-threaded HTTPServer serializes pending form creation and redemption."""

    def __init__(self, env, module):
        require(
            env.get("FINCOPILOT_APP_ENV") == "development"
            and env.get("FINCOPILOT_DATA_MODE") == "synthetic"
        )
        name = env.get("FC_SOCIAL_PROVIDER")
        require(name in ("google", "facebook", "apple"))
        self.client = "owned-" + name
        self.callback = (
            f"http://localhost:18080/realms/fincopilot-dev/broker/{self.client}/endpoint"
        )
        self.apple = AppleBridge(module, self.callback) if name == "apple" else None
        if not self.apple:
            require(module.CALLBACK == self.callback)
        self.secret = env["FC_SOCIAL_SECRET"]
        self.actors = json.loads(env["FC_SOCIAL_ACTORS"])
        require(
            type(self.actors) is dict
            and self.actors
            and self.actors.keys() <= set(module.SUBJECTS) | {"cancel"}
        )
        require(
            all(
                type(value) is str
                and value.isascii()
                and value.isprintable()
                and 12 <= len(value) <= 256
                for value in self.actors.values()
            )
        )
        if self.apple:
            require(len(self.secret) == 64 and all(c in "0123456789abcdef" for c in self.secret))
        self.provider = None if self.apple else module.Provider(self.secret)
        self.pending = {}

    def form(self, params):
        require(
            params.get("client_id") == self.client and params.get("redirect_uri") == self.callback
        )
        # Cancellation validates the provider-specific fields without creating a grant.
        self.provider.authorize(params, "cancel")
        now = time.monotonic()
        self.pending = {k: v for k, v in self.pending.items() if v[0] > now}
        require(len(self.pending) < 64)
        handle = secrets.token_urlsafe(32)
        self.pending[handle] = (now + 120, params)
        return FORM.format(action="/" + self.client + "/authorize", handle=handle)

    def actor(self, form):
        require(form.keys() == {"handle", "username", "password"})
        actor = form["username"]
        require(actor in self.actors and hmac.compare_digest(self.actors[actor], form["password"]))
        return actor

    def submit(self, form):
        item = self.pending.pop(form["handle"], None)
        require(item and item[0] > time.monotonic())
        actor = self.actor(form)
        return self.callback + "?" + urlencode(self.provider.authorize(item[1], actor))

    def backchannel(self, path, headers, form):
        if self.apple:
            require(headers and path in ("register", "token"))
        if headers:
            require(len(headers) == 1 and "client_secret" not in form)
            scheme, _, encoded = headers[0].partition(" ")
            require(scheme.lower() == "basic")
            require(
                hmac.compare_digest(
                    base64.b64decode(encoded, validate=True),
                    f"{self.client}:{self.secret}".encode("ascii"),
                )
            )
        else:
            require(
                path == "token"
                and form.get("client_id") == self.client
                and hmac.compare_digest(form.pop("client_secret", ""), self.secret)
            )
        if self.apple:
            if path == "register":
                return self.apple.register(form)
            return self.apple.token(form)
        if path == "token":
            return self.provider.token(form)
        require(
            self.client == "owned-facebook"
            and form.keys() == {"token"}
            and path in ("inspect", "me")
        )
        if path == "inspect":
            return self.provider.inspect(form["token"])
        return self.provider.profile(form["token"])


class PrivateServer(HTTPServer):
    def __init__(self, address, fixture):
        self.fixture = fixture
        super().__init__(address, Handler)

    def handle_error(self, request, client_address):
        # Never print request content or exception details.
        pass


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def send_error(self, code, message=None, explain=None):
        self.reply(code)

    def reply(
        self,
        status,
        body=b"",
        mime="application/json",
        location=None,
        *,
        cookie=None,
        apple_post=False,
    ):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "origin" if apple_post else "no-referrer")
        if cookie is not None:
            name, value = cookie
            self.send_header(
                "Set-Cookie",
                f"{name}={value}; Path=/; HttpOnly; Secure; SameSite=None; Max-Age={120 if value else 0}",
            )
        targets = (
            "https://broker.invalid http://localhost:18080 http://localhost:13000"
            if apple_post
            else "'self' http://localhost:13000/api/auth/callback"
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; frame-ancestors 'none'; form-action " + targets,
        )
        if location:
            self.send_header("Location", location)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def dispatch(self):
        fixture = self.server.fixture
        prefix = "/" + fixture.client + "/"
        require(self.path.startswith(prefix) and "Transfer-Encoding" not in self.headers)
        path, sep, query = self.path[len(prefix) :].partition("?")
        headers = self.headers.get_all("Authorization", [])
        apple = fixture.apple
        if self.command == "GET":
            require(not headers)
            if apple:
                if path == "authorize":
                    return self.reply(303, location=apple.authorize(fields(query)))
                if path == "start":
                    target, browser = apple.start(fields(query))
                    return self.reply(303, location=target, cookie=browser)
                if path == "form":
                    return self.reply(
                        200, apple.form(fields(query)).encode(), "text/html; charset=utf-8"
                    )
                require(not sep and path == "certs" and apple.provider is not None)
                return self.reply(200, json.dumps(apple.provider.jwks()).encode())
            if path == "authorize":
                return self.reply(
                    200, fixture.form(fields(query)).encode(), "text/html; charset=utf-8"
                )
            require(not sep and path == "certs" and fixture.client == "owned-google")
            result = fixture.provider.jwks()
        else:
            require(
                not sep
                and len(self.headers.get_all("Content-Type", [])) == 1
                and len(self.headers.get_all("Content-Length", [])) == 1
                and self.headers.get_content_type() == "application/x-www-form-urlencoded"
            )
            length = int(self.headers["Content-Length"])
            require(0 < length <= 16384)
            raw = self.rfile.read(length)
            require(len(raw) == length)
            form = fields(raw.decode("ascii"))
            if apple and path in ("form", "return"):
                require(not headers)
                if path == "form":
                    return self.reply(
                        200,
                        apple.submit(form, fixture.actor).encode(),
                        "text/html; charset=utf-8",
                        apple_post=True,
                    )
                target, cookie = apple.returned(form, self.headers)
                return self.reply(303, location=target, cookie=cookie)
            if path == "authorize":
                require(not headers and not apple)
                return self.reply(303, location=fixture.submit(form))
            result = fixture.backchannel(path, headers, form)
        self.reply(200, json.dumps(result).encode())

    def do_GET(self):
        try:
            self.dispatch()
        except (ValueError, KeyError):
            self.reply(400, b'{"error":"invalid_request"}')

    do_POST = do_GET


if __name__ == "__main__":
    import provider

    with PrivateServer(("", 8888), Fixture(os.environ, provider)) as server:
        server.serve_forever()
