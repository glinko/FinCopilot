"""Scoped incident workflow, separate from technical telemetry and financial access."""

import json
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AwareDatetime, Field, ValidationError, field_validator, model_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.browser_tenants import locked_session
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.operations import operations_context
from fincopilot_api.platform_management import ManagementConflict, ManagementDenied
from fincopilot_api.public_brand_routes import closed, generation
from fincopilot_api.sessions import require_principal

router = APIRouter(
    prefix="/api/v1/operations",
    tags=["incidents"],
    responses={n: {"model": ErrorEnvelope} for n in (400, 401, 403, 404, 409, 422, 503)},
)
Current = Annotated[Principal, Depends(require_principal)]
Code = Literal["tenant_availability", "restore_review"]
Note = Literal["investigating", "waiting", "reviewed"]
Transition = Literal["assign", "unassign", "start", "acknowledge", "note", "resolve", "reopen"]
Revision = Annotated[int, Field(strict=True, ge=0, le=2147483647)]
Proof = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class IncidentChange(ApiModel):
    tenant_id: UUID | None
    code: Code
    action: Transition | Literal["remind", "cancel"]
    expected_revision: Revision
    proof: Proof
    note: Note | None = None
    assignee_id: UUID | None = None
    due_at: AwareDatetime | None = None

    @field_validator("due_at", mode="before")
    @classmethod
    def explicit_zone(cls, value: object) -> object:
        if value is not None and (not isinstance(value, str) or "T" not in value):
            raise ValueError("Use an explicit timezone")
        return value

    @model_validator(mode="after")
    def fields_match(self) -> "IncidentChange":
        if (self.tenant_id is not None) != (self.code == "tenant_availability"):
            raise ValueError("Inconsistent incident scope")
        for action, field in [("note", "note"), ("assign", "assignee_id"), ("remind", "due_at")]:
            if (self.action == action) != (getattr(self, field) is not None):
                raise ValueError("Incorrect incident parameters")
        return self


class IncidentEvent(ApiModel):
    revision: Revision
    actor_id: UUID
    at: AwareDatetime
    action: Transition
    assignee_id: UUID | None
    note: Note | None


class Incident(ApiModel):
    code: Code
    state: Literal["open", "acknowledged", "in_progress", "resolved"]
    severity: Literal["warning", "critical"]
    source: Literal["healthy", "failing", "unknown"]
    revision: Revision
    proof: Proof
    assignee_id: UUID | None
    reassign: bool
    due_at: AwareDatetime | None
    history: list[IncidentEvent] = Field(max_length=20)


class IncidentResponder(ApiModel):
    id: UUID
    me: bool


class IncidentQueue(ApiModel):
    server_now: AwareDatetime
    items: list[Incident] = Field(max_length=1)
    responders: list[IncidentResponder] = Field(max_length=100)
    can_write: bool


async def _queue(
    request: Request,
    response: Response,
    principal: Principal,
    tenant: UUID | None,
    change: IncidentChange | None,
) -> IncidentQueue:
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    if request.query_params and (
        change
        or list(request.query_params.keys()) != ["tenant_id"]
        or len(request.query_params.multi_items()) != 1
    ):
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            if change:
                locked.store.check_csrf(request, locked.data)
            async with operations_context(
                locked.database, principal, "finding_read" if tenant else "incident_read", tenant
            ):
                value = change.model_dump(mode="json", exclude_none=True) if change else {}
                value["tenant_id"] = str(tenant) if tenant else None
                row = await locked.database.scalar(
                    text("SELECT app.incident_queue(CAST(:value AS jsonb))"),
                    {"value": json.dumps(value)},
                )
                result = IncidentQueue.model_validate(row)
                if change and not result.items:
                    raise ManagementConflict("Incident changed")
                return result
    except ValidationError:
        raise HTTPException(503) from None
    except (DBAPIError, ManagementDenied, ManagementConflict) as error:
        raise closed(error) from None


@router.get("/incidents", operation_id="read_incident_queue")
async def read(
    request: Request, response: Response, principal: Current, tenant_id: UUID | None = None
) -> IncidentQueue:
    return await _queue(request, response, principal, tenant_id, None)


@router.post("/incidents", operation_id="change_incident")
async def change(
    request: Request, response: Response, principal: Current, value: IncidentChange
) -> Incident:
    return (await _queue(request, response, principal, value.tenant_id, value)).items[0]
