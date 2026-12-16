"""Single-run synthetic OAuth transport on a private container network only."""

import base64
import hmac
import json
import os
import secrets
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qsl, urlencode

FORM = """<!doctype html><html lang="en"><title>Owned test provider</title>
<h1>Synthetic sign-in</h1><p>Use only the generated test credentials.</p>
<form id="kc-form-login" action="/{client}/authorize" method="post" autocomplete="off">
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


class Fixture:
    """The single-threaded HTTPServer serializes pending form creation and redemption."""

    def __init__(self, env, module):
        require(
            env.get("FINCOPILOT_APP_ENV") == "development"
            and env.get("FINCOPILOT_DATA_MODE") == "synthetic"
        )
        name = env.get("FC_SOCIAL_PROVIDER")
        require(name in ("google", "facebook"))
        self.client = "owned-" + name
        self.callback = (
            f"http://localhost:18080/realms/fincopilot-dev/broker/{self.client}/endpoint"
        )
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
        self.provider = module.Provider(self.secret)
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
        return FORM.format(client=self.client, handle=handle)

    def submit(self, form):
        require(form.keys() == {"handle", "username", "password"})
        item = self.pending.pop(form["handle"], None)
        require(item and item[0] > time.monotonic())
        actor = form["username"]
        require(actor in self.actors and hmac.compare_digest(self.actors[actor], form["password"]))
        return self.callback + "?" + urlencode(self.provider.authorize(item[1], actor))

    def backchannel(self, path, headers, form):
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

    def reply(self, status, body=b"", mime="application/json", location=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; frame-ancestors 'none'; form-action 'self' http://localhost:13000/api/auth/callback",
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
        if self.command == "GET":
            require(not headers)
            if path == "authorize":
                return self.reply(
                    200, fixture.form(fields(query)).encode(), "text/html; charset=utf-8"
                )
            require(not sep and path == "certs" and fixture.client == "owned-google")
            result = fixture.provider.jwks()
        else:
            require(
                not sep
                and len(self.headers.get_all("Content-Length", [])) == 1
                and self.headers.get_content_type() == "application/x-www-form-urlencoded"
            )
            length = int(self.headers["Content-Length"])
            require(0 < length <= 16384)
            raw = self.rfile.read(length)
            require(len(raw) == length)
            form = fields(raw.decode("ascii"))
            if path == "authorize":
                require(not headers)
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
