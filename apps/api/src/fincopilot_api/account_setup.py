"""Account metadata setup; provider receipts, ownership and designation are separate."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.connectors import ConnectorFailure, ConnectorModel, Proof, db_failure, digest
from fincopilot_api.contracts import UtcDatetime
from fincopilot_api.tenancy import VerifiedTenantTransaction

Designation = Literal["personal", "household", "business", "mixed", "unknown"]


class DiscoverAccounts(ConnectorModel):
    issuer: Literal["mock", "quiltt"]
    nonce: Proof


class DiscoveredAccount(ConnectorModel):
    stage_id: UUID
    account_id: UUID | None
    state: Literal["imported", "needs_review"]


class DiscoveryResult(ConnectorModel):
    items: list[DiscoveredAccount]


class DesignationWrite(ConnectorModel):
    expected_revision: Annotated[int, Field(strict=True, ge=0, le=2_147_483_646)]
    designation: Designation
    target_workspace_id: UUID | None = None


class DesignationView(ConnectorModel):
    id: UUID
    tenant_id: UUID
    account_id: UUID
    source_workspace_id: UUID
    revision: int
    designation: Designation
    target_workspace_id: UUID | None
    recorded_at: UtcDatetime


async def discover(
    context: VerifiedTenantTransaction, attempt: UUID, value: DiscoverAccounts, generation: str
) -> DiscoveryResult:
    context.require_scope(context.scope)
    try:
        rows = (
            (
                await context.session.execute(
                    text("SELECT * FROM app.account_discover(:issuer,:id,:nonce,:browser)"),
                    {
                        "issuer": value.issuer,
                        "id": attempt,
                        "nonce": digest(value.nonce, "nonce"),
                        "browser": digest(generation, "browser"),
                    },
                )
            )
            .mappings()
            .all()
        )
        return DiscoveryResult(items=[DiscoveredAccount.model_validate(dict(row)) for row in rows])
    except DBAPIError as error:
        raise db_failure(error) from None


async def designate(
    context: VerifiedTenantTransaction, account: UUID, value: DesignationWrite
) -> DesignationView:
    context.require_scope(context.scope)
    try:
        identity = (
            await context.session.execute(
                text("SELECT app.account_designate(:account,:revision,:designation,:target)"),
                {
                    "account": account,
                    "revision": value.expected_revision,
                    "designation": value.designation,
                    "target": value.target_workspace_id,
                },
            )
        ).scalar_one()
        row = (
            (
                await context.session.execute(
                    text(
                        "SELECT id,tenant_id,account_id,source_workspace_id,revision,designation,"
                        "target_workspace_id,recorded_at FROM app.account_designations WHERE tenant_id=:tenant AND id=:id"
                    ),
                    {"tenant": context.scope.tenant_id, "id": identity},
                )
            )
            .mappings()
            .one()
        )
        return DesignationView.model_validate(dict(row))
    except DBAPIError as error:
        if getattr(error.orig, "sqlstate", None) == "23514":
            raise ConnectorFailure(422) from None
        raise db_failure(error) from None


async def current_designation(
    context: VerifiedTenantTransaction, account: UUID
) -> DesignationView | None:
    context.require_scope(context.scope)
    visible = (
        await context.session.execute(
            text("SELECT id FROM app.accounts WHERE tenant_id=:tenant AND id=:account"),
            {"tenant": context.scope.tenant_id, "account": account},
        )
    ).scalar_one_or_none()
    if visible is None:
        raise ConnectorFailure(404)
    row = (
        (
            await context.session.execute(
                text(
                    "SELECT id,tenant_id,account_id,source_workspace_id,revision,designation,"
                    "target_workspace_id,recorded_at FROM app.account_designations "
                    "WHERE tenant_id=:tenant AND account_id=:account ORDER BY revision DESC LIMIT 1"
                ),
                {"tenant": context.scope.tenant_id, "account": account},
            )
        )
        .mappings()
        .one_or_none()
    )
    return None if row is None else DesignationView.model_validate(dict(row))
