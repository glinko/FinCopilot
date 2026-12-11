"""Verified organization context; legacy workspace helpers are a separate boundary."""

import unicodedata
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, StrictBool, field_validator, model_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.contracts import ApiModel
from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal


class TenantAccessDenied(Exception):
    pass


TenantRole = Literal["tenant_user", "tenant_admin"]
Color = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$", min_length=7, max_length=7)]


class BrandSettings(ApiModel):
    display_name: str = Field(min_length=1, max_length=100)
    logo_asset: Literal["orbit"] | None
    accent_color: Color
    canvas_color: Color
    text_color: Color

    @field_validator("display_name")
    @classmethod
    def printable_name(cls, value: str) -> str:
        if not value.strip() or any(
            c in "<>" or unicodedata.category(c).startswith("C") for c in value
        ):
            raise ValueError("Invalid brand name")
        return value


class TenantConfiguration(ApiModel):
    tenant_id: UUID
    tenant_version: int
    membership_version: int
    settings_version: int
    brand: BrandSettings
    features: dict[str, StrictBool] = Field(max_length=1)

    @model_validator(mode="after")
    def known_features(self) -> Self:
        if self.features.keys() - {"workspace_management"}:
            raise ValueError("Unsupported feature")
        return self


class TenantSummary(ApiModel):
    id: UUID
    slug: str
    display_name: str
    role: TenantRole
    tenant_version: int
    membership_version: int


class TenantList(ApiModel):
    items: list[TenantSummary]
    limit: int
    offset: int
    has_more: bool


@dataclass(frozen=True)
class TenantScope:
    user_id: UUID
    tenant_id: UUID
    tenant_version: int
    membership_version: int
    role: TenantRole


@dataclass
class _Lifetime:
    active: bool = True


@dataclass(frozen=True)
class VerifiedTenantTransaction:
    session: AsyncSession
    scope: TenantScope
    _lifetime: _Lifetime = field(repr=False)

    def require_scope(self, scope: TenantScope) -> None:
        if not self._lifetime.active or not self.session.in_transaction() or scope != self.scope:
            raise TenantAccessDenied("Tenant scope is unavailable")

    def require_analytics_scope(self, scope: TenantScope) -> None:
        """The shared analytics reader retains this actual human lifetime."""
        self.require_scope(scope)


@asynccontextmanager
async def verified_tenant_transaction(
    factory: async_sessionmaker[AsyncSession], principal: Principal, tenant_id: UUID | None
) -> AsyncIterator[VerifiedTenantTransaction]:
    if not isinstance(tenant_id, UUID):
        raise TenantAccessDenied("Tenant scope is unavailable")
    async with session_scope(factory) as session:
        async with session.begin():
            async with tenant_context(session, principal, tenant_id) as context:
                yield context


@asynccontextmanager
async def tenant_context(
    session: AsyncSession, principal: Principal, tenant_id: UUID | None
) -> AsyncIterator[VerifiedTenantTransaction]:
    """Bind within an already-owned transaction, including a browser session lock."""
    if not isinstance(tenant_id, UUID) or not session.in_transaction():
        raise TenantAccessDenied("Tenant scope is unavailable")
    lifetime = _Lifetime()
    try:
        await session.execute(
            text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(principal.id)}
        )
        try:
            row = (
                (
                    await session.execute(
                        text("SELECT * FROM app.verify_tenant(:tenant)"), {"tenant": tenant_id}
                    )
                )
                .mappings()
                .one()
            )
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) == "42501":
                raise TenantAccessDenied("Tenant scope is unavailable") from None
            raise
        await session.execute(
            text("SELECT set_config('fincopilot.tenant_id',:id,true)"),
            {"id": str(row["tenant_id"])},
        )
        yield VerifiedTenantTransaction(
            session,
            TenantScope(
                principal.id,
                row["tenant_id"],
                row["tenant_version"],
                row["membership_version"],
                row["role"],
            ),
            lifetime,
        )
    finally:
        lifetime.active = False


async def eligible_tenants(
    factory: async_sessionmaker[AsyncSession],
    principal: Principal,
    limit: int = 50,
    offset: int = 0,
) -> TenantList:
    if (
        type(limit) is not int
        or type(offset) is not int
        or not 1 <= limit <= 100
        or not 0 <= offset <= 10000
    ):
        raise ValueError("Pagination exceeds bounds")
    async with session_scope(factory) as session:
        async with session.begin():
            await session.execute(
                text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(principal.id)}
            )
            rows = (
                (
                    await session.execute(
                        text(
                            "SELECT t.id,t.slug,t.display_name,m.role,t.version AS tenant_version,m.version AS membership_version "
                            "FROM app.tenants t JOIN app.tenant_memberships m ON m.tenant_id=t.id "
                            "WHERE m.user_id=:user AND t.status='active' AND m.status='active' ORDER BY t.id LIMIT :limit OFFSET :offset"
                        ),
                        {"user": principal.id, "limit": limit + 1, "offset": offset},
                    )
                )
                .mappings()
                .all()
            )
            return TenantList(
                items=[TenantSummary.model_validate(dict(row)) for row in rows[:limit]],
                limit=limit,
                offset=offset,
                has_more=len(rows) > limit,
            )


async def read_configuration(
    context: VerifiedTenantTransaction, scope: TenantScope
) -> TenantConfiguration:
    context.require_scope(scope)
    row = (
        (
            await context.session.execute(
                text("SELECT * FROM app.tenant_settings WHERE tenant_id=:id"),
                {"id": scope.tenant_id},
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise TenantAccessDenied("Tenant scope is unavailable")
    return TenantConfiguration(
        tenant_id=scope.tenant_id,
        tenant_version=scope.tenant_version,
        membership_version=scope.membership_version,
        settings_version=row["version"],
        features=row["features"],
        brand=BrandSettings(
            display_name=row["display_name"],
            logo_asset=row["logo_asset"],
            accent_color=row["accent_color"],
            canvas_color=row["canvas_color"],
            text_color=row["text_color"],
        ),
    )
