"""Provider-neutral attempt boundary; current executable adapter is explicitly Mock."""

import hashlib
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, StrictBool
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.contracts import ApiModel
from fincopilot_api.providers.connector import MockConnector
from fincopilot_api.tenancy import VerifiedTenantTransaction

Proof = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class ConnectorFailure(Exception):
    def __init__(self, status: int):
        self.status = status
        super().__init__("Connector operation unavailable")


class ConnectorModel(ApiModel):
    def __repr__(self) -> str:
        return type(self).__name__ + "(connector_data=suppressed)"

    def __str__(self) -> str:
        return self.__repr__()


class Start(ConnectorModel):
    workspace_id: UUID
    request_id: UUID
    nonce: Proof
    consent_version: Literal["phase0-synthetic-v1"]
    confirmed: StrictBool


class Callback(ConnectorModel):
    nonce: Proof
    issuer: Literal["mock"]
    connection_id: Annotated[str, Field(pattern=r"^mock-[a-f0-9]{32}$")]


class AttemptProof(ConnectorModel):
    nonce: Proof


class VerifiedAccount(ConnectorModel):
    id: UUID
    kind: Literal["checking", "credit_card"]
    currency: str


class Attempt(ConnectorModel):
    id: UUID
    workspace_id: UUID
    issuer: Literal["mock"]
    environment: Literal["synthetic"]
    state: Literal["open", "verified", "cancelled"]
    expires_at: AwareDatetime
    connection_hint: str | None
    accounts: list[VerifiedAccount]


def digest(value: str, purpose: str) -> str:
    return hashlib.sha256(("connector:" + purpose + ":" + value).encode("ascii")).hexdigest()


def db_failure(error: DBAPIError) -> ConnectorFailure:
    state = getattr(error.orig, "sqlstate", None)
    return ConnectorFailure(
        404 if state == "42501" else 409 if state in {"40001", "23505", "40P01"} else 503
    )


async def current(
    context: VerifiedTenantTransaction,
    identity: UUID,
    nonce: str,
    generation: str,
) -> Attempt:
    context.require_scope(context.scope)
    try:
        row = (
            (
                await context.session.execute(
                    text("SELECT * FROM app.connector_require(:id,:nonce,:browser)"),
                    {
                        "id": identity,
                        "nonce": digest(nonce, "nonce"),
                        "browser": digest(generation, "browser"),
                    },
                )
            )
            .mappings()
            .one()
        )
        accounts = (
            (
                await context.session.execute(
                    text(
                        "SELECT id,kind,currency FROM app.connector_verified_accounts "
                        "WHERE tenant_id=:tenant AND attempt_id=:id ORDER BY id"
                    ),
                    {"tenant": context.scope.tenant_id, "id": identity},
                )
            )
            .mappings()
            .all()
        )
        return Attempt(
            id=row["id"],
            workspace_id=row["workspace_id"],
            issuer=row["issuer"],
            environment=row["environment"],
            state=row["state"],
            expires_at=row["expires_at"],
            connection_hint=row["external_connection_id"] if row["state"] == "open" else None,
            accounts=[VerifiedAccount.model_validate(dict(a)) for a in accounts],
        )
    except DBAPIError as error:
        raise db_failure(error) from None


async def start(context: VerifiedTenantTransaction, value: Start, generation: str) -> Attempt:
    context.require_scope(context.scope)
    try:
        identity = (
            await context.session.execute(
                text("SELECT app.connector_start_mock(:workspace,:request,:nonce,:browser)"),
                {
                    "workspace": value.workspace_id,
                    "request": value.request_id,
                    "nonce": digest(value.nonce, "nonce"),
                    "browser": digest(generation, "browser"),
                },
            )
        ).scalar_one()
        return await current(context, identity, value.nonce, generation)
    except DBAPIError as error:
        raise db_failure(error) from None


async def complete(
    context: VerifiedTenantTransaction, identity: UUID, value: Callback, generation: str
) -> Attempt:
    context.require_scope(context.scope)
    # Read/verify only the expected server-owned Mock Profile/connection. An SDK
    # exit callback alone cannot add accounts or choose another adapter/Profile.
    before = await current(context, identity, value.nonce, generation)
    if before.state != "open":
        raise ConnectorFailure(409)
    if before.issuer != value.issuer or before.connection_hint != value.connection_id:
        raise ConnectorFailure(404)
    source = (
        await context.session.execute(
            text(
                "SELECT c.remote_uuid,p.external_id FROM app.connector_attempts a "
                "JOIN app.provider_profile_contexts c ON (c.tenant_id,c.id)=(a.tenant_id,a.context_id) "
                "JOIN app.provider_profiles p ON (p.tenant_id,p.id)=(c.tenant_id,c.profile_id) "
                "WHERE a.tenant_id=:tenant AND a.id=:id"
            ),
            {"tenant": context.scope.tenant_id, "id": identity},
        )
    ).one()
    receipt = await MockConnector().verify(
        source.remote_uuid, source.external_id, value.connection_id
    )
    if receipt is None:
        raise ConnectorFailure(404)
    try:
        await context.session.execute(
            text("SELECT app.connector_finish_mock(:id,:nonce,:browser,:connection)"),
            {
                "id": identity,
                "nonce": digest(value.nonce, "nonce"),
                "browser": digest(generation, "browser"),
                "connection": value.connection_id,
            },
        )
    except DBAPIError as error:
        raise db_failure(error) from None
    return await current(context, identity, value.nonce, generation)


async def cancel(
    context: VerifiedTenantTransaction, identity: UUID, nonce: str, generation: str
) -> None:
    context.require_scope(context.scope)
    try:
        await context.session.execute(
            text("SELECT app.connector_cancel(:id,:nonce,:browser)"),
            {
                "id": identity,
                "nonce": digest(nonce, "nonce"),
                "browser": digest(generation, "browser"),
            },
        )
    except DBAPIError as error:
        raise db_failure(error) from None
