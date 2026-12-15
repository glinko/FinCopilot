"""Explicit Owner metadata observation; no acquisition-gate or financial writes."""

import hashlib
import json
from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import text

from fincopilot_api import connection_lifecycle as lifecycle
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.identity import Principal
from fincopilot_api.provider_usage import OwnerMeter, metered
from fincopilot_api.providers.quiltt import ConnectorConnection, ConnectorSnapshot, ServerProfile
from fincopilot_api.tenancy import VerifiedTenantTransaction

if TYPE_CHECKING:
    from fincopilot_api.sandbox_connector import SandboxConfig, SandboxConnector


@dataclass(frozen=True, repr=False)
class StatusProof:
    binding: UUID
    workspace: UUID
    remote_uuid: UUID
    external_profile: str
    external_connection: str
    origin: str
    accounts: tuple[str, ...]
    generation: int
    revision: int
    fingerprint: bytes


def require(value: object, status: int = 409) -> None:
    if not value:
        raise ConnectorFailure(status)


async def current_proof(
    context: VerifiedTenantTransaction, config: "SandboxConfig", identity: UUID
) -> StatusProof:
    """RLS + existing profile resolver, deliberately before lifecycle acquisition."""
    context.require_scope(context.scope)
    require(context.scope.tenant_id == config.tenant_id, 404)
    rows = (
        (
            await context.session.execute(
                text(
                    "SELECT b.id,b.workspace_id,b.profile_id,b.configuration_id,b.external_connection_id,"
                    "b.generation AS binding_generation,b.proof_digest,b.connectivity_origin,"
                    "ctx.id AS context_id,ctx.generation AS context_generation,"
                    "w.version AS workspace_version,n.id AS namespace_id,n.event_generation "
                    "FROM app.provider_source_bindings b "
                    "JOIN app.connections c ON c.tenant_id=b.tenant_id AND c.id=b.connection_id "
                    "JOIN app.provider_profile_contexts ctx ON ctx.tenant_id=b.tenant_id AND ctx.profile_id=b.profile_id "
                    "JOIN app.workspaces w ON w.tenant_id=b.tenant_id AND w.id=b.workspace_id "
                    "JOIN app.provider_namespaces n ON n.tenant_id=c.tenant_id AND n.id=c.provider_namespace_id "
                    "WHERE b.tenant_id=:tenant AND b.connection_id=:id AND b.status='verified' "
                    "AND b.configuration_id=:configuration AND b.connectivity_origin=:origin "
                    "AND ctx.actor_user_id=:actor AND ctx.state='active' AND c.provider='quiltt' "
                    "AND w.owner_user_id=:actor AND n.status='active' LIMIT 2"
                ),
                {
                    "tenant": context.scope.tenant_id,
                    "id": identity,
                    "configuration": config.configuration_id,
                    "origin": config.provider.expected_connectivity_origin.lower(),
                    "actor": context.scope.user_id,
                },
            )
        )
        .mappings()
        .all()
    )
    require(len(rows) == 1, 404)
    row = dict(rows[0])
    # Match protected repair/disconnect lock order before profile_require's row
    # locks. No source transaction or this advisory lock spans the network call.
    await context.session.execute(
        text(
            "SELECT pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended("
            "'connection-lifecycle:'||CAST(:id AS text),0))"
        ),
        {"id": identity},
    )
    view = await lifecycle.current(context, identity)
    require(
        view.provider == "quiltt"
        and view.control == "enabled"
        and view.authorization not in {"expired", "revoked"}
    )
    pending = await context.session.scalar(
        text(
            "SELECT pending_attempt FROM app.connection_lifecycle "
            "WHERE tenant_id=:tenant AND connection_id=:id"
        ),
        {"tenant": context.scope.tenant_id, "id": identity},
    )
    require(pending is None)
    profile = await context.session.scalar(
        text("SELECT app.profile_resolve(:context,:workspace)"),
        {"context": row["context_id"], "workspace": row["workspace_id"]},
    )
    require(isinstance(profile, dict) and profile.get("state") == "active", 404)
    for key, expected in {
        "id": row["context_id"],
        "profile_id": row["profile_id"],
        "tenant_id": config.tenant_id,
        "actor_user_id": context.scope.user_id,
        "configuration_id": config.configuration_id,
        "adapter": "quiltt",
        "environment": "sandbox",
        "configuration_ref": config.provider.reference,
    }.items():
        require(str(profile.get(key)) == str(expected), 404)
    complete = await context.session.scalar(
        text("SELECT app.profile_single_source(:context,:workspace,:binding)"),
        {"context": row["context_id"], "workspace": row["workspace_id"], "binding": row["id"]},
    )
    require(complete is True)
    # Retain the accepted single-Owner/single-connection Profile boundary. Whole
    # Profile cardinality is proved above by the private resolver: RLS can hide
    # a secondary revoked scope. The visible rows below are only redundant pins.
    bindings = (
        (
            await context.session.execute(
                text(
                    "SELECT id FROM app.provider_source_bindings "
                    "WHERE tenant_id=:tenant AND profile_id=:profile ORDER BY id LIMIT 2"
                ),
                {"tenant": context.scope.tenant_id, "profile": row["profile_id"]},
            )
        )
        .scalars()
        .all()
    )
    require(bindings == [row["id"]])
    scopes = (
        (
            await context.session.execute(
                text(
                    "SELECT workspace_id,consent_id,consent_revision FROM app.provider_profile_scopes "
                    "WHERE tenant_id=:tenant AND context_id=:context ORDER BY workspace_id LIMIT 2"
                ),
                {"tenant": context.scope.tenant_id, "context": row["context_id"]},
            )
        )
        .mappings()
        .all()
    )
    require(len(scopes) == 1 and scopes[0]["workspace_id"] == row["workspace_id"])
    accounts = tuple(
        (
            await context.session.execute(
                text(
                    "SELECT external_id FROM app.account_external_refs "
                    "WHERE tenant_id=:tenant AND binding_id=:binding ORDER BY external_id LIMIT 101"
                ),
                {"tenant": context.scope.tenant_id, "binding": row["id"]},
            )
        )
        .scalars()
        .all()
    )
    require(0 < len(accounts) <= 100 and len(set(accounts)) == len(accounts))
    server = ServerProfile(
        configuration_ref=config.provider.reference, profile_id=profile["external_id"]
    )
    material = {
        "row": row,
        "profile": profile,
        "scope": dict(scopes[0]),
        "accounts": accounts,
        "tenant_version": context.scope.tenant_version,
        "membership_version": context.scope.membership_version,
    }
    return StatusProof(
        binding=row["id"],
        workspace=row["workspace_id"],
        remote_uuid=UUID(str(profile["remote_uuid"])),
        external_profile=server.profile_id,
        external_connection=row["external_connection_id"],
        origin=row["connectivity_origin"],
        accounts=accounts,
        generation=view.generation,
        revision=view.revision,
        fingerprint=hashlib.sha256(
            json.dumps(material, default=str, sort_keys=True).encode()
        ).digest(),
    )


