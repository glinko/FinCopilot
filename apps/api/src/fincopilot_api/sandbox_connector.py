"""Opt-in Sandbox capability lifecycle. Financial imports are deliberately absent."""

import asyncio
import base64
import json
import os
import re
import stat
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any, Literal
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import (
    AwareDatetime,
    ConfigDict,
    Field,
    SecretStr,
    StrictBool,
    field_validator,
    model_validator,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api import privacy
from fincopilot_api.connection_lifecycle import LifecycleView, RepairStart
from fincopilot_api.connectors import ConnectorFailure, ConnectorModel, Proof, db_failure, digest
from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal
from fincopilot_api.provider_usage import OwnerMeter, metered
from fincopilot_api.providers.profile_client import (
    ProfilePort,
    QuilttProfileClient,
    SessionInvalid,
    UpstreamSession,
)
from fincopilot_api.providers.profiles import ProfileManager, ProfileRegistry
from fincopilot_api.providers.quiltt import (
    ConnectivityOrigin,
    ConnectorSnapshot,
    DataModel,
    ProfileReceipt,
    ProfileSession,
    QuilttClient,
    QuilttConfig,
)
from fincopilot_api.tenancy import (
    TenantAccessDenied,
    VerifiedTenantTransaction,
    verified_tenant_transaction,
)


class SandboxConfig(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    tenant_id: UUID
    configuration_id: UUID
    connector_id: Annotated[str, Field(pattern=r"^[a-z0-9]{6,30}$")]
    environment_id: Annotated[str, Field(pattern=r"^env_[A-Za-z0-9]{1,100}$")]
    provider: QuilttConfig
    vault_key: SecretStr
    cleanup_key: SecretStr

    @model_validator(mode="after")
    def independent_key(self) -> "SandboxConfig":
        if (
            len(
                {
                    self.vault_key.get_secret_value(),
                    self.cleanup_key.get_secret_value(),
                    self.provider.api_key.get_secret_value(),
                }
            )
            != 3
        ):
            raise ValueError("Independent vault key required")
        self.provider.require_reviewed_scope(
            self.tenant_id, self.environment_id, self.connector_id, self.configuration_id
        )
        return self

    @field_validator("vault_key", "cleanup_key")
    @classmethod
    def key(cls, value: SecretStr) -> SecretStr:
        if not re.fullmatch(r"[a-f0-9]{64}", value.get_secret_value()):
            raise ValueError("Independent 256-bit vault key required")
        return value


def load_connector_config(path: Path) -> SandboxConfig:
    # Explicit operator file only; never load a general .env or follow symlinks.
    if (
        not hasattr(os, "O_NOFOLLOW")
        or not path.is_absolute()
        or path.is_symlink()
        or ".." in path.parts
    ):
        raise ConnectorFailure(503)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_size > 16384
            or stat.S_IMODE(info.st_mode) & 0o077
        ):
            raise ConnectorFailure(503)
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            return SandboxConfig.model_validate_json(stream.read(16385))
    finally:
        os.close(descriptor)


class SessionVault:
    """Fresh AES-GCM nonce; config/environment/attempt bind ciphertext against swaps."""

    def __init__(self, config: SandboxConfig):
        self._key = AESGCM(bytes.fromhex(config.vault_key.get_secret_value()))
        self._prefix = f"quiltt-connector-v1:{config.tenant_id}:{config.configuration_id}:{config.environment_id}:"

    def seal(self, identity: UUID, session: UpstreamSession) -> str:
        nonce = os.urandom(12)
        # SecretStr's normal JSON output is redacted: explicitly serialize only
        # inside the encrypted payload, never diagnostics or API metadata.
        payload = session.model_dump(mode="json", by_alias=True)
        payload["token"] = session.token.get_secret_value()
        encrypted = self._key.encrypt(
            nonce, json.dumps(payload).encode(), (self._prefix + str(identity)).encode()
        )
        return base64.urlsafe_b64encode(nonce + encrypted).decode("ascii")

    def open(self, identity: UUID, ciphertext: str) -> UpstreamSession:
        try:
            raw = base64.b64decode(ciphertext, altchars=b"-_", validate=True)
            payload = self._key.decrypt(raw[:12], raw[12:], (self._prefix + str(identity)).encode())
            return UpstreamSession.model_validate_json(payload)
        except Exception:
            raise ConnectorFailure(503) from None


class SandboxStart(ConnectorModel):
    workspace_id: UUID
    request_id: UUID
    nonce: Proof
    confirmed: StrictBool
    consent_version: Literal["sandbox-connect-v1"]
    expected_connectivity_origin: ConnectivityOrigin = "MOCK"


class SandboxCallback(ConnectorModel):
    nonce: Proof
    issuer: Literal["quiltt"]
    connector_id: Annotated[str, Field(pattern=r"^[a-z0-9]{6,30}$")]
    profile_id: Annotated[str, Field(pattern=r"^p_[A-Za-z0-9]{1,120}$")]
    connection_id: Annotated[str, Field(pattern=r"^conn_[A-Za-z0-9]{1,120}$")]


class SandboxAccount(ConnectorModel):
    id: UUID
    kind: str
    currency: str | None


class SandboxView(ConnectorModel):
    id: UUID
    workspace_id: UUID
    issuer: Literal["quiltt"] = "quiltt"
    environment: Literal["sandbox"] = "sandbox"
    expected_connectivity_origin: ConnectivityOrigin
    state: Literal["reserved", "issuing", "issued", "verified", "cancelled"]
    expires_at: AwareDatetime
    accounts: list[SandboxAccount]


class SandboxLaunch(SandboxView):
    connector_id: str
    profile_id: str
    session_token: str = Field(repr=False)


class SandboxRepairLaunch(SandboxLaunch):
    connection_id: UUID
    source_connection_id: str


class SandboxConnector:
    def __init__(
        self,
        factory: async_sessionmaker[AsyncSession],
        config: SandboxConfig,
        port: ProfilePort | None = None,
        reader: QuilttClient | None = None,
    ):
        config.provider.require_reviewed_scope(
            config.tenant_id, config.environment_id, config.connector_id, config.configuration_id
        )
        self.factory, self.config = factory, config
        self.port = port or QuilttProfileClient(config.provider, config.environment_id)
        self.reader = reader or QuilttClient(config.provider)
        registry = ProfileRegistry()
        registry.register(
            config.tenant_id,
            config.configuration_id,
            "quiltt",
            "sandbox",
            config.provider.reference,
            self.port,
        )
        self.registry = registry
        self.profiles = ProfileManager(factory, registry)
        self.vault = SessionVault(config)
        self.heartbeat = 0.0
        self.cleanup_healthy = False

    def __repr__(self) -> str:
        return "SandboxConnector(configuration=suppressed)"

    @asynccontextmanager
    async def transaction(
        self, actor: Principal, tenant: UUID
    ) -> AsyncIterator[VerifiedTenantTransaction]:
        if tenant != self.config.tenant_id:
            raise ConnectorFailure(404)
        try:
            async with verified_tenant_transaction(self.factory, actor, tenant) as context:
                yield context
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) == "P0003":
                raise ConnectorFailure(429) from None
            failure = db_failure(error)
            # A static driver code is safe diagnostic metadata; never attach
            # statements, parameters, provider payloads or driver error text.
            failure.add_note(f"Connector database SQLSTATE {getattr(error.orig, 'sqlstate', None)}")
            raise failure from None
        except TenantAccessDenied:
            raise ConnectorFailure(404) from None

    @staticmethod
    def proofs(identity: UUID, nonce: str, generation: str) -> dict[str, Any]:
        return {
            "id": identity,
            "nonce": digest(nonce, "nonce"),
            "browser": digest(generation, "browser"),
        }

    async def data(
        self, context: VerifiedTenantTransaction, identity: UUID, nonce: str, generation: str
    ) -> dict[str, Any]:
        value = (
            await context.session.execute(
                text("SELECT app.sandbox_connector_data(:id,:nonce,:browser)"),
                self.proofs(identity, nonce, generation),
            )
        ).scalar_one()
        if not isinstance(value, dict):
            raise ConnectorFailure(503)
        if (
            value.get("expected_connectivity_origin")
            != self.config.provider.expected_connectivity_origin.lower()
        ):
            raise ConnectorFailure(409)
        self.registry.resolve(value["source"])
        if value.get("purpose") == "repair":
            repair = (
                (
                    await context.session.execute(
                        text(
                            "SELECT connection_id,account_ids FROM app.connection_repairs WHERE tenant_id=:tenant AND attempt_id=:id"
                        ),
                        {"tenant": context.scope.tenant_id, "id": identity},
                    )
                )
                .mappings()
                .one_or_none()
            )
            if repair is None:
                raise ConnectorFailure(404)
            value["repair_connection"] = repair["connection_id"]
            value["repair_accounts"] = repair["account_ids"]
        return value

    @staticmethod
    def repair_inventory(value: dict[str, Any], snapshot: ConnectorSnapshot) -> None:
        if (
            len(snapshot.connections) != 1
            or snapshot.connections[0].id != value["external_connection_id"]
            or not snapshot.accounts
            or len(snapshot.accounts) != len({a.id for a in snapshot.accounts})
            or {a.id for a in snapshot.accounts} != set(value["repair_accounts"])
            or any(a.connection.id != value["external_connection_id"] for a in snapshot.accounts)
        ):
            raise ConnectorFailure(409)

    async def view(self, context: VerifiedTenantTransaction, value: dict[str, Any]) -> SandboxView:
        accounts = (
            (
                await context.session.execute(
                    text(
                        "SELECT id,kind,currency FROM app.sandbox_connector_accounts "
                        "WHERE tenant_id=:tenant AND attempt_id=:id ORDER BY id"
                    ),
                    {"tenant": context.scope.tenant_id, "id": value["id"]},
                )
            )
            .mappings()
            .all()
        )
        return SandboxView(
            id=value["id"],
            workspace_id=value["workspace_id"],
            state=value["state"],
            expires_at=value["expires_at"],
            expected_connectivity_origin=self.config.provider.expected_connectivity_origin,
            accounts=[SandboxAccount.model_validate(dict(a)) for a in accounts],
        )

    def session(self, identity: UUID, value: dict[str, Any]) -> UpstreamSession:
        if not value.get("ciphertext"):
            raise ConnectorFailure(409)
        session = self.vault.open(identity, value["ciphertext"])
        source = value["source"]
        if (
            str(session.user_uuid) != source["remote_uuid"]
            or session.user_id != source["external_id"]
            or session.environment_id != self.config.environment_id
            or session.expires_at <= datetime.now(timezone.utc)
        ):
            raise ConnectorFailure(404)
        return session

    def financial_session(self, session: UpstreamSession) -> ProfileSession:
        return ProfileSession(
            configuration_ref=self.config.provider.reference,
            profile_id=session.user_id,
            token=session.token,
        )

    async def start(
        self,
        actor: Principal,
        tenant: UUID,
        value: SandboxStart | RepairStart,
        generation: str,
        *,
        repair_connection: UUID | None = None,
    ) -> SandboxLaunch:
        if not value.confirmed:
            raise ConnectorFailure(422)
        if (
            isinstance(value, SandboxStart)
            and value.expected_connectivity_origin
            != self.config.provider.expected_connectivity_origin
        ):
            raise ConnectorFailure(409)
        if not self.cleanup_healthy or time.monotonic() - self.heartbeat > 25:
            raise ConnectorFailure(503)
        async with self.transaction(actor, tenant) as context:
            if repair_connection is not None:
                if (
                    not isinstance(value, RepairStart)
                    or value.consent_version != "sandbox-repair-v1"
                ):
                    raise ConnectorFailure(422)
                identity = (
                    await context.session.execute(
                        text(
                            "SELECT app.sandbox_repair_reserve(:cfg,:connection,:revision,:request,:nonce,:browser,:connector)"
                        ),
                        {
                            "cfg": self.config.configuration_id,
                            "connection": repair_connection,
                            "revision": value.expected_revision,
                            "request": value.request_id,
                            "nonce": digest(value.nonce, "nonce"),
                            "browser": digest(generation, "browser"),
                            "connector": self.config.connector_id,
                        },
                    )
                ).scalar_one()
            else:
                if not isinstance(value, SandboxStart):
                    raise ConnectorFailure(422)
                await privacy.grant(
                    context, value.workspace_id, "financial_data", privacy.POLICY_VERSION
                )
                identity = (
                    await context.session.execute(
                        text(
                            "SELECT app.sandbox_connector_reserve(:cfg,:ws,:request,:nonce,:browser,:connector)"
                        ),
                        {
                            "cfg": self.config.configuration_id,
                            "ws": value.workspace_id,
                            "request": value.request_id,
                            "nonce": digest(value.nonce, "nonce"),
                            "browser": digest(generation, "browser"),
                            "connector": self.config.connector_id,
                        },
                    )
                ).scalar_one()
            data = await self.data(context, identity, value.nonce, generation)
            if (data.get("purpose") == "repair") != (repair_connection is not None):
                raise ConnectorFailure(404)
        claim = None
        upstream = None
        captured = False
        try:
            with metered(
                OwnerMeter(
                    self.factory,
                    actor,
                    tenant,
                    UUID(str(data["workspace_id"])),
                    self.config.configuration_id,
                )
            ):
                if data["state"] == "reserved":
                    source = data["source"]
                    if repair_connection is not None:
                        if source["state"] != "active":
                            raise ConnectorFailure(404)
                    elif isinstance(value, SandboxStart) and source["state"] in {
                        "creating",
                        "uncertain",
                    }:
                        await self.profiles.reconcile(
                            actor, tenant, value.workspace_id, UUID(data["context_id"])
                        )
                    elif isinstance(value, SandboxStart):
                        await self.profiles.create(
                            actor,
                            tenant,
                            value.workspace_id,
                            self.config.configuration_id,
                            value.request_id,
                        )
                    if not self.cleanup_healthy or time.monotonic() - self.heartbeat > 25:
                        raise ConnectorFailure(503)
                    async with self.transaction(actor, tenant) as context:
                        claim = (
                            await context.session.execute(
                                text("SELECT app.sandbox_connector_claim(:id,:nonce,:browser)"),
                                self.proofs(identity, value.nonce, generation),
                            )
                        ).scalar_one()
                        data = await self.data(context, identity, value.nonce, generation)
                    source = data["source"]
                    async with asyncio.timeout(30):
                        upstream = await self.port.issue(
                            ProfileReceipt(
                                id=source["external_id"], uuid=UUID(source["remote_uuid"])
                            )
                        )
                    async with session_scope(self.factory) as session, session.begin():
                        await session.execute(
                            text(
                                "SELECT app.sandbox_connector_capture(:id,:claim,:cipher,:expires)"
                            ),
                            {
                                "id": identity,
                                "claim": claim,
                                "cipher": self.vault.seal(identity, upstream),
                                "expires": upstream.expires_at,
                            },
                        )
                    captured = True
                    async with self.transaction(actor, tenant) as context:
                        data = await self.data(context, identity, value.nonce, generation)
                if data["state"] != "issued":
                    raise ConnectorFailure(409)
                upstream = self.session(identity, data)
                await self.port.check(upstream)
                # A retry must re-prove a populated Profile before re-exposing its
                # token; a previous repair launch is not current inventory evidence.
                if repair_connection is not None or data["empty_verified_at"] is None:
                    snapshot = await self.reader.connector_snapshot(
                        self.financial_session(upstream)
                    )
                    if repair_connection is not None:
                        self.repair_inventory(data, snapshot)
                    elif snapshot.connections or snapshot.accounts:
                        raise ConnectorFailure(404)
                async with self.transaction(actor, tenant) as context:
                    await context.session.execute(
                        text("SELECT app.sandbox_connector_ready(:id,:nonce,:browser)"),
                        self.proofs(identity, value.nonce, generation),
                    )
                    data = await self.data(context, identity, value.nonce, generation)
                    result = await self.view(context, data)
                if repair_connection is not None:
                    return SandboxRepairLaunch(
                        **result.model_dump(),
                        connector_id=self.config.connector_id,
                        profile_id=upstream.user_id,
                        session_token=upstream.token.get_secret_value(),
                        connection_id=repair_connection,
                        source_connection_id=data["external_connection_id"],
                    )
                return SandboxLaunch(
                    **result.model_dump(),
                    connector_id=self.config.connector_id,
                    profile_id=upstream.user_id,
                    session_token=upstream.token.get_secret_value(),
                )
        except BaseException:
            if claim is not None:
                outcome = None
                if upstream is not None and not captured:
                    try:
                        await self.port.revoke(upstream)
                        outcome = "revoked"
                    except SessionInvalid:
                        outcome = "invalidated"
                    except Exception:
                        pass
                with suppress(Exception):
                    async with session_scope(self.factory) as session, session.begin():
                        await session.execute(
                            text("SELECT app.sandbox_connector_failed(:id,:claim,:outcome)"),
                            {"id": identity, "claim": claim, "outcome": outcome},
                        )
            elif data["state"] == "issued":
                with suppress(Exception):
                    await self.cancel(actor, tenant, identity, value.nonce, generation)
            raise

    async def status(
        self, actor: Principal, tenant: UUID, identity: UUID, nonce: str, generation: str
    ) -> SandboxView:
        async with self.transaction(actor, tenant) as context:
            return await self.view(context, await self.data(context, identity, nonce, generation))

    async def check_connection(
        self, actor: Principal, tenant: UUID, identity: UUID
    ) -> "LifecycleView":
        from fincopilot_api.quiltt_status import check

        return await check(self, actor, tenant, identity)

    async def complete(
        self,
        actor: Principal,
        tenant: UUID,
        identity: UUID,
        value: SandboxCallback,
        generation: str,
        *,
        repair_connection: UUID | None = None,
    ) -> SandboxView:
        async with self.transaction(actor, tenant) as context:
            data = await self.data(context, identity, value.nonce, generation)
        if data["state"] != "issued" or data["empty_verified_at"] is None:
            raise ConnectorFailure(409)
        if (data.get("purpose") == "repair") != (repair_connection is not None):
            raise ConnectorFailure(404)
        if repair_connection is not None and data.get("repair_connection") != repair_connection:
            raise ConnectorFailure(404)
        if (
            value.connector_id != self.config.connector_id
            or value.profile_id != data["source"]["external_id"]
        ):
            raise ConnectorFailure(404)
        upstream = self.session(identity, data)
        with metered(
            OwnerMeter(
                self.factory,
                actor,
                tenant,
                UUID(str(data["workspace_id"])),
                self.config.configuration_id,
            )
        ):
            await self.port.check(upstream)
            receipt: ConnectorSnapshot = await self.reader.connector_snapshot(
                self.financial_session(upstream)
            )
        if any(
            row.provider != self.config.provider.expected_connectivity_origin
            for row in receipt.connections
        ) or any(
            row.provider != self.config.provider.expected_connectivity_origin
            for row in receipt.accounts
        ):
            raise ConnectorFailure(409)
        if repair_connection is not None:
            self.repair_inventory(data, receipt)
            status = receipt.connections[0].status
            if value.connection_id != data["external_connection_id"] or status not in {
                "SYNCED",
                "SYNCING",
            }:
                raise ConnectorFailure(409)
            async with self.transaction(actor, tenant) as context:
                await context.session.execute(
                    text(
                        "SELECT app.sandbox_repair_finish(:id,:nonce,:browser,:connection,:status,:observed)"
                    ),
                    {
                        **self.proofs(identity, value.nonce, generation),
                        "connection": value.connection_id,
                        "status": status,
                        "observed": receipt.connections[0].at,
                    },
                )
                # The token is now queued for cleanup, not another authorization.
                return await self.view(context, {**data, "state": "verified"})
        if (
            len(receipt.connections) != 1
            or receipt.connections[0].id != value.connection_id
            or receipt.connections[0].status
            not in (
                {"SYNCED", "SYNCING"}
                if self.config.provider.reviewed_sandbox is not None
                else {"SYNCED", "SYNCING", "CONNECTED"}
            )
            or not receipt.accounts
            or any(a.connection.id != value.connection_id for a in receipt.accounts)
        ):
            raise ConnectorFailure(409)
        rows = [{"id": a.id, "kind": a.kind, "currency": a.currency} for a in receipt.accounts]
        async with self.transaction(actor, tenant) as context:
            await context.session.execute(
                text(
                    "SELECT app.sandbox_connector_finish(:id,:nonce,:browser,:connection,CAST(:accounts AS jsonb),:origin)"
                ),
                {
                    **self.proofs(identity, value.nonce, generation),
                    "connection": value.connection_id,
                    "accounts": json.dumps(rows),
                    "origin": self.config.provider.expected_connectivity_origin.lower(),
                },
            )
            return await self.view(
                context, await self.data(context, identity, value.nonce, generation)
            )

    async def cancel(
        self, actor: Principal, tenant: UUID, identity: UUID, nonce: str, generation: str
    ) -> None:
        async with self.transaction(actor, tenant) as context:
            await context.session.execute(
                text("SELECT app.sandbox_connector_cancel(:id,:nonce,:browser)"),
                self.proofs(identity, nonce, generation),
            )

    async def cleanup(self) -> None:
        # No financial-data read/import and no impersonation. Only one leased,
        # configuration-bound ciphertext for revocation, or its validated expiry.
        async with session_scope(self.factory) as session, session.begin():
            item = (
                await session.execute(
                    text("SELECT app.sandbox_connector_cleanup(:tenant,:cfg,:capability)"),
                    {
                        "tenant": self.config.tenant_id,
                        "cfg": self.config.configuration_id,
                        "capability": self.config.cleanup_key.get_secret_value(),
                    },
                )
            ).scalar_one()
        if item is None:
            return
        identity = UUID(item["id"])
        if item["ciphertext"]:
            upstream = self.vault.open(identity, item["ciphertext"])
            if (
                upstream.environment_id != self.config.environment_id
                or upstream.expires_at != datetime.fromisoformat(item["expires_at"])
            ):
                raise ConnectorFailure(503)
            if upstream.expires_at <= datetime.now(timezone.utc):
                outcome = "provider_expired"
            else:
                try:
                    await self.port.revoke(upstream)
                    outcome = "revoked"
                except SessionInvalid:
                    outcome = "invalidated"
        else:
            return  # Unknown issuance is not retried and not called revoked.
        async with session_scope(self.factory) as session, session.begin():
            await session.execute(
                text("SELECT app.sandbox_connector_cleared(:id,:claim,:outcome)"),
                {"id": identity, "claim": UUID(item["claim"]), "outcome": outcome},
            )

    async def tick(self) -> None:
        try:
            await self.cleanup()
            self.cleanup_healthy = True
        except Exception:
            self.cleanup_healthy = False
        self.heartbeat = time.monotonic()

    async def run(self) -> None:
        while True:
            await self.tick()
            await asyncio.sleep(10)
