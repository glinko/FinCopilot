"""Browser-only, tenant-scoped preset and profile preferences."""

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy.exc import DBAPIError

from fincopilot_api import dashboard_presets as presets
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.public_brand_routes import closed
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/dashboard-presets",
    tags=["dashboard-presets"],
    responses={n: {"model": ErrorEnvelope} for n in (400, 401, 403, 404, 409, 422, 503)},
)


async def _perform(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    navigation: bool = False,
    change: presets.DashboardPresetChange | presets.DashboardNavigationChange | None = None,
) -> ApiModel:
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    if request.query_params:
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    try:
        async with browser_tenant_transaction(request, principal, tenant) as ctx:
            return await presets.execute(ctx, navigation, change)
    except TenantAccessDenied:
        raise HTTPException(404) from None
    except DBAPIError as error:
        raise closed(error) from None
    except ValueError:
        raise HTTPException(503) from None


@router.get("", response_model=presets.DashboardPresetView, operation_id="read_dashboard_presets")
async def read(
    request: Request, response: Response, principal: CurrentUser, tenant: SelectedTenant
) -> ApiModel:
    return await _perform(request, response, principal, tenant)


@router.post(
    "", response_model=presets.DashboardPresetResult, operation_id="change_dashboard_presets"
)
async def change(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: presets.DashboardPresetChange,
) -> ApiModel:
    return await _perform(request, response, principal, tenant, change=value)


@router.get(
    "/navigation",
    response_model=presets.DashboardNavigation,
    operation_id="read_dashboard_navigation",
)
async def navigation(
    request: Request, response: Response, principal: CurrentUser, tenant: SelectedTenant
) -> ApiModel:
    return await _perform(request, response, principal, tenant, True)


@router.post(
    "/navigation",
    response_model=presets.DashboardNavigation,
    operation_id="save_dashboard_navigation",
)
async def save_navigation(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: presets.DashboardNavigationChange,
) -> ApiModel:
    return await _perform(request, response, principal, tenant, True, value)
