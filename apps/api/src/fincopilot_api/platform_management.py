"""Transaction-bound manual management capability verification, separate from finance."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field

from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from fincopilot_api.identity import Principal
from fincopilot_api.identity_enrollment import ManagementProof, ManagementScope


class ManagementDenied(Exception):
    pass


class ManagementConflict(Exception):
    pass


@dataclass
class _Lifetime:
    active: bool = True


@dataclass(frozen=True)
class VerifiedManagementTransaction:
    session: AsyncSession
    proof: ManagementProof
    _lifetime: _Lifetime = field(repr=False)

    def require_scope(self, proof: ManagementProof) -> None:
        if not self._lifetime.active or not self.session.in_transaction() or proof != self.proof:
            raise ManagementDenied("Management context is unavailable")


async def _read_proof(session: AsyncSession, scope: ManagementScope) -> ManagementProof:
    row = await session.scalar(
        text("SELECT app.platform_management_context(CAST(:value AS jsonb))"),
        {"value": json.dumps(scope.model_dump(mode="json"))},
    )
    try:
        proof = ManagementProof.model_validate(row)
    except ValidationError:
        raise ManagementDenied("Management context is unavailable") from None
    if ManagementScope.model_validate(proof.model_dump(exclude={"grant_id", "revision"})) != scope:
        raise ManagementDenied("Management context is unavailable")
    return proof


@asynccontextmanager
async def management_context(
    session: AsyncSession, principal: Principal, scope: ManagementScope
) -> AsyncIterator[VerifiedManagementTransaction]:
    if not session.in_transaction():
        raise ManagementDenied("Management context is unavailable")
    lifetime = _Lifetime()
    try:
        await session.execute(
            text("SELECT set_config('fincopilot.user_id',:id,true)"),
            {"id": str(principal.id)},
        )
        proof = await _read_proof(session, scope)
        context = VerifiedManagementTransaction(session, proof, lifetime)
        yield context
        context.require_scope(proof)
        if await _read_proof(session, scope) != proof:
            raise ManagementConflict("Management authority changed")
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise ManagementDenied("Management context is unavailable") from None
        if state == "40001":
            raise ManagementConflict("Management authority changed") from None
        raise
    finally:
        lifetime.active = False


def read_context(context: VerifiedManagementTransaction) -> ManagementProof:
    context.require_scope(context.proof)
    return context.proof
