"""BFF/CSRF guarded metadata setup; no provider token or client-supplied source facts."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request

from fincopilot_api import account_setup
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1",
    tags=["account-setup"],
    responses={code: {"model": ErrorEnvelope} for code in (401, 403, 404, 409, 422, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


@router.post(
    "/account-discovery/{attempt_id}",
    response_model=account_setup.DiscoveryResult,
    operation_id="discover_verified_accounts",
)
async def discover(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    attempt_id: UUID,
    value: account_setup.DiscoverAccounts,
) -> account_setup.DiscoveryResult:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await account_setup.discover(
                context, attempt_id, value, request.headers["x-session-generation"]
            )
    except ConnectorFailure as error:
        raise HTTPException(error.status) from None


@router.get(
    "/accounts/{account_id}/designation",
    response_model=account_setup.DesignationView | None,
    operation_id="read_account_designation",
)
async def current(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, account_id: UUID
) -> account_setup.DesignationView | None:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await account_setup.current_designation(context, account_id)
    except ConnectorFailure as error:
        raise HTTPException(error.status) from None


@router.post(
    "/accounts/{account_id}/designation",
    response_model=account_setup.DesignationView,
    operation_id="designate_account_usage",
)
async def designate(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    account_id: UUID,
    value: account_setup.DesignationWrite,
) -> account_setup.DesignationView:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await account_setup.designate(context, account_id, value)
    except ConnectorFailure as error:
        raise HTTPException(error.status) from None
