"""In-memory P2-47 OAuth fixture. The private carrier authenticates actors and clients."""

import base64
import hashlib
import hmac
import re
import secrets
import threading
import time

CLIENT_ID = "owned-facebook"
CALLBACK = "http://localhost:18080/realms/fincopilot-dev/broker/owned-facebook/endpoint"
ACTORS = (
    "twin",
    "upstream",
    "minimal",
    "only",
    "cancel",
    "wrong-app",
    "mismatch",
    "expired",
    "revoked",
    "partial",
)
SUBJECTS = {name: "000900719925474099" + str(i) for i, name in enumerate(ACTORS, 1)}
CODE_TTL = 60
TOKEN_TTL = 180
LIMIT = 64


def require(ok):
    if not ok:
        raise ValueError("Private Facebook fixture request denied")


def validate(params, keys):
    require(type(params) is dict and set(params) <= keys)
    for value in params.values():
        require(
            type(value) is str
            and 1 <= len(value) <= 4096
            and value.isascii()
            and value.isprintable()
        )


class Provider:
    def __init__(self, secret: str):
        require(
            type(secret) is str
            and 32 <= len(secret) <= 128
            and secret.isascii()
            and secret.isprintable()
        )
        self._key = secret.encode("ascii")
        self._codes = {}
        self._tokens = {}
        self._lock = threading.Lock()

    def _digest(self, value):
        require(type(value) is str and re.fullmatch("[a-zA-Z0-9_-]{43}", value))
        return hmac.digest(self._key, value.encode("ascii"), "sha256")

    def _purge(self):
        now = time.monotonic()
        for table in (self._codes, self._tokens):
            for key in [k for k, v in table.items() if v[0] <= now]:
                del table[key]

    def authorize(self, params: dict[str, str], actor: str) -> dict[str, str]:
        validate(
            params,
            {
                "client_id",
                "redirect_uri",
                "scope",
                "response_type",
                "state",
                "code_challenge",
                "code_challenge_method",
            },
        )
        require(type(actor) is str and actor in SUBJECTS)
        require(params.get("client_id") == CLIENT_ID and params.get("redirect_uri") == CALLBACK)
        require(
            params.get("scope") == "email"
            and params.get("response_type") == "code"
            and "state" in params
        )
        challenge = params.get("code_challenge")
        if challenge is not None or "code_challenge_method" in params:
            require(
                params.get("code_challenge_method") == "S256"
                and challenge
                and re.fullmatch("[a-zA-Z0-9_-]{43}", challenge)
            )
        if actor == "cancel":
            return {"error": "access_denied", "state": params["state"]}
        with self._lock:
            self._purge()
            require(len(self._codes) < LIMIT)
            code = secrets.token_urlsafe(32)
            self._codes[self._digest(code)] = (time.monotonic() + CODE_TTL, actor, challenge)
        return {"code": code, "state": params["state"]}

    def token(self, params: dict[str, str]) -> dict:
        validate(
            params,
            {"client_id", "client_secret", "code", "redirect_uri", "grant_type", "code_verifier"},
        )
        require(params.get("client_id", CLIENT_ID) == CLIENT_ID)
        if "client_secret" in params:
            require(hmac.compare_digest(self._key, params["client_secret"].encode("ascii")))
        require(
            params.get("grant_type") == "authorization_code"
            and params.get("redirect_uri") == CALLBACK
        )
        with self._lock:
            self._purge()
            item = self._codes.pop(self._digest(params.get("code")), None)
            require(item is not None)
            _, actor, challenge = item
            if challenge is not None:
                verifier = params.get("code_verifier", "")
                require(re.fullmatch(r"[A-Za-z0-9._~-]{43,128}", verifier))
                digest = hashlib.sha256(verifier.encode("ascii")).digest()
                require(
                    hmac.compare_digest(
                        base64.urlsafe_b64encode(digest).rstrip(b"="), challenge.encode("ascii")
                    )
                )
            else:
                require("code_verifier" not in params)
            require(len(self._tokens) < LIMIT)
            token = secrets.token_urlsafe(32)
            # Keep expired/revoked negative responses observable for a short test window.
            self._tokens[self._digest(token)] = (
                time.monotonic() + TOKEN_TTL,
                actor,
                int(time.time()) + TOKEN_TTL,
            )
        return {"access_token": token, "token_type": "bearer", "expires_in": TOKEN_TTL}

    def inspect(self, token: str) -> dict:
        with self._lock:
            self._purge()
            item = self._tokens.get(self._digest(token))
            if item is None:
                return {"data": {"is_valid": False}}
            _, actor, expires = item
            return {
                "data": {
                    "app_id": "different-app" if actor == "wrong-app" else CLIENT_ID,
                    "type": "USER",
                    "is_valid": actor not in {"expired", "revoked"} and expires > time.time(),
                    "user_id": SUBJECTS[actor],
                    "expires_at": expires - TOKEN_TTL - 1 if actor == "expired" else expires,
                    "scopes": ["public_profile"]
                    if actor == "partial"
                    else ["public_profile", "email"],
                }
            }

    def profile(self, token: str) -> dict:
        with self._lock:
            self._purge()
            item = self._tokens.get(self._digest(token))
            require(item is not None)
            _, actor, expires = item
            require(actor not in {"expired", "revoked"} and expires > time.time())
            profile = {"id": SUBJECTS["minimal" if actor == "mismatch" else actor]}
            if actor == "twin":
                profile["email"] = "same@owned.invalid"
            return profile

    def revoke(self, token: str) -> None:
        with self._lock:
            self._tokens.pop(self._digest(token), None)
