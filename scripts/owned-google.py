"""Private Google-shaped OIDC responses for a single synthetic P2-45 run.

The private HTTP parent validates actor, client authentication and duplicate
parameters. Never configure this fixture as a real identity provider.
"""

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

CLIENT = "owned-google"
ISSUER = "http://localhost:18080/owned-google"
CALLBACK = "http://localhost:18080/realms/fincopilot-dev/broker/owned-google/endpoint"
SUBJECTS = {
    name: "000900719925474099" + str(index)
    for index, name in enumerate(
        (
            "twin",
            "upstream",
            "minimal",
            "only",
            "wrong-nonce",
            "wrong-audience",
            "wrong-issuer",
            "expired",
            "hd",
        ),
        start=1,
    )
}
CODE_TTL = 60
MAX_PENDING = 64


def _require(condition):
    if not condition:
        raise ValueError("Owned Google fixture denied request")


def _validate(params, allowed):
    _require(type(params) is dict and params.keys() <= allowed)
    _require(
        all(
            type(value) is str and re.fullmatch("[ -~]{1,2048}", value) for value in params.values()
        )
    )


def _challenge(verifier):
    return (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest())
        .decode("ascii")
        .rstrip("=")
    )


class Provider:
    """No remote calls, refresh tokens, userinfo service or durable credentials."""

    def __init__(self, secret: str):
        _require(type(secret) is str and re.fullmatch("[0-9a-f]{64}", secret))
        self._index_key = hmac.digest(bytes.fromhex(secret), secrets.token_bytes(32), "sha256")
        self._key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self._kid = secrets.token_hex(16)
        self._pending = {}
        self._lock = threading.Lock()

    def jwks(self) -> dict:
        public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self._key.public_key()))
        return {
            "keys": [
                {
                    "kty": "RSA",
                    "e": public["e"],
                    "n": public["n"],
                    "kid": self._kid,
                    "alg": "RS256",
                    "use": "sig",
                }
            ]
        }

    def _index(self, code):
        return hmac.digest(self._index_key, code.encode("ascii"), "sha256")

    def _purge(self, now):
        for key, (deadline, *_) in tuple(self._pending.items()):
            if now >= deadline:
                del self._pending[key]

    def authorize(self, params: dict[str, str], actor: str) -> dict[str, str]:
        _validate(
            params,
            {
                "client_id",
                "response_type",
                "redirect_uri",
                "scope",
                "prompt",
                "state",
                "nonce",
                "code_challenge",
                "code_challenge_method",
            },
        )
        _require(type(actor) is str and (actor == "cancel" or actor in SUBJECTS))
        _require(params.get("client_id") == CLIENT and params.get("redirect_uri") == CALLBACK)
        _require(params.get("response_type") == "code" and params.get("prompt") == "login")
        _require(sorted(params.get("scope", "").split()) == ["email", "openid"])
        _require(params.get("state") and params.get("nonce"))
        _require(
            params.get("code_challenge_method") == "S256"
            and re.fullmatch("[A-Za-z0-9_-]{43}", params.get("code_challenge", ""))
        )
        if actor == "cancel":
            return {"error": "access_denied", "state": params["state"]}
        with self._lock:
            now = time.monotonic()
            self._purge(now)
            _require(len(self._pending) < MAX_PENDING)
            code = secrets.token_urlsafe(32)
            key = self._index(code)
            _require(key not in self._pending)
            self._pending[key] = (now + CODE_TTL, actor, params["nonce"], params["code_challenge"])
        return {"code": code, "state": params["state"]}

    def token(self, params: dict[str, str]) -> dict:
        _validate(params, {"client_id", "grant_type", "redirect_uri", "code", "code_verifier"})
        _require(
            params.get("client_id", CLIENT) == CLIENT and params.get("redirect_uri") == CALLBACK
        )
        _require(
            params.get("grant_type") == "authorization_code"
            and re.fullmatch("[A-Za-z0-9_-]{43}", params.get("code", ""))
        )
        with self._lock:
            self._purge(time.monotonic())
            grant = self._pending.pop(self._index(params["code"]), None)
        _require(grant is not None)
        _, actor, nonce, challenge = grant
        verifier = params.get("code_verifier", "")
        _require(
            re.fullmatch("[A-Za-z0-9._~-]{43,128}", verifier)
            and hmac.compare_digest(challenge, _challenge(verifier))
        )
        issued = int(time.time()) - (600 if actor == "expired" else 0)
        claims = {
            "iss": ISSUER if actor != "wrong-issuer" else "https://wrong.invalid",
            "sub": SUBJECTS[actor],
            "aud": CLIENT if actor != "wrong-audience" else "other-client",
            "nonce": nonce if actor != "wrong-nonce" else secrets.token_hex(32),
            "iat": issued,
            "exp": issued + 120,
        }
        if actor == "twin":
            claims.update(email="same@owned.invalid", email_verified=True)
        if actor == "hd":
            claims.update(hd="owned.invalid", email="same@owned.invalid", email_verified=False)
        return {
            "id_token": jwt.encode(
                claims, self._key, algorithm="RS256", headers={"kid": self._kid}
            ),
            "token_type": "Bearer",
            "expires_in": 120,
            "access_token": secrets.token_urlsafe(32),
            "scope": "openid email",
        }
