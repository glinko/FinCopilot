"""P2-48. Tenant registry and personal operator views, independent of financial scope."""

import json
from typing import Annotated, Literal, Self, TypeVar
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    Field,
    StrictBool,
    ValidationError,
    field_validator,
    model_validator,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fincopilot_api import platform_management
from fincopilot_api.contracts import ApiModel
from fincopilot_api.identity import Principal
from fincopilot_api.identity_enrollment import ManagementCapability, ManagementScope
from fincopilot_api.public_brand import Revision, Slug

Status = Literal["draft", "active", "suspended", "archived"]
StatusFilter = Literal["all", "draft", "active", "suspended", "archived"]
Sort = Literal["name", "newest"]
PreferenceRevision = Annotated[int, Field(strict=True, ge=0, le=2147483647)]


def _plain(value: str) -> str:
    if value != value.strip() or not value.isprintable() or "<" in value or ">" in value:
        raise ValueError("Invalid platform label")
    return value


Search = Annotated[str, Field(max_length=64), AfterValidator(_plain)]
Label = Annotated[str, Field(min_length=1, max_length=40), AfterValidator(_plain)]


class PlatformTenantQuery(ApiModel):
    q: Search = ""
    status: StatusFilter = "all"
    sort: Sort = "name"
    offset: int = Field(default=0, ge=0, le=10000)


class PlatformTenant(ApiModel):
    tenant_id: UUID
    slug: Slug
    # Existing tenants support names up to 100 characters, new drafts use 80.
    display_name: str = Field(min_length=1, max_length=100)
    status: Status
    revision: Revision
    bootstrap_id: UUID | None
    bootstrap_expires_at: AwareDatetime | None
    has_admin: StrictBool

    @model_validator(mode="after")
    def consistent_invitation(self) -> Self:
        if (self.bootstrap_id is None) != (self.bootstrap_expires_at is None):
            raise ValueError("Incomplete invitation")
        if self.bootstrap_id is not None and (self.status != "draft" or self.has_admin):
            raise ValueError("Unexpected invitation")
        return self


class PlatformTenantPage(ApiModel):
    items: list[PlatformTenant] = Field(max_length=25)
    next_offset: Annotated[int, Field(strict=True, ge=1, le=10000)] | None


class PlatformTenantCreate(ApiModel):
    request_id: UUID
    slug: Slug
    display_name: Annotated[str, Field(min_length=1, max_length=80), AfterValidator(_plain)]


class _Confirmation(ApiModel):
    request_id: UUID
    confirmed: Literal[True]

    @field_validator("confirmed", mode="before")
    @classmethod
    def explicit(cls, value: object) -> object:
        if value is not True:
            raise ValueError("Confirmation required")
        return value


class PlatformLifecycleChange(_Confirmation):
    action: Literal["suspend", "archive", "reactivate"]
    expected_revision: Revision
    reason: Literal["security", "maintenance", "customer_request", "recovery"]


class FirstAdminIssue(ApiModel):
    request_id: UUID
    expected_revision: Revision
    recipient_subject: str = Field(pattern=r"^[!-~]{1,255}$", repr=False)


class FirstAdminRevoke(ApiModel):
    request_id: UUID
    expected_revision: Revision
    invitation_id: UUID


class FirstAdminAccept(_Confirmation):
    pass


class FirstAdminInvitation(ApiModel):
    invitation_id: UUID
    tenant_id: UUID
    display_name: str = Field(min_length=1, max_length=100)
    expires_at: AwareDatetime


class FirstAdminInbox(ApiModel):
    items: list[FirstAdminInvitation] = Field(max_length=25)


class PlatformSavedView(ApiModel):
    schema_version: Literal[1]
    name: Label
    q: Search
    status: StatusFilter
    sort: Sort

    @field_validator("schema_version", mode="before")
    @classmethod
    def version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Unsupported view version")
        return value


class _Preferences(ApiModel):
    pinned_tenant_ids: list[UUID] = Field(max_length=20)
    saved_views: list[PlatformSavedView] = Field(max_length=10)

    @model_validator(mode="after")
    def distinct(self) -> Self:
        if len(set(self.pinned_tenant_ids)) != len(self.pinned_tenant_ids) or len(
            {v.name.lower() for v in self.saved_views}
        ) != len(self.saved_views):
            raise ValueError("Duplicate pins or views")
        return self


class PlatformPreferences(_Preferences):
    revision: PreferenceRevision
    incompatible_views: int = Field(strict=True, ge=0, le=10)


class SavePlatformPreferences(_Preferences):
    request_id: UUID
    expected_revision: PreferenceRevision


_CAPABILITIES: dict[str, ManagementCapability] = {
    "list": "registry_read",
    "detail": "registry_read",
    "preferences": "registry_read",
    "save_preferences": "registry_read",
    "create": "tenant_lifecycle",
    "suspend": "tenant_lifecycle",
    "archive": "tenant_lifecycle",
    "reactivate": "tenant_lifecycle",
    "issue": "first_admin_bootstrap",
    "revoke": "first_admin_bootstrap",
}

Result = TypeVar("Result", bound=ApiModel)


async def call(
    database: AsyncSession,
    principal: Principal,
    action: str,
    result_type: type[Result],
    value: ApiModel | None = None,
    *,
    tenant_id: UUID | None = None,
    invitation_id: UUID | None = None,
) -> Result:
    """Resolve operator proof inside the lock. Recipients only act as their own principal."""
    if not database.in_transaction():
        raise platform_management.ManagementDenied
    data = value.model_dump(mode="json") if value is not None else {}
    if (
        data.get("action", action) != action
        or {"grant_id", "grant_revision", "tenant_id"} & data.keys()
    ):
        raise platform_management.ManagementDenied
    data["action"] = action
    if tenant_id is not None:
        data["tenant_id"] = str(tenant_id)
    if invitation_id is not None:
        data["invitation_id"] = str(invitation_id)

    async def execute() -> Result:
        row = await database.scalar(
            text("SELECT app.platform_tenants(CAST(:value AS jsonb))"), {"value": json.dumps(data)}
        )
        try:
            result = result_type.model_validate(row)
        except ValidationError:
            raise platform_management.ManagementDenied from None
        if (
            tenant_id is not None
            and isinstance(result, PlatformTenant)
            and result.tenant_id != tenant_id
        ):
            raise platform_management.ManagementDenied
        return result

    if action in ("inbox", "accept"):
        await database.execute(
            text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(principal.id)}
        )
        return await execute()
    if action not in _CAPABILITIES:
        raise platform_management.ManagementDenied
    scope = ManagementScope(capability=_CAPABILITIES[action], scope_kind="platform")
    async with platform_management.management_context(database, principal, scope) as context:
        proof = platform_management.read_context(context)
        data.update(grant_id=str(proof.grant_id), grant_revision=proof.revision)
        return await execute()
