"""Closed presentation metadata. Calculations and global display choice live elsewhere."""

import json
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, StrictBool, field_validator, model_validator
from sqlalchemy import text

from fincopilot_api.contracts import ApiModel
from fincopilot_api.tenancy import VerifiedTenantTransaction

Counter = Annotated[int, Field(strict=True, ge=0, le=2147483647)]
Proof = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
Profile = Literal["tenant_admin", "statistics_analyst", "account_reviewer", "transaction_analyst"]
ToolKey = Literal[
    "admin_dashboard",
    "statistics_dashboard",
    "account_dashboard",
    "transaction_dashboard",
    "members",
    "dashboard_presets",
]


class DashboardWidget(ApiModel):
    key: Literal["financial_metrics", "safe_to_spend", "insights"]
    visible: StrictBool


class DashboardPreset(ApiModel):
    template: Literal["overview", "cash_focus", "review_focus", "custom"]
    density: Literal["standard", "compact"]
    widgets: list[DashboardWidget] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_template(self) -> "DashboardPreset":
        keys = [w.key for w in self.widgets]
        visible = [w.visible for w in self.widgets]
        if len(set(keys)) != 3 or not any(visible):
            raise ValueError("Choose distinct dashboard widgets and keep at least one visible")
        if self.template != "custom" and (
            keys != ["financial_metrics", "safe_to_spend", "insights"]
            or visible != [True, self.template != "review_focus", self.template != "cash_focus"]
        ):
            raise ValueError("Template does not match the catalog")
        return self


class DashboardPresetRevision(ApiModel):
    revision: Counter
    preset: DashboardPreset
    at: AwareDatetime


class DashboardPresetView(ApiModel):
    tenant_id: UUID
    revision: Counter
    draft_revision: Counter
    proof: Proof
    catalog_version: Literal[1]
    can_edit: StrictBool
    analytics_enabled: StrictBool
    fallback: StrictBool
    effective: DashboardPreset | None
    draft: DashboardPreset | None
    history: list[DashboardPresetRevision] = Field(max_length=25)


class DashboardPresetChange(ApiModel):
    action: Literal["save", "preview", "publish", "restore"]
    expected_revision: Counter
    draft_revision: Counter
    proof: Proof
    request_id: UUID
    preset: DashboardPreset | None = None
    restore_revision: Annotated[int, Field(strict=True, ge=1, le=2147483647)] | None = None

    @model_validator(mode="after")
    def validate_change(self) -> "DashboardPresetChange":
        if (self.action in ("save", "preview")) != (self.preset is not None) or (
            self.action == "restore"
        ) != (self.restore_revision is not None):
            raise ValueError("Unexpected preset fields")
        return self


class DashboardPresetResult(ApiModel):
    revision: Counter
    draft_revision: Counter
    preview: DashboardPreset | None
    expires_at: AwareDatetime | None


class DashboardTool(ApiModel):
    profile: Profile
    key: ToolKey
    available: StrictBool


class _Navigation(ApiModel):
    expanded: list[Profile] = Field(max_length=4)
    active_tool: ToolKey | None
    schema_version: Literal[1]

    @field_validator("schema_version", mode="before")
    @classmethod
    def strict_version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Unknown navigation schema")
        return value

    @field_validator("expanded")
    @classmethod
    def unique(cls, value: list[Profile]) -> list[Profile]:
        if len(set(value)) != len(value):
            raise ValueError("Duplicate group")
        return value


class DashboardNavigation(_Navigation):
    tenant_id: UUID
    revision: Counter
    proof: Proof
    tools: list[DashboardTool] = Field(max_length=6)


class DashboardNavigationChange(_Navigation):
    expected_revision: Counter
    proof: Proof
    request_id: UUID


async def execute(
    ctx: VerifiedTenantTransaction,
    navigation: bool,
    change: DashboardPresetChange | DashboardNavigationChange | None,
) -> DashboardNavigation | DashboardPresetResult | DashboardPresetView:
    ctx.require_scope(ctx.scope)
    command = change.model_dump(mode="json", exclude_none=not navigation) if change else {}
    value = await ctx.session.scalar(
        text("SELECT app.dashboard_contract(:navigation,CAST(:command AS jsonb))"),
        {"navigation": navigation, "command": json.dumps(command)},
    )
    if navigation:
        result = DashboardNavigation.model_validate(value)
        if result.tenant_id != ctx.scope.tenant_id:
            raise ValueError("Unexpected navigation scope")
        return result
    if change:
        return DashboardPresetResult.model_validate(value)
    view = DashboardPresetView.model_validate(value)
    if view.tenant_id != ctx.scope.tenant_id:
        raise ValueError("Unexpected preset scope")
    return view
