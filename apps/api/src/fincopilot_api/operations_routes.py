"""A fixed API process observation. Never proxy the private metrics listener."""

import math
import time
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from prometheus_client import Gauge
from sqlalchemy.exc import DBAPIError

from fincopilot_api import platform_tenants
from fincopilot_api.browser_tenants import locked_session
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.operations import operations_context
from fincopilot_api.platform_management import ManagementConflict, ManagementDenied
from fincopilot_api.provider_usage import OPERATIONS
from fincopilot_api.public_brand_routes import closed, generation
from fincopilot_api.sessions import require_principal
from fincopilot_api.telemetry.metrics import Telemetry

router = APIRouter(
    tags=["operations"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 403, 404, 409, 503)},
)

Observation = Literal["ready", "unavailable", "stale", "unknown"]


class TechnicalStatus(ApiModel):
    """Last API readiness observations and cumulative in-process denial presence."""

    environment: Literal["development"] = "development"
    service: Literal["api"] = "api"
    database: Observation
    cache: Observation
    identity: Observation
    privacy: Observation
    worker: Literal["unknown"] = "unknown"
    broker: Literal["unknown"] = "unknown"
    process_budget_denials: Literal["observed", "unknown"]


def project_technical(telemetry: Telemetry, now: float) -> TechnicalStatus:
    # Query these specific gauges only. Do not iterate the registry, render
    # metric families, forward labels, query provider records or run probes.
    def sample_of(gauge: Gauge, metric_name: str, dependency: str) -> float:
        return next(
            point.value
            for metric in gauge.collect()
            for point in metric.samples
            if point.name == metric_name
            and point.labels == {"service": "api", "dependency": dependency}
        )

    def state(name: str) -> Observation:
        try:
            stamp = sample_of(
                telemetry.checked, "fincopilot_dependency_checked_timestamp_seconds", name
            )
            value = sample_of(telemetry.dependencies, "fincopilot_dependency_state", name)
            if (
                not math.isfinite(stamp)
                or not math.isfinite(now)
                or stamp <= 0
                or stamp > now
                or stamp
                != sample_of(
                    telemetry.checked, "fincopilot_dependency_checked_timestamp_seconds", name
                )
                or value not in (0, 1)
            ):
                return "unknown"
            if now - stamp > 60:
                return "stale"
            return "ready" if value == 1 else "unavailable"
        except Exception:
            return "unknown"

    def budget() -> Literal["observed", "unknown"]:
        try:
            for metric in telemetry.budget_denials.collect():
                for sample in metric.samples:
                    if (
                        sample.name == "fincopilot_provider_budget_denials_total"
                        and set(sample.labels) == {"operation"}
                        and sample.labels["operation"] in OPERATIONS
                        and math.isfinite(sample.value)
                        and sample.value >= 1
                    ):
                        return "observed"
        except Exception:
            pass
        return "unknown"

    return TechnicalStatus(
        database=state("database"),
        cache=state("cache"),
        identity=state("identity"),
        privacy=state("privacy"),
        process_budget_denials=budget(),
    )


@router.get("/api/v1/operations/status", operation_id="read_technical_status")
async def status(
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(require_principal)],
) -> TechnicalStatus:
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
            async with operations_context(locked.database, principal, "technical_read"):
                return project_technical(request.app.state.telemetry, time.time())
    except (DBAPIError, ManagementDenied, ManagementConflict) as exc:
        raise closed(exc) from None


class TechnicalTenant(ApiModel):
    display_name: str
    status: platform_tenants.Status
    technical_condition: Literal["healthy", "failing", "unknown"]


@router.get("/api/v1/operations/tenant", operation_id="read_technical_tenant")
async def technical_tenant(
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(require_principal)],
    tenant_id: UUID,
) -> TechnicalTenant:
    """Expose lifecycle availability only to a separately authorized operator."""
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    if len(request.query_params.multi_items()) != 1:
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            async with (
                operations_context(locked.database, principal, "technical_read"),
                operations_context(locked.database, principal, "finding_read", tenant_id),
            ):
                tenant = await platform_tenants.call(
                    locked.database,
                    principal,
                    "detail",
                    platform_tenants.PlatformTenant,
                    tenant_id=tenant_id,
                )
                return TechnicalTenant(
                    display_name=tenant.display_name,
                    status=tenant.status,
                    technical_condition="healthy" if tenant.status == "active" else "failing",
                )
    except (DBAPIError, ManagementDenied, ManagementConflict) as exc:
        raise closed(exc) from None
