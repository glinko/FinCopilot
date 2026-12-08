"""Independent, provider-neutral lifecycle dimensions; no financial facts inferred."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StrictBool
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.connectors import ConnectorFailure, ConnectorModel, Proof, db_failure, digest
from fincopilot_api.contracts import UtcDatetime
from fincopilot_api.tenancy import VerifiedTenantTransaction

Connectivity = Literal[
    "unknown",
    "initializing",
    "syncing",
    "active",
    "needs_repair",
    "degraded",
    "disconnecting",
    "disconnected",
]
# Official GraphQL ConnectionStatus enum. Extensible/unknown values stay unknown.
STATUS: dict[str, Connectivity] = {
    "INITIALIZING": "initializing",
    "SYNCING": "syncing",
    "SYNCED": "active",
    "ERROR_REPAIRABLE": "needs_repair",
    "ERROR_INSTITUTION": "degraded",
    "ERROR_PROVIDER": "degraded",
    "ERROR_SERVICE": "degraded",
    "DISCONNECTING": "disconnecting",
    "DISCONNECTED": "disconnected",
}


def connectivity(raw: str) -> Connectivity:
    return STATUS.get(raw, "unknown")


class LifecycleView(ConnectorModel):
    tenant_id: UUID
    id: UUID
    workspace_id: UUID
    provider: Literal["mock", "quiltt", "manual"]
    environment: Literal["synthetic", "sandbox"]
    revision: int
    generation: int
    control: Literal["enabled", "disconnected"]
    authorization: Literal["unknown", "authorized", "expired", "revoked"]
    connectivity: Connectivity
    coverage: Literal["unknown", "initial", "partial", "complete"]
    enrichment: Literal["unknown", "pending", "partial", "complete", "failed"]
    provider_observed_at: UtcDatetime | None
    acquisition_enabled: bool
    repair_available: bool
    refresh: Literal["unsupported"] = "unsupported"
    next_action_at: UtcDatetime | None


class LifecycleAction(ConnectorModel):
    expected_revision: Annotated[int, Field(strict=True, ge=0, le=2_147_483_646)]
    request_id: UUID


class RepairStart(LifecycleAction):
    nonce: Proof
    confirmed: StrictBool
    consent_version: Literal["lifecycle-synthetic-v1", "sandbox-repair-v1"]


class MockRepairView(ConnectorModel):
    id: UUID
    connection_id: UUID
    state: Literal["open", "verified", "cancelled"]
    expires_at: UtcDatetime


class RefreshFeedback(ConnectorModel):
    status: Literal["unsupported"] = "unsupported"
    reason: Literal["refresh_not_enabled"] = "refresh_not_enabled"
    next_action_at: UtcDatetime | None


class DisconnectReceipt(ConnectorModel):
    connection_id: UUID
    local_disconnected: Literal[True] = True
    upstream_authorization: Literal["unconfirmed"] = "unconfirmed"


def failure(error: DBAPIError) -> ConnectorFailure:
    code = getattr(error.orig, "sqlstate", None)
    return ConnectorFailure(
        429 if code == "P0003" else 422 if code == "23514" else db_failure(error).status
    )


async def current(
    context: VerifiedTenantTransaction, identity: UUID, sandbox_enabled: bool = False
) -> LifecycleView:
    context.require_scope(context.scope)
    try:
        row = (
            await context.session.execute(text("SELECT app.lifecycle_view(:id)"), {"id": identity})
        ).scalar_one()
        if not isinstance(row, dict):
            raise ConnectorFailure(404)
        return LifecycleView.model_validate(
            {
                **row,
                "repair_available": row["provider"] != "manual"
                and (row["provider"] == "mock" or sandbox_enabled),
            }
        )
    except DBAPIError as error:
        raise failure(error) from None


async def disconnect(
    context: VerifiedTenantTransaction, identity: UUID, value: LifecycleAction
) -> DisconnectReceipt:
    context.require_scope(context.scope)
    try:
        result = (
            await context.session.execute(
                text("SELECT app.lifecycle_disconnect(:id,:revision,:request)"),
                {"id": identity, "revision": value.expected_revision, "request": value.request_id},
            )
        ).scalar_one()
        return DisconnectReceipt.model_validate(result)
    except DBAPIError as error:
        raise failure(error) from None


async def refresh(
    context: VerifiedTenantTransaction, identity: UUID, value: LifecycleAction
) -> RefreshFeedback:
    context.require_scope(context.scope)
    try:
        next_at = (
            await context.session.execute(
                text("SELECT app.lifecycle_refresh(:id,:revision,:request)"),
                {"id": identity, "revision": value.expected_revision, "request": value.request_id},
            )
        ).scalar_one()
        return RefreshFeedback(next_action_at=next_at)
    except DBAPIError as error:
        raise failure(error) from None


async def mock_check(context: VerifiedTenantTransaction, identity: UUID) -> LifecycleView:
    context.require_scope(context.scope)
    try:
        await context.session.execute(
            text("SELECT app.lifecycle_mock_check(:id)"), {"id": identity}
        )
        return await current(context, identity)
    except DBAPIError as error:
        raise failure(error) from None


async def mock_start(
    context: VerifiedTenantTransaction, identity: UUID, value: RepairStart, generation: str
) -> MockRepairView:
    if not value.confirmed or value.consent_version != "lifecycle-synthetic-v1":
        raise ConnectorFailure(422)
    context.require_scope(context.scope)
    try:
        result = (
            await context.session.execute(
                text("SELECT app.lifecycle_mock_start(:id,:revision,:request,:nonce,:browser)"),
                {
                    "id": identity,
                    "revision": value.expected_revision,
                    "request": value.request_id,
                    "nonce": digest(value.nonce, "nonce"),
                    "browser": digest(generation, "browser"),
                },
            )
        ).scalar_one()
        return MockRepairView.model_validate(result)
    except DBAPIError as error:
        raise failure(error) from None


async def mock_finish(
    context: VerifiedTenantTransaction,
    identity: UUID,
    attempt: UUID,
    nonce: str,
    generation: str,
    cancel: bool = False,
) -> MockRepairView:
    context.require_scope(context.scope)
    try:
        result = (
            await context.session.execute(
                text("SELECT app.lifecycle_mock_finish(:id,:attempt,:nonce,:browser,:cancel)"),
                {
                    "id": identity,
                    "attempt": attempt,
                    "nonce": digest(nonce, "nonce"),
                    "browser": digest(generation, "browser"),
                    "cancel": cancel,
                },
            )
        ).scalar_one()
        return MockRepairView.model_validate(result)
    except DBAPIError as error:
        raise failure(error) from None
