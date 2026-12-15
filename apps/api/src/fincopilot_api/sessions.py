"""Opaque browser credentials; encrypted bounded server records and local revocation."""

import base64
import hashlib
import hmac
import json
import re
import secrets
import time
from typing import TYPE_CHECKING, Any

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, Request
from redis.asyncio import Redis

from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal, principal_for_identity
from fincopilot_api.oidc import OIDC, AccessIdentity, AuthenticationFailure, ProviderUnavailable
from fincopilot_api.settings import Settings

if TYPE_CHECKING:
    from fincopilot_api.public_brand import AuthBrandBinding

SESSION_COOKIE = "fc_session"
TRANSACTION_COOKIE = "fc_login"
SAFE_RETURNS = frozenset(
    {
        "/today",
        "/understand",
        "/future",
        "/review",
        "/journey",
        "/ask-ai",
        "/accounts",
        "/roadmap/",
        "/settings",
        "/settings/workspace",
        "/settings/privacy",
        "/onboarding",
    }
)


def opaque_value(value: str | None) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[a-f0-9]{64}", value))


class Sessions:
    def __init__(self, settings: Settings, cache: Redis) -> None:
        self.settings = settings
        self.cache = cache
        self.cipher = Fernet(
            base64.urlsafe_b64encode(
                bytes.fromhex(settings.session_encryption_key.get_secret_value())
            )
        )
        self.prefix = "fc:" + settings.instance_id + ":auth:"

    def key(self, kind: str, value: str) -> str:
        return self.prefix + kind + ":" + hashlib.sha256(value.encode()).hexdigest()

    async def put(self, kind: str, value: str, data: dict[str, Any], ttl: int) -> None:
        raw = json.dumps(data, separators=(",", ":")).encode()
        if not 1 <= ttl <= 300 or len(raw) > 16384:
            raise AuthenticationFailure
        await self.cache.set(self.key(kind, value), self.cipher.encrypt(raw), ex=ttl)

    async def get(self, kind: str, value: str, consume: bool = False) -> dict[str, Any] | None:
        if not opaque_value(value):
            return None
        key = self.key(kind, value)
        raw = await self.cache.getdel(key) if consume else await self.cache.get(key)
        if not isinstance(raw, bytes):
            return None
        return self.decode(raw)

    def decode(self, raw: bytes) -> dict[str, Any] | None:
        try:
            if len(raw) > 24000:
                raise AuthenticationFailure
            data = json.loads(self.cipher.decrypt(raw, ttl=300))
            if not isinstance(data, dict):
                raise AuthenticationFailure
            return data
        except (InvalidToken, ValueError, TypeError, AuthenticationFailure):
            return None

    async def replace(self, cookie: str, expected: bytes, data: dict[str, Any]) -> bool:
        """CAS encrypted bytes, retain remaining TTL and never resurrect deletion."""
        raw = json.dumps(data, separators=(",", ":")).encode()
        if len(raw) > 16384:
            raise AuthenticationFailure
        return bool(
            await self.cache.eval(
                "if redis.call('GET',KEYS[1])~=ARGV[1] then return 0 end; "
                "if redis.call('PTTL',KEYS[1])<=0 then return 0 end; "
                "redis.call('SET',KEYS[1],ARGV[2],'XX','KEEPTTL'); return 1",
                1,
                self.key("session", cookie),
                expected,
                self.cipher.encrypt(raw),
            )
        )

    async def begin(
        self, return_to: str, host: str, *, auth_brand: "AuthBrandBinding | None" = None
    ) -> tuple[str, str, str, str]:
        if return_to not in SAFE_RETURNS:
            raise AuthenticationFailure
        # Static Lua provides an atomic expiring limit, with no caller code/input.
        limiter = self.key("login-rate", host)
        count = await self.cache.eval(
            "local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n",
            1,
            limiter,
        )
        if int(count) > 30:
            raise HTTPException(429)
        state, nonce, verifier, browser = (secrets.token_hex(32) for _ in range(4))
        data: dict[str, Any] = {
            "nonce": nonce,
            "verifier": verifier,
            "return_to": return_to,
            "browser_hash": hashlib.sha256(browser.encode()).hexdigest(),
        }
        if auth_brand is not None:
            from fincopilot_api.public_brand import AuthBrandBinding

            data["auth_brand"] = AuthBrandBinding.model_validate(
                auth_brand.model_dump()
            ).model_dump(mode="json")
        if self.settings.sandbox_phone:
            if auth_brand is not None or return_to != "/today":
                raise AuthenticationFailure
            data["phone_intent"] = self.settings.instance_id + ":fincopilot:closed:v1"
        await self.put("login", state, data, 300)
        return state, nonce, verifier, browser

    async def consume(self, state: str, browser: str | None) -> dict[str, Any]:
        if not opaque_value(state) or not opaque_value(browser):
            raise AuthenticationFailure
        data = await self.get("login", state, consume=True)
        if not data or not hmac.compare_digest(
            str(data.get("browser_hash", "")), hashlib.sha256(str(browser).encode()).hexdigest()
        ):
            raise AuthenticationFailure
        if (
            data.get("return_to") not in SAFE_RETURNS
            or not opaque_value(data.get("nonce"))
            or not opaque_value(data.get("verifier"))
        ):
            raise AuthenticationFailure
        if self.settings.sandbox_phone or "phone_intent" in data:
            if (
                not self.settings.sandbox_phone
                or data.get("phone_intent") != self.settings.instance_id + ":fincopilot:closed:v1"
                or data["return_to"] != "/today"
                or "auth_brand" in data
                or "privacy_action" in data
            ):
                raise AuthenticationFailure
        if "auth_brand" in data:
            from fincopilot_api.public_brand import AuthBrandBinding

            try:
                AuthBrandBinding.model_validate(data["auth_brand"])
            except ValueError:
                raise AuthenticationFailure from None
            if "privacy_action" in data:
                raise AuthenticationFailure
        return data

    async def create(
        self, token: str, identity: AccessIdentity, *, auth_brand: "AuthBrandBinding | None" = None
    ) -> tuple[str, int]:
        ttl = min(300, identity.expires_at - int(time.time()))
        if ttl < 1:
            raise AuthenticationFailure
        cookie = secrets.token_hex(32)
        data = {
            "token": token,
            "csrf": secrets.token_hex(32),
            "jti": identity.token_id,
            "expires_at": identity.expires_at,
            "generation": secrets.token_hex(32),
            "active_tenant": None,
        }
        if auth_brand is not None:
            from fincopilot_api.public_brand import AuthBrandBinding

            data["auth_brand"] = AuthBrandBinding.model_validate(
                auth_brand.model_dump()
            ).model_dump(mode="json")
        await self.put("session", cookie, data, ttl)
        return cookie, ttl

    async def revoked(self, token_id: str) -> bool:
        return bool(await self.cache.exists(self.key("revoked", token_id)))

    def check_csrf(self, request: Request, data: dict[str, Any]) -> None:
        values = request.headers.getlist("x-csrf-token")
        if (
            request.headers.get("origin") != self.settings.app_origin
            or len(values) != 1
            or not opaque_value(values[0])
            or not opaque_value(data.get("csrf"))
            or not hmac.compare_digest(values[0], data["csrf"])
        ):
            raise HTTPException(403)
        if request.headers.get("sec-fetch-site") not in {None, "same-origin"}:
            raise HTTPException(403)

    async def logout(self, cookie: str, data: dict[str, Any]) -> None:
        remaining = min(315, max(1, int(data["expires_at"]) - int(time.time()) + 15))
        async with self.cache.pipeline(transaction=True) as pipe:
            pipe.delete(self.key("session", cookie))
            pipe.set(self.key("revoked", str(data["jti"])), "1", ex=remaining)
            await pipe.execute()


