"""Private tenant brand and minimized administrative activity."""

import json
import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, field_validator
from sqlalchemy import text

from fincopilot_api.contracts import ApiModel
from fincopilot_api.tenancy import VerifiedTenantTransaction

Version = Annotated[int, Field(strict=True, ge=1, le=2147483647)]
Proof = Annotated[str, Field(pattern="^[a-f0-9]{64}$", max_length=64)]
Name = Annotated[str, Field(min_length=1, max_length=100)]


class OrganizationSettings(ApiModel):
    tenant_id: UUID
    settings_version: Version
    proof: Proof
    display_name: Name
    logo_asset: Literal["orbit"] | None


class OrganizationSettingsChange(ApiModel):
    expected_version: Version
    proof: Proof
    display_name: Name
    logo_asset: Literal["orbit"] | None

    @field_validator("display_name")
    @classmethod
    def safe_name(cls, value: str) -> str:
        if (
            value != value.strip()
            or not any(c.isalnum() for c in value)
            or any(not c.isalnum() and c not in " &'’.,()-" for c in value)
            or re.search(r"\w\.\w", value)
        ):
            raise ValueError("Unsupported organization name")
        return value


class OrganizationEvent(ApiModel):
    actor_id: UUID
    recorded_at: AwareDatetime
    action: Literal[
        "membership.update",
        "settings.update",
        "invitation.issue",
        "invitation.resend",
        "invitation.cancel",
        "invitation.accept",
    ]
    fields: list[Literal["display_name", "logo_asset", "role", "active"]]
    revision: Version


class OrganizationActivity(ApiModel):
    tenant_id: UUID
    items: list[OrganizationEvent] = Field(max_length=25)
    next_offset: int | None


async def execute(
    ctx: VerifiedTenantTransaction,
    change: OrganizationSettingsChange | None = None,
    offset: int | None = None,
) -> OrganizationSettings | OrganizationActivity:
    ctx.require_scope(ctx.scope)
    command = {
        "tenant_version": ctx.scope.tenant_version,
        "membership_version": ctx.scope.membership_version,
        **(change.model_dump(mode="json") if change else {}),
    }
    value = await ctx.session.scalar(
        text("SELECT app.organization_admin(CAST(:command AS jsonb), CAST(:offset AS integer))"),
        {"command": json.dumps(command), "offset": offset},
    )
    view = (
        OrganizationActivity.model_validate(value)
        if offset is not None
        else OrganizationSettings.model_validate(value)
    )
    if view.tenant_id != ctx.scope.tenant_id:
        raise ValueError("Unexpected administrative scope")
    return view
