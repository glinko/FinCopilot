"""Private organization settings, separate from publication and financial scopes."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy.exc import DBAPIError

from fincopilot_api import organization_settings as admin
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.public_brand_routes import closed
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1",
    tags=["organization-settings"],
    responses={n: {"model": ErrorEnvelope} for n in (400, 401, 403, 404, 409, 422, 503)},
)


async def _perform(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    change: admin.OrganizationSettingsChange | None = None,
    offset: int | None = None,
) -> ApiModel:
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    if request.query_params and (
        offset is None
        or set(request.query_params) != {"offset"}
        or request.query_params.getlist("offset") != [str(offset)]
    ):
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    try:
        async with browser_tenant_transaction(request, principal, tenant) as ctx:
            return await admin.execute(ctx, change, offset)
    except TenantAccessDenied:
        raise HTTPException(404) from None
    except DBAPIError as error:
        raise closed(error) from None
    except ValueError:
        raise HTTPException(503) from None


@router.get(
    "/organization-settings",
    response_model=admin.OrganizationSettings,
    operation_id="read_organization_settings",
)
async def read(
    request: Request, response: Response, principal: CurrentUser, tenant: SelectedTenant
) -> ApiModel:
    return await _perform(request, response, principal, tenant)


@router.post(
    "/organization-settings",
    response_model=admin.OrganizationSettings,
    operation_id="change_organization_settings",
)
async def change(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: admin.OrganizationSettingsChange,
) -> ApiModel:
    return await _perform(request, response, principal, tenant, change=value)


@router.get(
    "/organization-activity",
    response_model=admin.OrganizationActivity,
    operation_id="read_organization_activity",
)
async def activity(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> ApiModel:
    return await _perform(request, response, principal, tenant, offset=offset)
