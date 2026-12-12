"""Minimal selected-tenant membership administration; no financial authority."""

import json
from uuid import UUID

from pydantic import Field, StrictBool

from fincopilot_api.analytics_scope import scalar
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.tenancy import TenantRole, VerifiedTenantTransaction


class TenantMember(ApiModel):
    tenant_id: UUID
    user_id: UUID
    role: TenantRole
    active: StrictBool
    version: int = Field(ge=1, le=2147483647, strict=True)


class TenantMemberPage(ApiModel):
    tenant_id: UUID
    items: list[TenantMember] = Field(max_length=25)
    limit: int = Field(ge=1, le=25, strict=True)
    offset: int = Field(ge=0, le=10000, strict=True)
    has_more: StrictBool


class TenantMemberUpdate(ApiModel):
    expected_version: int = Field(ge=1, le=2147483646, strict=True)
    role: TenantRole
    active: StrictBool
    idempotency_key: UUID


class TenantMemberAudit(ApiModel):
    id: UUID
    actor_id: UUID
    user_id: UUID
    previous_role: TenantRole
    role: TenantRole
    previous_active: StrictBool
    active: StrictBool
    previous_version: int = Field(ge=1, le=2147483647, strict=True)
    version: int = Field(ge=1, le=2147483647, strict=True)
    recorded_at: UtcDatetime


class TenantMemberAuditPage(ApiModel):
    tenant_id: UUID
    items: list[TenantMemberAudit] = Field(max_length=25)
    limit: int = Field(ge=1, le=25, strict=True)
    offset: int = Field(ge=0, le=10000, strict=True)
    has_more: StrictBool


def _payload(context: VerifiedTenantTransaction, **values: object) -> str:
    context.require_scope(context.scope)
    return json.dumps(
        {
            "tenant_version": context.scope.tenant_version,
            "membership_version": context.scope.membership_version,
            **values,
        }
    )


async def read_members(
    context: VerifiedTenantTransaction, *, limit: int = 25, offset: int = 0
) -> TenantMemberPage:
    return TenantMemberPage.model_validate(
        await scalar(
            context,
            "SELECT app.tenant_members_read(CAST(:value AS jsonb))",
            {"value": _payload(context, limit=limit, offset=offset)},
        )
    )


async def read_member(context: VerifiedTenantTransaction, user_id: UUID) -> TenantMember:
    return TenantMember.model_validate(
        await scalar(
            context,
            "SELECT app.tenant_members_read(CAST(:value AS jsonb))",
            {"value": _payload(context, user_id=str(user_id))},
        )
    )


async def change_member(
    context: VerifiedTenantTransaction, user_id: UUID, value: TenantMemberUpdate
) -> TenantMember:
    return TenantMember.model_validate(
        await scalar(
            context,
            "SELECT app.tenant_members_change(CAST(:value AS jsonb))",
            {"value": _payload(context, user_id=str(user_id), **value.model_dump(mode="json"))},
        )
    )


async def read_audit(
    context: VerifiedTenantTransaction, *, limit: int = 25, offset: int = 0
) -> TenantMemberAuditPage:
    return TenantMemberAuditPage.model_validate(
        await scalar(
            context,
            "SELECT app.tenant_members_audit(CAST(:value AS jsonb))",
            {"value": _payload(context, limit=limit, offset=offset)},
        )
    )