def observation(proof: StatusProof, receipt: ConnectorSnapshot) -> ConnectorConnection:
    require(
        len(receipt.connections) == 1
        and receipt.connections[0].id == proof.external_connection
        and receipt.connections[0].provider.lower() == proof.origin
        and len(receipt.accounts) == len(proof.accounts)
        and {account.id for account in receipt.accounts} == set(proof.accounts)
        and all(
            account.connection.id == proof.external_connection
            and account.provider.lower() == proof.origin
            for account in receipt.accounts
        )
    )
    return receipt.connections[0]


async def check(
    service: "SandboxConnector", actor: Principal, tenant: UUID, identity: UUID
) -> lifecycle.LifecycleView:
    require(service.cleanup_healthy, 503)
    require(
        service.port.configuration() == ("quiltt", "sandbox", service.config.provider.reference),
        503,
    )
    async with service.transaction(actor, tenant) as context:
        before = await current_proof(context, service.config, identity)

    async def authorize(context: VerifiedTenantTransaction) -> None:
        require(await current_proof(context, service.config, identity) == before)

    meter = OwnerMeter(
        service.factory, actor, tenant, before.workspace, service.config.configuration_id, authorize
    )
    with metered(meter):
        # Existing ProfilePort.get verifies environment/version and performs only
        # a read. No session issue, refresh, browser capability or provider write.
        remote = await service.port.get(before.remote_uuid)
        require(remote.uuid == before.remote_uuid and remote.id == before.external_profile)
        receipt = await service.reader.connector_snapshot(
            ServerProfile(
                configuration_ref=service.config.provider.reference,
                profile_id=before.external_profile,
            )
        )
    observed = observation(before, receipt)
    require(service.cleanup_healthy, 503)
    async with service.transaction(actor, tenant) as context:
        require(await current_proof(context, service.config, identity) == before)
        saved = await context.session.scalar(
            text("SELECT app.lifecycle_observe(:id,:generation,:revision,:raw,:at)"),
            {
                "id": identity,
                "generation": before.generation,
                "revision": before.revision,
                "raw": observed.status,
                "at": observed.at,
            },
        )
        require(saved is True)
        # Repeat source proof before transaction commit; the lifecycle CAS is
        # expected to advance exactly once, while source/consent pins stay fixed.
        after = await current_proof(context, service.config, identity)
        require(
            after.fingerprint == before.fingerprint
            and after.generation == before.generation
            and after.revision == before.revision + 1
        )
        return await lifecycle.current(context, identity, sandbox_enabled=True)
