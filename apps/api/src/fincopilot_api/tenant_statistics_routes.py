"""Closed aggregate read for the authorized synthetic tenant purpose only."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AwareDatetime, Field, ValidationError, model_validator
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
    tags=["operations-statistics"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 404, 409, 422, 503)},
)
Count = Annotated[int, Field(strict=True, ge=0, le=32000)]


class TenantMetrics(ApiModel):
    clients: Count
    previous_clients: Count
    new_clients: Count
    departed_clients: Count
    previous_new_clients: Count
    previous_departed_clients: Count
    active_7d: Count
    active_30d: Count
    onboarded: Count
    connected: Count
    fresh: Count
    success: Count
    error: Count
    cancel: Count
    accounts: Count
    personal: Count
    business: Count
    mixed: Count
    unknown_usage: Count

    @model_validator(mode="after")
    def consistent(self) -> "TenantMetrics":
        if (
            self.clients < 10
            or any(0 < n < 10 for n in self.model_dump().values())
            or self.clients != self.previous_clients + self.new_clients - self.departed_clients
            or self.accounts != self.personal + self.business + self.mixed + self.unknown_usage
            or self.active_7d > self.active_30d
            or self.fresh > self.connected
            or max(
                self.active_30d,
                self.connected,
                self.onboarded,
                self.success + self.cancel + self.error,
            )
            > self.clients
        ):
            raise ValueError("Invalid aggregate")
        return self


class TenantStatistics(ApiModel):
    tenant_id: UUID
    definition: Literal["synthetic-v1"]
    source: Literal["mock"]
    state: Literal["ready", "suppressed", "stale", "unavailable", "unknown", "partial"]
    as_of: AwareDatetime | None
    metrics: TenantMetrics | None

    @model_validator(mode="after")
    def minimized(self) -> "TenantStatistics":
        if (self.metrics is not None) != (self.state == "ready") or (self.as_of is None) != (
            self.state == "unavailable"
        ):
            raise ValueError("Unexpected disclosure")
        return self


@router.get(
    "/api/v1/operations/tenants/{tenant_id}/statistics", operation_id="read_tenant_statistics"
)
async def read_tenant_statistics(
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(require_principal)],
    tenant_id: UUID,
) -> TenantStatistics:
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    if request.query_params:
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            async with operations_context(locked.database, principal, "statistics_read", tenant_id):
                value = await locked.database.scalar(
                    text("SELECT app.read_tenant_statistics(:tenant)"), {"tenant": tenant_id}
                )
                result = TenantStatistics.model_validate(value)
                if result.tenant_id != tenant_id:
                    raise HTTPException(404)
                return result
    except (ManagementConflict, ManagementDenied, DBAPIError) as exc:
        raise closed(exc) from None
    except ValidationError:
        raise HTTPException(503) from None
