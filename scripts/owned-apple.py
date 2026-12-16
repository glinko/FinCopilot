"""P2-46 offline Apple-shaped messages. No hosted endpoints or HTTP transport.

S256, short assertion lifetimes and missing repeat email are private fixture
constraints or adverse cases. They do not describe hosted service guarantees.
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
from cryptography.hazmat.primitives.asymmetric import ec, rsa

ISSUER = "https://apple.invalid"
TEAM = "TESTTEAM01"
CLIENT = "owned-apple"
CALLBACK = "https://broker.invalid/realms/fincopilot-dev/broker/owned-apple/endpoint"
CODE_TTL = 60
MAX_PENDING = 64
MAX_ASSERTION_TTL = 300
SUBJECTS = {
    "twin": "0009007199254740991",
    "upstream": "0009007199254740992",
    "minimal": "0009007199254740993",
    "only": "0009007199254740994",
    "relay": "Relay.00A",
    "changed": "0009007199254740992",
    "relay-twin": "relay.00A",
    "wrong-nonce": "negative.nonce",
    "wrong-audience": "negative.aud",
    "wrong-issuer": "negative.iss",
    "expired": "negative.exp",
}
RELAY = "private@relay.owned.invalid"


def _require(condition):
    if not condition:
        raise ValueError("Owned Apple fixture denied request")


def _fields(params, keys):
    _require(type(params) is dict and params.keys() == keys)
    _require(
        all(
            type(v) is str and 1 <= len(v) <= 4096 and v.isascii() and v.isprintable()
            for v in params.values()
        )
    )


def callback_code(method, url, fields, expected_state):
    """Read only the code. The unsigned user object never selects an identity."""
    _require(method == "POST" and url == CALLBACK)
    _require(type(fields) is dict)
    _fields(fields, {"state", "code"} | ({"user"} if "user" in fields else set()))
    _require(
        type(expected_state) is str
        and expected_state.isascii()
        and hmac.compare_digest(expected_state, fields["state"])
    )
    _require(re.fullmatch("[A-Za-z0-9_-]{43}", fields["code"]))
    return fields["code"]


def verify_identity(id_token, jwks, nonce):
    """Use only the owned issuer's public key set and current transaction nonce."""
    _require(type(nonce) is str and nonce and nonce.isascii())
    try:
        header = jwt.get_unverified_header(id_token)
        (key,) = jwks["keys"]
        _require(
            key["kid"] == header["kid"]
            and key["use"] == "sig"
            and key["alg"] == "RS256"
            and key["kty"] == "RSA"
        )
        claims = jwt.decode(
            id_token,
            jwt.PyJWK.from_dict(key).key,
            algorithms=["RS256"],
            issuer=ISSUER,
            audience=CLIENT,
            options={"require": ["iss", "aud", "sub", "nonce", "iat", "exp"], "strict_aud": True},
        )
        actual = claims["nonce"]
        _require(type(actual) is str and actual.isascii() and hmac.compare_digest(actual, nonce))
        subject = claims["sub"]
        _require(type(subject) is str and re.fullmatch("[!-~]{1,255}", subject))
        return ISSUER, TEAM, CLIENT, subject
    except (jwt.PyJWTError, ValueError, TypeError, KeyError):
        raise ValueError("Owned Apple identity denied") from None


