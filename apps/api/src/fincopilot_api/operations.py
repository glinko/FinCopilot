"""Verify a single operations capability in the caller's locked session."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID

from pydantic import ConfigDict, Field, ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from fincopilot_api.contracts import ApiModel
from fincopilot_api.identity import Principal
from fincopilot_api.platform_management import ManagementConflict, ManagementDenied

Capability = Literal[
    "statistics_read",
    "technical_read",
    "incident_read",
    "incident_write",
    "finding_read",
    "finding_write",
]


class OperationsProof(ApiModel):
    """Internal receipt only. Never treat this as authorization outside its transaction."""

    model_config = ConfigDict(frozen=True)
    grant_id: UUID
    revision: int = Field(ge=1, le=2147483647, strict=True)
    capability: Capability
    scope_kind: Literal["tenant", "platform"]
    tenant_id: UUID | None


@asynccontextmanager
async def operations_context(
    database: AsyncSession,
    principal: Principal,
    capability: Capability,
    tenant_id: UUID | None = None,
) -> AsyncIterator[OperationsProof]:
    if not database.in_transaction():
        raise ManagementDenied("Operations context unavailable")
    target = {
        "capability": capability,
        "scope_kind": "tenant" if tenant_id else "platform",
        "tenant_id": str(tenant_id) if tenant_id else None,
    }

    async def verify() -> OperationsProof:
        row = await database.scalar(
            text("SELECT app.operations_context(CAST(:scope AS jsonb))"),
            {"scope": json.dumps(target)},
        )
        try:
            proof = OperationsProof.model_validate(row)
        except ValidationError:
            raise ManagementDenied("Operations context unavailable") from None
        if proof.model_dump(mode="json", exclude={"grant_id", "revision"}) != target:
            raise ManagementDenied("Operations context unavailable")
        return proof

    transaction = database.get_transaction()
    try:
        await database.execute(
            text("SELECT set_config('fincopilot.user_id',:actor,true)"),
            {"actor": str(principal.id)},
        )
        proof = await verify()
        yield proof
        if database.get_transaction() is not transaction or await verify() != proof:
            raise ManagementConflict("Operations authority changed")
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise ManagementDenied("Operations context unavailable") from None
        if state == "40001":
            raise ManagementConflict("Operations authority changed") from None
        raise
