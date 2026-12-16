"""Fixed-provider OIDC transport and bounded, fail-closed JWT key validation."""

import asyncio
import base64
import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass
from typing import Any

import httpx2 as httpx
import jwt
from authlib.integrations.httpx_client import AsyncOAuth2Client  # type: ignore[import-untyped]

from fincopilot_api.settings import Settings
from fincopilot_api.telemetry.events import emit_current

CLIENT_ID = "fincopilot-bff"
API_AUDIENCE = "fincopilot-api"
INTERNAL_ISSUER = "http://keycloak:8080/realms/fincopilot-dev"
MAX_ACCESS_SECONDS = 300


class AuthenticationFailure(Exception):
    """No raw token, claim or provider exception is ever carried to a response."""


class ProviderUnavailable(Exception):
    pass


@dataclass(frozen=True)
class AccessIdentity:
    issuer: str
    subject: str
    email: str | None
    expires_at: int
    token_id: str


class OIDC:
    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self.settings = settings
        self.http = httpx.AsyncClient(
            timeout=2.0,
            trust_env=False,
            follow_redirects=False,
            transport=transport,
            limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
        )
        self.keys: dict[str, jwt.PyJWK] = {}
        self.expires = 0.0
        self.last_refresh = float("-inf")
        self.lock = asyncio.Lock()

    async def close(self) -> None:
        await self.http.aclose()

    async def json_document(self, url: str) -> dict[str, Any]:
        try:
            async with self.http.stream("GET", url) as response:
                if response.status_code != 200:
                    raise ProviderUnavailable
                content = bytearray()
                async for chunk in response.aiter_bytes():
                    content.extend(chunk)
                    if len(content) > 65536:
                        raise ProviderUnavailable
            import json

            value = json.loads(content)
            if not isinstance(value, dict):
                raise ProviderUnavailable
            return value
        except Exception:
            raise ProviderUnavailable from None

    async def refresh(self) -> None:
        metadata = await self.json_document(
            self.settings.internal_issuer + "/.well-known/openid-configuration"
        )
        issuer = self.settings.oidc_issuer
        expected = {
            "issuer": issuer,
            "authorization_endpoint": issuer + "/protocol/openid-connect/auth",
            "token_endpoint": issuer + "/protocol/openid-connect/token",
            "jwks_uri": issuer + "/protocol/openid-connect/certs",
            "end_session_endpoint": issuer + "/protocol/openid-connect/logout",
        }
        if any(metadata.get(key) != value for key, value in expected.items()):
            raise ProviderUnavailable
        document = await self.json_document(
            self.settings.internal_issuer + "/protocol/openid-connect/certs"
        )
        raw = document.get("keys")
        if not isinstance(raw, list) or len(raw) > 20:
            raise ProviderUnavailable
        keys: dict[str, jwt.PyJWK] = {}
        try:
            for item in raw:
                if not isinstance(item, dict):
                    raise ProviderUnavailable
                if (
                    item.get("use", "sig") != "sig"
                    or item.get("kty") != "RSA"
                    or item.get("alg", "RS256") != "RS256"
                ):
                    continue
                kid = item.get("kid")
                if not isinstance(kid, str) or not 1 <= len(kid) <= 128 or kid in keys:
                    raise ProviderUnavailable
                if not isinstance(item.get("n"), str) or not 256 <= len(item["n"]) <= 1024:
                    raise ProviderUnavailable
                key = jwt.PyJWK.from_dict(item, algorithm="RS256")
                if key.key.key_size < 2048:
                    raise ProviderUnavailable
                keys[kid] = key
        except Exception:
            raise ProviderUnavailable from None
        if not keys:
            raise ProviderUnavailable
        self.keys = keys
        self.expires = time.monotonic() + 300

    async def key(self, kid: str) -> jwt.PyJWK:
        now = time.monotonic()
        if now < self.expires and kid in self.keys:
            return self.keys[kid]
        async with self.lock:
            now = time.monotonic()
            if now < self.expires and kid in self.keys:
                return self.keys[kid]
            if now - self.last_refresh < 30:
                if now >= self.expires:
                    raise ProviderUnavailable
                raise AuthenticationFailure
            self.last_refresh = now
            await self.refresh()
            if kid not in self.keys:
                raise AuthenticationFailure
            return self.keys[kid]

    async def available(self) -> bool:
        if time.monotonic() < self.expires and self.keys:
            return True
        async with self.lock:
            if time.monotonic() < self.expires and self.keys:
                return True
            if time.monotonic() - self.last_refresh < 30:
                raise ProviderUnavailable
            self.last_refresh = time.monotonic()
            await self.refresh()
            return True

    async def decode(self, token: str, audience: str) -> dict[str, Any]:
        if (
            not isinstance(token, str)
            or len(token) > 8192
            or not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token)
        ):
            raise AuthenticationFailure
        try:
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            if header.get("alg") != "RS256" or not isinstance(kid, str) or not 1 <= len(kid) <= 128:
                raise AuthenticationFailure
        except Exception:
            raise AuthenticationFailure from None
        key = await self.key(kid)
        try:
            claims = jwt.decode(
                token,
                key.key,
                algorithms=["RS256"],
                audience=audience,
                issuer=self.settings.oidc_issuer,
                leeway=15,
                options={"require": ["iss", "sub", "aud", "exp", "iat"]},
            )
            if (
                not isinstance(claims["sub"], str)
                or not 1 <= len(claims["sub"]) <= 255
                or type(claims["exp"]) is not int
                or type(claims["iat"]) is not int
                or claims["exp"] <= claims["iat"]
                or claims["exp"] - claims["iat"] > 315
            ):
                raise AuthenticationFailure
            # A run-specific issuer marker, never a local contact or tenant grant.
            if "fc_phone" in claims or (self.settings.sandbox_phone and audience == API_AUDIENCE):
                proof = claims.get("fc_phone")
                if (
                    not self.settings.sandbox_phone
                    or not isinstance(proof, str)
                    or not re.fullmatch(r"[a-f0-9]{32}\.[a-f0-9]{64}", proof)
                    or not hmac.compare_digest(proof[:32], self.settings.instance_id)
                ):
                    raise AuthenticationFailure
            return claims
        except jwt.PyJWTError:
            # No library exception names/text or claim values enter telemetry.
            emit_current("identity", "auth_rejected")
            raise AuthenticationFailure from None
        except Exception:
            emit_current("identity", "auth_rejected")
            raise AuthenticationFailure from None

    async def introspect(self, token: str, claims: dict[str, Any]) -> None:
        """Uncached issuer session check; never replace signed token validation."""
        try:
            async with asyncio.timeout(2.0):
                async with self.http.stream(
                    "POST",
                    self.settings.internal_issuer + "/protocol/openid-connect/token/introspect",
                    auth=httpx.BasicAuth(
                        CLIENT_ID, self.settings.oidc_client_secret.get_secret_value()
                    ),
                    data={"token": token, "token_type_hint": "access_token"},
                    headers={"accept": "application/json"},
                ) as response:
                    if (
                        response.status_code != 200
                        or response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                        != "application/json"
                    ):
                        raise ProviderUnavailable
                    content = bytearray()
                    async for chunk in response.aiter_bytes():
                        content.extend(chunk)
                        if len(content) > 16384:
                            raise ProviderUnavailable

            def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
                result: dict[str, Any] = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError
                    result[key] = value
                return result

            def invalid_constant(value: str) -> None:
                raise ValueError

            value = json.loads(content, object_pairs_hook=unique, parse_constant=invalid_constant)
            if not isinstance(value, dict) or type(value.get("active")) is not bool:
                raise ProviderUnavailable
        except Exception:
            raise ProviderUnavailable from None
        if value["active"] is not True:
            raise AuthenticationFailure
        expected = {key: claims.get(key) for key in ("iss", "sub", "jti", "exp", "iat", "aud")}
        if (
            any(
                type(value.get(key)) is not type(item) or value.get(key) != item
                for key, item in expected.items()
            )
            or value.get("client_id") != CLIENT_ID
            or value.get("azp") != CLIENT_ID
            or type(value.get("exp")) is not int
            or value["exp"] <= time.time()
            or CLIENT_ID
            not in (claims["aud"] if isinstance(claims["aud"], list) else [claims["aud"]])
        ):
            raise AuthenticationFailure

    async def access(self, token: str) -> AccessIdentity:
        claims = await self.decode(token, API_AUDIENCE)
        if claims.get("typ") != "Bearer" or claims.get("azp") != CLIENT_ID:
            emit_current("identity", "auth_rejected")
            raise AuthenticationFailure
        token_id = claims.get("jti")
        if not isinstance(token_id, str) or not 1 <= len(token_id) <= 128:
            emit_current("identity", "auth_rejected")
            raise AuthenticationFailure
        if self.settings.sandbox_credential_revocation:
            await self.introspect(token, claims)
        email = (
            claims.get("email")
            if not self.settings.sandbox_phone and claims.get("email_verified") is True
            else None
        )
        if email is not None and (
            not isinstance(email, str) or len(email) > 254 or "@" not in email
        ):
            email = None
        return AccessIdentity(claims["iss"], claims["sub"], email, claims["exp"], token_id)

    async def id_token(
        self,
        token: str,
        nonce: str,
        access_token: str,
        identity: AccessIdentity,
        *,
        authenticated_after: int | None = None,
        require_local_password: bool = False,
    ) -> None:
        claims = await self.decode(token, CLIENT_ID)
        if (
            claims["sub"] != identity.subject
            or not isinstance(claims.get("nonce"), str)
            or not hmac.compare_digest(claims["nonce"], nonce)
        ):
            raise AuthenticationFailure
        if require_local_password:
            # Only the local password action writes this transaction-specific note.
            # An earlier password login in the same issuer session cannot satisfy it.
            proof = claims.get("fc_local_password")
            if (
                not isinstance(proof, str)
                or not proof.isascii()
                or not proof
                or not hmac.compare_digest(proof, nonce)
            ):
                raise AuthenticationFailure
        if ("azp" in claims and claims["azp"] != CLIENT_ID) or (
            isinstance(claims["aud"], list)
            and len(claims["aud"]) > 1
            and claims.get("azp") != CLIENT_ID
        ):
            raise AuthenticationFailure
        if "at_hash" in claims:
            expected = (
                base64.urlsafe_b64encode(hashlib.sha256(access_token.encode()).digest()[:16])
                .decode()
                .rstrip("=")
            )
            if not isinstance(claims["at_hash"], str) or not hmac.compare_digest(
                claims["at_hash"], expected
            ):
                raise AuthenticationFailure
        if authenticated_after is not None:
            # OIDC Core3.1.2.1/3.1.3.7: max_age requires signed auth_time.
            # Synthetic provider and application share a clock; permitted skew0s.
            authenticated = claims.get("auth_time")
            now = int(time.time())
            if (
                type(authenticated_after) is not int
                or type(authenticated) is not int
                or not authenticated_after <= authenticated <= now
                or not 0 <= now - authenticated_after <= 300
            ):
                raise AuthenticationFailure

    async def authorization_url(
        self, state: str, nonce: str, verifier: str, register: bool, *, reauthenticate: bool = False
    ) -> str:
        async with AsyncOAuth2Client(
            client_id=CLIENT_ID,
            redirect_uri=self.settings.app_origin + "/api/auth/callback",
            scope="openid" if self.settings.sandbox_phone else "openid email",
            code_challenge_method="S256",
            trust_env=False,
        ) as client:
            endpoint = (
                self.settings.oidc_issuer
                + "/protocol/openid-connect/"
                + ("registrations" if register else "auth")
            )
            options = {"prompt": "login", "max_age": 0} if reauthenticate else {}
            url, returned_state = client.create_authorization_url(
                endpoint, state=state, nonce=nonce, code_verifier=verifier, **options
            )
        if returned_state != state:
            raise AuthenticationFailure
        return str(url)

    async def exchange(self, code: str, verifier: str) -> dict[str, Any]:
        try:
            async with AsyncOAuth2Client(
                client_id=CLIENT_ID,
                client_secret=self.settings.oidc_client_secret.get_secret_value(),
                redirect_uri=self.settings.app_origin + "/api/auth/callback",
                code_challenge_method="S256",
                token_endpoint_auth_method="client_secret_basic",
                timeout=2.0,
                trust_env=False,
                follow_redirects=False,
            ) as client:
                result = await client.fetch_token(
                    self.settings.internal_issuer + "/protocol/openid-connect/token",
                    grant_type="authorization_code",
                    code=code,
                    code_verifier=verifier,
                )
            if str(result.get("token_type", "")).lower() != "bearer":
                raise AuthenticationFailure
            return dict(result)
        except httpx.HTTPStatusError as error:
            if error.response.status_code >= 500:
                raise ProviderUnavailable from None
            raise AuthenticationFailure from None
        except httpx.RequestError:
            raise ProviderUnavailable from None
        except Exception:
            raise AuthenticationFailure from None