async def require_principal(request: Request) -> Principal:
    sessions: Sessions = request.app.state.sessions_store
    oidc: OIDC = request.app.state.oidc
    try:
        authorization = request.headers.getlist("authorization")
        cookie = request.cookies.get(SESSION_COOKIE)
        record: dict[str, Any] | None = None
        if authorization:
            if len(authorization) != 1 or cookie:
                raise AuthenticationFailure
            parts = authorization[0].split(" ")
            if len(parts) != 2 or parts[0].lower() != "bearer":
                raise AuthenticationFailure
            token = parts[1]
        else:
            if not opaque_value(cookie):
                raise AuthenticationFailure
            record = await sessions.get("session", str(cookie))
            if (
                not record
                or type(record.get("expires_at")) is not int
                or record["expires_at"] <= time.time()
                or not opaque_value(record.get("generation"))
                or "active_tenant" not in record
            ):
                raise AuthenticationFailure
            stored_token = record.get("token")
            if not isinstance(stored_token, str):
                raise AuthenticationFailure
            token = stored_token
            if request.method not in {"GET", "HEAD", "OPTIONS"}:
                sessions.check_csrf(request, record)
        identity = await oidc.access(token)
        if await sessions.revoked(identity.token_id):
            raise AuthenticationFailure
        async with session_scope(request.app.state.sessions) as database:
            principal = await principal_for_identity(
                database, identity.issuer, identity.subject, identity.email
            )
        request.state.auth_session = record
        request.state.auth_identity = identity
        return principal
    except AuthenticationFailure:
        raise HTTPException(401) from None
    except HTTPException:
        raise
    except ProviderUnavailable:
        raise HTTPException(503) from None
    except Exception:
        raise HTTPException(503) from None
