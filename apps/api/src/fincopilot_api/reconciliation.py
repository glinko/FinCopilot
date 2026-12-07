"""Owner-confirmed identity and selection of immutable observed bank versions."""

from typing import Literal
from uuid import UUID

from sqlalchemy import text

from fincopilot_api.finance import call
from fincopilot_api.tenancy import VerifiedTenantTransaction


async def candidates(
    context: VerifiedTenantTransaction, binding_id: UUID, limit: int = 50, offset: int = 0
) -> list[dict[str, object]]:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.reconciliation_candidates(:binding,:limit,:offset)"),
        {"binding": binding_id, "limit": limit, "offset": offset},
    )
    if not isinstance(value, list):
        raise ValueError("Invalid reconciliation result")
    return value


async def link_accounts(
    context: VerifiedTenantTransaction,
    binding_id: UUID,
    account_id: UUID,
    canonical_binding_id: UUID,
    canonical_account_id: UUID,
    request_id: UUID,
) -> UUID:
    return await call(
        context,
        "SELECT app.reconciliation_link_accounts(:binding,:account,:canonical_binding,:canonical,:key)",
        {
            "binding": binding_id,
            "account": account_id,
            "canonical_binding": canonical_binding_id,
            "canonical": canonical_account_id,
            "key": request_id,
        },
    )


async def choose_source(
    context: VerifiedTenantTransaction,
    binding_id: UUID,
    canonical_account_id: UUID,
    expected_revision: int,
    request_id: UUID,
) -> UUID:
    return await call(
        context,
        "SELECT app.reconciliation_choose_source(:binding,:account,:expected,:key)",
        {
            "binding": binding_id,
            "account": canonical_account_id,
            "expected": expected_revision,
            "key": request_id,
        },
    )


async def apply(
    context: VerifiedTenantTransaction,
    observation_id: UUID,
    canonical_binding_id: UUID,
    transaction_id: UUID,
    expected_source_revision: int,
    operation: Literal["revise", "remove", "pending_posted", "same_transaction"],
    request_id: UUID,
) -> UUID:
    return await call(
        context,
        "SELECT app.reconciliation_apply(:observation,:binding,:transaction,:expected,:operation,:key)",
        {
            "observation": observation_id,
            "binding": canonical_binding_id,
            "transaction": transaction_id,
            "expected": expected_source_revision,
            "operation": operation,
            "key": request_id,
        },
    )
