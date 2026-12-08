"""Closed, payload-free privacy lifecycle contracts; no retention policy defaults."""

from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, model_validator

from fincopilot_api.contracts import ApiModel

PrivacyKind = Literal["export", "delete"]
StageName = Literal["processing", "local", "external", "backup"]
StageState = Literal["pending", "running", "confirmed", "not_applicable", "manual_action", "failed"]
JobState = Literal[
    "queued",
    "running",
    "waiting_external",
    "waiting_backup",
    "ready",
    "completed",
    "failed",
    "expired",
    "cancelled",
]
Reason = Literal[
    "queued",
    "processing_blocked",
    "working",
    "verified",
    "no_external_source",
    "external_not_activated",
    "backup_confirmation_required",
    "scope_conflict",
    "authority_changed",
    "storage_unavailable",
    "retry_required",
    "expired",
    "limit_exceeded",
    "none",
]


class WorkspacePrivacyScope(ApiModel):
    kind: Literal["workspace"]
    workspace_id: UUID


class ProjectionPrivacyScope(ApiModel):
    kind: Literal["business_projection"]
    projection_id: UUID


PrivacyScope = Annotated[
    WorkspacePrivacyScope | ProjectionPrivacyScope, Field(discriminator="kind")
]


class PrivacyAction(ApiModel):
    kind: PrivacyKind
    scope: PrivacyScope
    request_id: UUID

    @model_validator(mode="after")
    def only_source_owner_can_request_erasure(self) -> Self:
        if self.kind == "delete" and self.scope.kind != "workspace":
            raise ValueError("Source workspace required for deletion")
        return self


class StageReceipt(ApiModel):
    name: StageName
    state: StageState
    reason: Reason


class PrivacyJob(ApiModel):
    id: UUID
    tenant_id: UUID
    kind: PrivacyKind
    scope: PrivacyScope
    revision: int = Field(ge=1, le=2147483647, strict=True)
    status: JobState
    stages: list[StageReceipt] = Field(min_length=4, max_length=4)
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None

    @model_validator(mode="after")
    def unique_complete_stage_inventory(self) -> Self:
        if {stage.name for stage in self.stages} != {"processing", "local", "external", "backup"}:
            raise ValueError("Incomplete privacy stage inventory")
        return self


class PrivacyJobPage(ApiModel):
    tenant_id: UUID
    items: list[PrivacyJob] = Field(max_length=25)
    next_offset: int | None = Field(ge=0, le=10000)


def deletion_status(stages: tuple[StageReceipt, ...]) -> JobState:
    """No local success can manufacture external or backup confirmation."""
    if len(stages) != 4 or {stage.name for stage in stages} != {
        "processing",
        "local",
        "external",
        "backup",
    }:
        raise ValueError("Incomplete privacy stage inventory")
    values = {stage.name: stage.state for stage in stages}
    if "failed" in values.values():
        return "failed"
    verified = {"confirmed", "not_applicable"}
    if values["processing"] not in verified or values["local"] not in verified:
        return "running"
    if values["external"] not in verified:
        return "waiting_external"
    if values["backup"] not in verified:
        return "waiting_backup"
    return "completed"
