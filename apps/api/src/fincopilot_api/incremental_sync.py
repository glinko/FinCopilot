"""Owner-scoped enrollment and local refresh intent; no provider mutation."""

from uuid import UUID

from sqlalchemy import text

from fincopilot_api.tenancy import VerifiedTenantTransaction


async def enroll(
    context: VerifiedTenantTransaction,
    binding_id: UUID,
    principal_id: UUID,
    request_id: UUID,
    *,
    interval_seconds: int = 900,
) -> UUID:
    context.require_scope(context.scope)
    result = await context.session.scalar(
        text("SELECT app.incremental_enroll(:binding,:principal,:interval,:key)"),
        {
            "binding": binding_id,
            "principal": principal_id,
            "interval": interval_seconds,
            "key": request_id,
        },
    )
    if not isinstance(result, UUID):
        raise ValueError("Invalid polling identity")
    return result


async def request(context: VerifiedTenantTransaction, policy_id: UUID, request_id: UUID) -> int:
    context.require_scope(context.scope)
    result = await context.session.scalar(
        text("SELECT app.incremental_request(:id,:key)"), {"id": policy_id, "key": request_id}
    )
    if type(result) is not int:
        raise ValueError("Invalid refresh receipt")
    return result


async def status(context: VerifiedTenantTransaction, policy_id: UUID) -> dict[str, object]:
    context.require_scope(context.scope)
    result = await context.session.scalar(
        text("SELECT app.incremental_status(:id)"), {"id": policy_id}
    )
    if type(result) is not dict:
        raise ValueError("Invalid polling status")
    return result


async def stop(context: VerifiedTenantTransaction, policy_id: UUID) -> None:
    context.require_scope(context.scope)
    await context.session.execute(text("SELECT app.incremental_stop(:id)"), {"id": policy_id})
