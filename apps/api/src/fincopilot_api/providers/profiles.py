"""Durable Profile intents; no provider token or external identity leaves this service."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID

from pydantic import AwareDatetime
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.identity import Principal
from fincopilot_api.provider_usage import OwnerMeter, metered
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.profile_client import ProfilePort
from fincopilot_api.providers.quiltt import DataModel, ProfileReceipt
from fincopilot_api.tenancy import (
    TenantAccessDenied,
    VerifiedTenantTransaction,
    verified_tenant_transaction,
)


@asynccontextmanager
async def operation_deadline(seconds: int) -> AsyncIterator[None]:
    try:
        async with asyncio.timeout(seconds):
            yield
    except TimeoutError:
        raise ProviderError(ErrorCode.UNAVAILABLE) from None


class ProfileView(DataModel):
    id: UUID
    state: str


class ProfileLease(DataModel):
    id: UUID
    expires_at: AwareDatetime


class ProfileRegistry:
    def __init__(self) -> None:
        self._ports: dict[tuple[UUID, UUID], tuple[str, str, str, ProfilePort]] = {}

    def register(
        self,
        tenant: UUID,
        configuration: UUID,
        adapter: str,
        environment: str,
        reference: str,
        port: ProfilePort,
    ) -> None:
        if (adapter, environment) not in {("mock", "synthetic"), ("quiltt", "sandbox")}:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        if port.configuration() != (adapter, environment, reference):
            raise ProviderError(ErrorCode.DENIED)
        key = (tenant, configuration)
        if key in self._ports:
            raise ProviderError(ErrorCode.INVALID_REQUEST)
        self._ports[key] = (adapter, environment, reference, port)

    def resolve(self, row: dict[str, Any]) -> ProfilePort:
        item = self._ports.get((UUID(str(row["tenant_id"])), UUID(str(row["configuration_id"]))))
        if item is None:
            raise ProviderError(ErrorCode.UNSUPPORTED)
        if item[:3] != (row["adapter"], row["environment"], row["configuration_ref"]):
            raise ProviderError(ErrorCode.DENIED)
        if item[3].configuration() != item[:3]:
            raise ProviderError(ErrorCode.DENIED)
        return item[3]


class ProfileManager:
    def __init__(self, factory: async_sessionmaker[AsyncSession], registry: ProfileRegistry):
        self._factory, self._registry = factory, registry

    @asynccontextmanager
    async def _transaction(
        self,
        principal: Principal,
        tenant: UUID,
    ) -> AsyncIterator[VerifiedTenantTransaction]:
        try:
            async with verified_tenant_transaction(self._factory, principal, tenant) as context:
                yield context
        except TenantAccessDenied:
            raise ProviderError(ErrorCode.DENIED) from None
        except DBAPIError as error:
            code = getattr(error.orig, "sqlstate", None)
            raise ProviderError(
                ErrorCode.DENIED if code == "42501" else ErrorCode.UNAVAILABLE
            ) from None

    @staticmethod
    async def _resolve(
        context: VerifiedTenantTransaction,
        identity: UUID,
        workspace: UUID,
    ) -> dict[str, Any]:
        context.require_scope(context.scope)
        value = (
            await context.session.execute(
                text("SELECT app.profile_resolve(:context,:workspace)"),
                {"context": identity, "workspace": workspace},
            )
        ).scalar_one()
        if not isinstance(value, dict):
            raise ProviderError(ErrorCode.INVALID_RESPONSE)
        return value

    async def reserve(
        self,
        principal: Principal,
        tenant: UUID,
        workspace: UUID,
        configuration: UUID,
        request_id: UUID,
    ) -> ProfileView:
        async with self._transaction(principal, tenant) as context:
            identity = (
                await context.session.execute(
                    text("SELECT app.profile_reserve(:configuration,:workspace,:request)"),
                    {"configuration": configuration, "workspace": workspace, "request": request_id},
                )
            ).scalar_one()
            row = await self._resolve(context, identity, workspace)
            self._registry.resolve(row)
            return ProfileView(id=identity, state=row["state"])

    async def _uncertain(self, principal: Principal, tenant: UUID, identity: UUID) -> None:
        # A committed 'creating' row is also unresolved if cancellation/revocation
        # prevents this cosmetic transition. It never authorizes another POST.
        try:
            async with asyncio.timeout(5):
                async with self._transaction(principal, tenant) as context:
                    await context.session.execute(
                        text("SELECT app.profile_uncertain(:id)"), {"id": identity}
                    )
        except (ProviderError, TimeoutError):
            pass

    async def create(
        self,
        principal: Principal,
        tenant: UUID,
        workspace: UUID,
        configuration: UUID,
        request_id: UUID,
    ) -> ProfileView:
        reserved = await self.reserve(principal, tenant, workspace, configuration, request_id)
        if reserved.state == "active":
            return reserved
        # Commit the claim before any remote mutation; concurrent callers fail.
        async with self._transaction(principal, tenant) as context:
            await context.session.execute(
                text("SELECT app.profile_claim(:id,:workspace)"),
                {"id": reserved.id, "workspace": workspace},
            )
        try:
            async with operation_deadline(30):
                async with self._transaction(principal, tenant) as context:
                    row = await self._resolve(context, reserved.id, workspace)
                    if row["state"] != "creating":
                        raise ProviderError(ErrorCode.DENIED)
                    with metered(
                        OwnerMeter(
                            self._factory,
                            principal,
                            tenant,
                            workspace,
                            UUID(row["configuration_id"]),
                        )
                    ):
                        result = await self._registry.resolve(row).create(UUID(row["remote_uuid"]))
                    await self._finish(context, row, workspace, result)
        except Exception as error:
            await self._uncertain(principal, tenant, reserved.id)
            if isinstance(error, ProviderError):
                raise error from None
            raise ProviderError(ErrorCode.UNAVAILABLE) from None
        return ProfileView(id=reserved.id, state="active")

    @staticmethod
    async def _finish(
        context: VerifiedTenantTransaction,
        row: dict[str, Any],
        workspace: UUID,
        receipt: ProfileReceipt,
    ) -> None:
        if str(receipt.uuid) != row["remote_uuid"]:
            raise ProviderError(ErrorCode.DENIED)
        await context.session.execute(
            text("SELECT app.profile_finish(:id,:workspace,:external)"),
            {"id": row["id"], "workspace": workspace, "external": receipt.id},
        )

    async def reconcile(
        self,
        principal: Principal,
        tenant: UUID,
        workspace: UUID,
        identity: UUID,
    ) -> ProfileView:
        async with operation_deadline(30):
            async with self._transaction(principal, tenant) as context:
                row = await self._resolve(context, identity, workspace)
                if row["state"] == "active":
                    return ProfileView(id=identity, state="active")
                if row["state"] not in {"creating", "uncertain"}:
                    raise ProviderError(ErrorCode.DENIED)
                with metered(
                    OwnerMeter(
                        self._factory, principal, tenant, workspace, UUID(row["configuration_id"])
                    )
                ):
                    receipt = await self._registry.resolve(row).get(UUID(row["remote_uuid"]))
                await self._finish(context, row, workspace, receipt)
        return ProfileView(id=identity, state="active")

    async def authorize_workspace(
        self,
        principal: Principal,
        tenant: UUID,
        identity: UUID,
        workspace: UUID,
    ) -> None:
        async with self._transaction(principal, tenant) as context:
            await context.session.execute(
                text("SELECT app.profile_scope(:id,:workspace)"),
                {"id": identity, "workspace": workspace},
            )

    async def issue(
        self,
        principal: Principal,
        tenant: UUID,
        workspace: UUID,
        identity: UUID,
    ) -> ProfileLease:
        async with self._transaction(principal, tenant) as context:
            row = await self._resolve(context, identity, workspace)
            self._registry.resolve(row)
            lease = (
                await context.session.execute(
                    text("SELECT app.profile_lease(:id,:workspace)"),
                    {"id": identity, "workspace": workspace},
                )
            ).scalar_one()
            expires = (
                await context.session.execute(
                    text("SELECT expires_at FROM app.provider_profile_leases WHERE id=:id"),
                    {"id": lease},
                )
            ).scalar_one()
            return ProfileLease(id=lease, expires_at=expires)

    async def consume(self, principal: Principal, tenant: UUID, lease: UUID) -> ProfileView:
        async with self._transaction(principal, tenant) as context:
            claimed = (
                await context.session.execute(
                    text("SELECT app.profile_consume(:id)"), {"id": lease}
                )
            ).scalar_one()
        # Consumed is committed even if the subsequent network operation fails.
        async with operation_deadline(50):
            async with self._transaction(principal, tenant) as context:
                identity, workspace = UUID(claimed["context_id"]), UUID(claimed["workspace_id"])
                row = await self._resolve(context, identity, workspace)
                profile = (
                    (
                        await context.session.execute(
                            text(
                                "SELECT context_generation,configuration_generation,profile_generation,expires_at "
                                "FROM app.provider_profile_leases WHERE id=:id AND state='consumed' "
                                "AND expires_at>clock_timestamp()"
                            ),
                            {"id": lease},
                        )
                    )
                    .mappings()
                    .one_or_none()
                )
                if profile is None or (
                    profile["context_generation"],
                    profile["configuration_generation"],
                    profile["profile_generation"],
                ) != (
                    row["generation"],
                    row["configuration_generation"],
                    row["profile_generation"],
                ):
                    raise ProviderError(ErrorCode.DENIED)
                port = self._registry.resolve(row)
                with metered(
                    OwnerMeter(
                        self._factory, principal, tenant, workspace, UUID(row["configuration_id"])
                    )
                ):
                    session = await port.issue(
                        ProfileReceipt(id=row["external_id"], uuid=UUID(row["remote_uuid"]))
                    )
                    try:
                        if (
                            session.user_id != row["external_id"]
                            or str(session.user_uuid) != row["remote_uuid"]
                        ):
                            raise ProviderError(ErrorCode.DENIED)
                        await port.check(session)
                    finally:
                        await port.revoke(session)
                # Receipt deliberately contains no external IDs or bearer token.
                return ProfileView(id=identity, state="active")

    async def revoke(self, principal: Principal, tenant: UUID, identity: UUID) -> None:
        async with self._transaction(principal, tenant) as context:
            await context.session.execute(text("SELECT app.profile_revoke(:id)"), {"id": identity})
