"""Isolated management routes, independent of the selected financial tenant."""

from typing import Annotated, TypeVar
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import DBAPIError

from fincopilot_api import platform_management
from fincopilot_api import platform_tenants as registry
from fincopilot_api.browser_tenants import locked_session
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.public_brand_routes import closed, generation
from fincopilot_api.sessions import require_principal

router = APIRouter(
    prefix="/api/v1/platform-management",
    tags=["platform-tenants"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 403, 404, 409, 422, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]
Result = TypeVar("Result", bound=ApiModel)


async def _run(
    request: Request,
    response: Response,
    principal: Principal,
    action: str,
    result: type[Result],
    value: ApiModel | None = None,
    *,
    tenant_id: UUID | None = None,
    invitation_id: UUID | None = None,
) -> Result:
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    query = request.query_params
    if query and (action != "list" or len(query.multi_items()) != len(query)):
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            if request.method != "GET":
                locked.store.check_csrf(request, locked.data)
            return await registry.call(
                locked.database,
                principal,
                action,
                result,
                value,
                tenant_id=tenant_id,
                invitation_id=invitation_id,
            )
    except (
        DBAPIError,
        platform_management.ManagementDenied,
        platform_management.ManagementConflict,
    ) as error:
        raise closed(error) from None


@router.get("/tenants", operation_id="list_platform_tenants")
async def tenants(
    request: Request,
    response: Response,
    principal: CurrentUser,
    query: Annotated[registry.PlatformTenantQuery, Query()],
) -> registry.PlatformTenantPage:
    return await _run(request, response, principal, "list", registry.PlatformTenantPage, query)


@router.post("/tenants", operation_id="create_platform_tenant")
async def create(
    request: Request,
    response: Response,
    principal: CurrentUser,
    value: registry.PlatformTenantCreate,
) -> registry.PlatformTenant:
    return await _run(request, response, principal, "create", registry.PlatformTenant, value)


@router.get("/tenants/{tenant_id}", operation_id="read_platform_tenant")
async def detail(
    request: Request, response: Response, principal: CurrentUser, tenant_id: UUID
) -> registry.PlatformTenant:
    return await _run(
        request, response, principal, "detail", registry.PlatformTenant, tenant_id=tenant_id
    )


@router.post("/tenants/{tenant_id}/lifecycle", operation_id="change_platform_tenant_lifecycle")
async def change(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    value: registry.PlatformLifecycleChange,
) -> registry.PlatformTenant:
    return await _run(
        request,
        response,
        principal,
        value.action,
        registry.PlatformTenant,
        value,
        tenant_id=tenant_id,
    )


@router.post("/tenants/{tenant_id}/bootstrap", operation_id="issue_first_admin_invitation")
async def issue(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    value: registry.FirstAdminIssue,
) -> registry.PlatformTenant:
    return await _run(
        request, response, principal, "issue", registry.PlatformTenant, value, tenant_id=tenant_id
    )


@router.post("/tenants/{tenant_id}/bootstrap/revoke", operation_id="revoke_first_admin_invitation")
async def revoke(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    value: registry.FirstAdminRevoke,
) -> registry.PlatformTenant:
    return await _run(
        request, response, principal, "revoke", registry.PlatformTenant, value, tenant_id=tenant_id
    )


@router.get("/bootstrap", operation_id="first_admin_inbox")
async def inbox(
    request: Request, response: Response, principal: CurrentUser
) -> registry.FirstAdminInbox:
    return await _run(request, response, principal, "inbox", registry.FirstAdminInbox)


@router.post("/bootstrap/{invitation_id}/accept", operation_id="accept_first_admin_invitation")
async def accept(
    request: Request,
    response: Response,
    principal: CurrentUser,
    invitation_id: UUID,
    value: registry.FirstAdminAccept,
) -> registry.PlatformTenant:
    return await _run(
        request,
        response,
        principal,
        "accept",
        registry.PlatformTenant,
        value,
        invitation_id=invitation_id,
    )


@router.get("/preferences", operation_id="read_platform_preferences")
async def preferences(
    request: Request, response: Response, principal: CurrentUser
) -> registry.PlatformPreferences:
    return await _run(request, response, principal, "preferences", registry.PlatformPreferences)


@router.post("/preferences", operation_id="save_platform_preferences")
async def save(
    request: Request,
    response: Response,
    principal: CurrentUser,
    value: registry.SavePlatformPreferences,
) -> registry.PlatformPreferences:
    return await _run(
        request, response, principal, "save_preferences", registry.PlatformPreferences, value
    )
