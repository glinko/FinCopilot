"""Purpose-specific synthetic consent; identity and source authority stay separate."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.contracts import ApiModel
from fincopilot_api.tenancy import TenantAccessDenied, VerifiedTenantTransaction

POLICY_VERSION = "phase0-synthetic-v1"
Purpose = Literal["financial_data", "synthetic_demo"]
FIELDS = "id,tenant_id,workspace_id,purpose,policy_version,revision,granted_at,revoked_at"


class Consent(ApiModel):
    id: UUID
    tenant_id: UUID
    workspace_id: UUID
    purpose: Purpose
    policy_version: str
    revision: int
    granted_at: datetime
    revoked_at: datetime | None


def validate_grant(purpose: str, policy_version: str) -> None:
    if purpose not in {"financial_data", "synthetic_demo"} or policy_version != POLICY_VERSION:
        raise FinancialValidation("Unsupported synthetic consent policy or purpose")


def check_context(context: VerifiedTenantTransaction) -> None:
    try:
        context.require_scope(context.scope)
    except TenantAccessDenied:
        raise FinancialAccessDenied("Consent access denied") from None


def database_error(error: DBAPIError) -> Exception:
    state = getattr(error.orig, "sqlstate", None)
    if state == "42501":
        return FinancialAccessDenied("Consent access denied")
    if state in {"40001", "23505", "40P01", "55P03", "57014"}:
        return FinancialConflict("Consent state unavailable")
    return FinancialValidation("Consent operation unavailable")


async def grant(
    context: VerifiedTenantTransaction, workspace_id: UUID, purpose: str, policy_version: str
) -> Consent:
    check_context(context)
    validate_grant(purpose, policy_version)
    try:
        async with context.session.begin_nested():
            identity = (
                await context.session.execute(
                    text("SELECT app.privacy_grant(:workspace,:purpose,:version)"),
                    {"workspace": workspace_id, "purpose": purpose, "version": policy_version},
                )
            ).scalar_one()
            row = (
                (
                    await context.session.execute(
                        text(
                            "SELECT "
                            + FIELDS
                            + " FROM app.consents WHERE tenant_id=:tenant AND id=:id AND grantor_user_id=:actor"
                        ),
                        {
                            "tenant": context.scope.tenant_id,
                            "id": identity,
                            "actor": context.scope.user_id,
                        },
                    )
                )
                .mappings()
                .one()
            )
            return Consent.model_validate(dict(row))
    except DBAPIError as error:
        raise database_error(error) from None


async def consent_page(
    context: VerifiedTenantTransaction, limit: int = 50, offset: int = 0
) -> tuple[list[Consent], bool]:
    check_context(context)
    if (
        type(limit) is not int
        or type(offset) is not int
        or not 1 <= limit <= 100
        or not 0 <= offset <= 10000
    ):
        raise FinancialValidation("Consent pagination exceeds bounds")
    rows = (
        (
            await context.session.execute(
                text(
                    "SELECT "
                    + FIELDS
                    + " FROM app.consents WHERE tenant_id=:tenant AND grantor_user_id=:actor "
                    "ORDER BY granted_at DESC,id LIMIT :limit OFFSET :offset"
                ),
                {
                    "tenant": context.scope.tenant_id,
                    "actor": context.scope.user_id,
                    "limit": limit + 1,
                    "offset": offset,
                },
            )
        )
        .mappings()
        .all()
    )
    return [Consent.model_validate(dict(row)) for row in rows[:limit]], len(rows) > limit


async def list_consents(
    context: VerifiedTenantTransaction, limit: int = 50, offset: int = 0
) -> list[Consent]:
    return (await consent_page(context, limit, offset))[0]


async def revoke(context: VerifiedTenantTransaction, consent_id: UUID) -> None:
    check_context(context)
    try:
        from fincopilot_api.privacy_lifecycle import contextual_revoke

        if await contextual_revoke(context, consent_id):
            return
        async with context.session.begin_nested():
            await context.session.execute(
                text("SELECT app.privacy_revoke(:id)"), {"id": consent_id}
            )
    except DBAPIError as error:
        raise database_error(error) from None


async def require_consent(
    context: VerifiedTenantTransaction, workspace_id: UUID, purpose: str = "financial_data"
) -> None:
    check_context(context)
    validate_grant(purpose, POLICY_VERSION)
    try:
        await context.session.execute(
            text("SELECT app.privacy_require_consent(:workspace,:purpose)"),
            {"workspace": workspace_id, "purpose": purpose},
        )
    except DBAPIError as error:
        raise database_error(error) from None