class Provider:
    """One synthetic issuer, developer and service. Never hold a client private key."""

    def __init__(self, client_kid, client_public_key):
        self._lock = threading.Lock()
        self._pending = {}
        self._seen = set()
        self._client_ids = set()
        self.rotate_client_key(client_kid, client_public_key)
        self.rotate_issuer_key()

    def rotate_client_key(self, kid, public_key):
        _require(type(kid) is str and re.fullmatch("[A-Za-z0-9_-]{1,64}", kid))
        _require(
            isinstance(public_key, ec.EllipticCurvePublicKey)
            and isinstance(public_key.curve, ec.SECP256R1)
        )
        with self._lock:
            _require(kid not in self._client_ids)
            self._client_ids.add(kid)
            self._client = (kid, public_key)

    def rotate_issuer_key(self):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        with self._lock:
            self._issuer = (secrets.token_hex(16), key)

    def jwks(self):
        with self._lock:
            kid, key = self._issuer
        public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        return {
            "keys": [
                {
                    "kty": "RSA",
                    "n": public["n"],
                    "e": public["e"],
                    "kid": kid,
                    "use": "sig",
                    "alg": "RS256",
                }
            ]
        }

    def _purge(self, now):
        for index, (deadline, *_) in tuple(self._pending.items()):
            if now >= deadline:
                del self._pending[index]

    def authorize(self, params: dict[str, str], actor: str) -> dict[str, str]:
        _fields(
            params,
            {
                "client_id",
                "redirect_uri",
                "response_type",
                "response_mode",
                "scope",
                "state",
                "nonce",
                "code_challenge",
                "code_challenge_method",
            },
        )
        _require(params["client_id"] == CLIENT and params["redirect_uri"] == CALLBACK)
        _require(params["response_type"] == "code" and params["response_mode"] == "form_post")
        _require(sorted(params["scope"].split(" ")) == ["email", "name"])
        _require(
            params["code_challenge_method"] == "S256"
            and re.fullmatch("[A-Za-z0-9_-]{43}", params["code_challenge"])
        )
        _require(type(actor) is str and (actor == "cancel" or actor in SUBJECTS))
        if actor == "cancel":
            return {"state": params["state"], "error": "user_cancelled_authorize"}
        subject = SUBJECTS[actor]
        with self._lock:
            now = time.monotonic()
            self._purge(now)
            _require(len(self._pending) < MAX_PENDING)
            code = secrets.token_urlsafe(32)
            index = hashlib.sha256(code.encode()).digest()
            _require(index not in self._pending)
            response = {"state": params["state"], "code": code}
            first = subject not in self._seen
            self._seen.add(subject)
            email = None
            if actor == "changed":
                email = "changed@relay.owned.invalid"
            elif actor in ("upstream", "relay", "relay-twin") and first:
                email = RELAY
            elif actor == "twin":
                email = "same@owned.invalid"
            if first and email:
                response["user"] = json.dumps(
                    {"name": {"firstName": "Synthetic", "lastName": "Example"}, "email": email}
                )
            self._pending[index] = (
                now + CODE_TTL,
                actor,
                params["nonce"],
                params["code_challenge"],
                email,
            )
            return response

    def _authenticate(self, assertion):
        kid, key = self._client
        try:
            _require(jwt.get_unverified_header(assertion)["kid"] == kid)
            claims = jwt.decode(
                assertion,
                key,
                algorithms=["ES256"],
                issuer=TEAM,
                audience=ISSUER,
                options={"require": ["iss", "aud", "sub", "iat", "exp"], "strict_aud": True},
            )
            _require(
                claims["sub"] == CLIENT
                and type(claims["iat"]) is int
                and type(claims["exp"]) is int
            )
            _require(0 < claims["exp"] - claims["iat"] <= MAX_ASSERTION_TTL)
        except (jwt.PyJWTError, TypeError, ValueError, KeyError):
            raise ValueError("Owned Apple client denied") from None

    def token(self, params: dict[str, str]) -> dict:
        _fields(
            params,
            {"client_id", "client_secret", "grant_type", "code", "redirect_uri", "code_verifier"},
        )
        _require(params["client_id"] == CLIENT and params["redirect_uri"] == CALLBACK)
        _require(
            params["grant_type"] == "authorization_code"
            and re.fullmatch("[A-Za-z0-9_-]{43}", params["code"])
        )
        with self._lock:
            self._authenticate(params["client_secret"])
            self._purge(time.monotonic())
            grant = self._pending.pop(hashlib.sha256(params["code"].encode()).digest(), None)
            _require(grant is not None)
            _, actor, nonce, challenge, email = grant
            kid, key = self._issuer
        verifier = params["code_verifier"]
        _require(re.fullmatch("[A-Za-z0-9._~-]{43,128}", verifier))
        digest = hashlib.sha256(verifier.encode()).digest()
        _require(
            hmac.compare_digest(base64.urlsafe_b64encode(digest).rstrip(b"="), challenge.encode())
        )
        issued = int(time.time()) - (600 if actor == "expired" else 0)
        claims = {
            "iss": ISSUER if actor != "wrong-issuer" else "https://wrong.invalid",
            "aud": CLIENT if actor != "wrong-audience" else "other-client",
            "sub": SUBJECTS[actor],
            "nonce": nonce if actor != "wrong-nonce" else secrets.token_hex(32),
            "iat": issued,
            "exp": issued + 120,
        }
        if email:
            claims.update(
                email=email,
                email_verified="true",
                is_private_email="false" if actor == "twin" else "true",
            )
        return {
            "id_token": jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid}),
            "access_token": secrets.token_urlsafe(32),
            "expires_in": 120,
            "token_type": "Bearer",
        }
