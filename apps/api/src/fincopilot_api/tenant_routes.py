from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request

from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_api.tenancy import (
    TenantAccessDenied,
    TenantConfiguration,
    TenantList,
    eligible_tenants,
    read_configuration,
)

router = APIRouter(prefix="/api/v1/tenants", tags=["tenant-metadata"],
    responses={status: {"model": ErrorEnvelope} for status in (401, 404, 422, 500, 503)})
CurrentUser = Annotated[Principal, Depends(require_principal)]


@router.get("", response_model=TenantList, operation_id="list_eligible_tenants")
async def list_tenants(request: Request, principal: CurrentUser,
                       limit: Annotated[int, Query(ge=1, le=100)] = 50,
                       offset: Annotated[int, Query(ge=0, le=10000)] = 0) -> TenantList:
    return await eligible_tenants(request.app.state.sessions, principal, limit, offset)


@router.get("/{tenant_id}/settings", response_model=TenantConfiguration, operation_id="get_tenant_configuration")
async def configuration(request: Request, principal: CurrentUser, tenant_id: UUID,
    x_tenant_id: Annotated[str | None, Header(alias="X-Tenant-Id", description="Required active tenant selector; absent/mismatched scope returns404.")] = None,
    x_session_generation: Annotated[str | None, Header(alias="X-Session-Generation", description="Required browser session generation; stale proof returns409.")] = None,
) -> TenantConfiguration:
    try:
        async with browser_tenant_transaction(request, principal, tenant_id) as context:
            return await read_configuration(context, context.scope)
    except TenantAccessDenied:
        raise HTTPException(404) from None
