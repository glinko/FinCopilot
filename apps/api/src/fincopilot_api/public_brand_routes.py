"""Public publication projection; scoped management writes retain normal BFF checks."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from sqlalchemy.exc import DBAPIError

from fincopilot_api import platform_management, public_brand
from fincopilot_api.browser_tenants import authority, generation_matches, locked_session
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal
from fincopilot_api.identity_enrollment import ManagementScope
from fincopilot_api.sessions import require_principal

router = APIRouter(
    tags=["published-tenant-entry"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 403, 404, 409, 422, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]
SlugPath = Annotated[str, Path(pattern=r"^[a-z][a-z0-9-]{0,62}$")]


def closed(error: Exception) -> HTTPException:
    if isinstance(error, (public_brand.BrandUnavailable, platform_management.ManagementDenied)):
        return HTTPException(404)
    if isinstance(error, (public_brand.BrandChanged, platform_management.ManagementConflict)):
        return HTTPException(409)
    state = getattr(getattr(error, "orig", None), "sqlstate", None)
    return HTTPException(
        404
        if state == "42501"
        else 409
        if state in {"40001", "23505", "40P01"}
        else 422
        if state in {"23514", "23502", "22P02", "22003"}
        else 503
    )


def generation(request: Request, data: dict[str, Any]) -> None:
    values = request.headers.getlist("x-session-generation")
    if len(values) != 1:
        raise HTTPException(404)
    generation_matches(data, values[0])


@router.get(
    "/api/v1/public/tenants/{slug}",
    response_model=public_brand.PublicBrandView,
    operation_id="read_published_tenant_entry",
)
async def entry(request: Request, slug: SlugPath) -> public_brand.PublicBrandView:
    authority(request)
    if request.query_params:
        raise HTTPException(400)
    try:
        async with session_scope(request.app.state.sessions) as session, session.begin():
            return await public_brand.public_read(session, slug)
    except (DBAPIError, public_brand.BrandUnavailable) as error:
        raise closed(error) from None


@router.get(
    "/api/v1/platform-management/tenants/{tenant_id}/brand-publications/current",
    response_model=public_brand.PublicationView | None,
    operation_id="read_current_brand_publication",
)
async def current(
    request: Request, principal: CurrentUser, tenant_id: UUID
) -> public_brand.PublicationView | None:
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            async with platform_management.management_context(
                locked.database,
                principal,
                ManagementScope(
                    capability="configuration_publish", scope_kind="tenant", tenant_id=tenant_id
                ),
            ) as context:
                return await public_brand.current_publication(context, tenant_id)
    except (
        DBAPIError,
        platform_management.ManagementDenied,
        platform_management.ManagementConflict,
    ) as error:
        raise closed(error) from None


@router.post(
    "/api/v1/platform-management/tenants/{tenant_id}/brand-publications",
    response_model=public_brand.PublicationView,
    operation_id="publish_tenant_brand",
)
async def write(
    request: Request, principal: CurrentUser, tenant_id: UUID, value: public_brand.BrandPublish
) -> public_brand.PublicationView:
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            locked.store.check_csrf(request, locked.data)
            async with platform_management.management_context(
                locked.database,
                principal,
                ManagementScope(
                    capability="configuration_publish", scope_kind="tenant", tenant_id=tenant_id
                ),
            ) as context:
                return await public_brand.publish(context, tenant_id, value)
    except (
        DBAPIError,
        platform_management.ManagementDenied,
        platform_management.ManagementConflict,
    ) as error:
        raise closed(error) from None
