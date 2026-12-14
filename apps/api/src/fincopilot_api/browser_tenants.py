"""Explicit BFF tenant selection and transaction-bound session generations."""

import hashlib
import hmac
import secrets
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import HTTPException, Request
from pydantic import Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from fincopilot_api.contracts import ApiModel
from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal
from fincopilot_api.oidc import AuthenticationFailure, ProviderUnavailable
from fincopilot_api.sessions import SESSION_COOKIE, Sessions, opaque_value
from fincopilot_api.tenancy import (
    TenantAccessDenied,
    TenantScope,
    VerifiedTenantTransaction,
    tenant_context,
)


class ActiveTenant(ApiModel):
    tenant_id: UUID
    tenant_version: int = Field(ge=1, le=2147483647, strict=True)
    membership_version: int = Field(ge=1, le=2147483647, strict=True)

    @classmethod
    def from_scope(cls, scope: TenantScope) -> "ActiveTenant":
        return cls(
            tenant_id=scope.tenant_id,
            tenant_version=scope.tenant_version,
            membership_version=scope.membership_version,
        )


class TenantSelection(ApiModel):
    tenant_id: UUID | None
    session_generation: str = Field(pattern=r"^[a-f0-9]{64}$")


@dataclass(repr=False)
class LockedSession:
    database: AsyncSession
    store: Sessions
    cookie: str
    encrypted: bytes
    data: dict[str, Any]

    async def withdraw_connectors(self) -> None:
        from fincopilot_api.connectors import digest

        await self.database.execute(
            text("SELECT app.sandbox_connector_withdraw_browser(:proof)"),
            {"proof": digest(self.data["generation"], "browser")},
        )

    async def change(self, tenant: ActiveTenant | None) -> None:
        await self.withdraw_connectors()
        updated = {
            **self.data,
            "generation": secrets.token_hex(32),
            "csrf": secrets.token_hex(32),
            "active_tenant": tenant.model_dump(mode="json") if tenant else None,
        }
        if not await self.store.replace(self.cookie, self.encrypted, updated):
            raise HTTPException(401)
        self.data = updated


def authority(request: Request) -> None:
    # No forwarded host/domain maps to a tenant. Canonical development transports only.
    hosts = request.headers.getlist("host")
    allowed = (
        {"fincopilot.rootnode.cv", "api:8000"}
        if request.app.state.settings.app_env == "review"
        else {"localhost:13000", "localhost:18000", "api:8000"}
    )
    if len(hosts) != 1 or hosts[0] not in allowed:
        raise HTTPException(400)


@asynccontextmanager
async def locked_session(
    request: Request, principal: Principal | None = None
) -> AsyncIterator[LockedSession]:
    authority(request)
    cookie = request.cookies.get(SESSION_COOKIE)
    if not opaque_value(cookie) or request.headers.getlist("authorization"):
        raise HTTPException(401)
    store: Sessions = request.app.state.sessions_store
    # Scoped to this app instance and opaque credential. Trusted backend only;
    # never a caller-supplied advisory key, persistent permission, or Redis lease.
    digest = hashlib.sha256((store.prefix + str(cookie)).encode()).digest()
    lock = int.from_bytes(digest[:8], "big", signed=True)
    async with session_scope(request.app.state.sessions) as database:
        async with database.begin():
            try:
                await database.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock})
            except DBAPIError as error:
                if getattr(error.orig, "sqlstate", None) in {"55P03", "57014"}:
                    raise HTTPException(503) from None
                raise
            raw = await store.cache.get(store.key("session", str(cookie)))
            if not isinstance(raw, bytes):
                raise HTTPException(401)
            data = store.decode(raw)
            if (
                not data
                or type(data.get("expires_at")) is not int
                or data["expires_at"] <= time.time()
                or not opaque_value(data.get("generation"))
                or not opaque_value(data.get("csrf"))
                or "active_tenant" not in data
                or not isinstance(data.get("jti"), str)
                or await store.revoked(data["jti"])
            ):
                raise HTTPException(401)
            if principal is not None:
                identity = request.state.auth_identity
                if data.get("jti") != identity.token_id or data.get(
                    "token"
                ) != request.state.auth_session.get("token"):
                    raise HTTPException(401)

            async def issuer_current() -> None:
                if not request.app.state.settings.sandbox_credential_revocation:
                    return
                token = data.get("token")
                if not isinstance(token, str):
                    raise HTTPException(401)
                try:
                    current = await request.app.state.oidc.access(token)
                    if current.token_id != data["jti"]:
                        raise AuthenticationFailure
                except AuthenticationFailure:
                    raise HTTPException(401) from None
                except ProviderUnavailable:
                    raise HTTPException(503) from None

            await issuer_current()
            yield LockedSession(database, store, str(cookie), raw, data)
            # Recheck before committing a protected browser transaction. An
            # issuer failure rolls back this app transaction, without fallback.
            await issuer_current()


def generation_matches(data: dict[str, Any], value: str) -> None:
    if not opaque_value(value) or not hmac.compare_digest(data["generation"], value):
        raise HTTPException(409)


async def revalidate(locked: LockedSession, principal: Principal) -> ActiveTenant | None:
    value = locked.data["active_tenant"]
    if value is None:
        return None
    try:
        active = ActiveTenant.model_validate(value)
        async with locked.database.begin_nested():
            async with tenant_context(locked.database, principal, active.tenant_id) as context:
                if ActiveTenant.from_scope(context.scope) == active:
                    return active
    except (TenantAccessDenied, ValueError):
        pass
    await locked.change(None)
    return None


@asynccontextmanager
async def browser_tenant_transaction(
    request: Request, principal: Principal, tenant_id: UUID
) -> AsyncIterator[VerifiedTenantTransaction]:
    """06/07 must use this transaction through commit; no nested global fallback."""
    async with locked_session(request, principal) as locked:
        headers = request.headers.getlist("x-session-generation")
        selectors = request.headers.getlist("x-tenant-id")
        if len(headers) != 1 or len(selectors) != 1 or selectors[0] != str(tenant_id):
            raise HTTPException(404)
        generation_matches(locked.data, headers[0])
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            locked.store.check_csrf(request, locked.data)
        active = await revalidate(locked, principal)
        if not active or active.tenant_id != tenant_id:
            raise HTTPException(404)
        # revalidate holds tenant/membership locks for this outer transaction.
        async with tenant_context(locked.database, principal, tenant_id) as context:
            yield context
