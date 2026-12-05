from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request

from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ErrorEnvelope, PaginationParams
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_api.workspaces import (
    ScopeResponse,
    Workspace,
    WorkspaceCreate,
    WorkspaceCreatePair,
    WorkspaceList,
    WorkspacePatch,
    create_workspace,
    get_workspace,
    list_workspaces,
    patch_workspace,
)

router = APIRouter(
    prefix="/api/v1/workspaces",
    tags=["workspaces"],
    responses={
        status: {"model": ErrorEnvelope} for status in (400, 401, 403, 404, 409, 422, 500, 503)
    },
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


def selected_tenant(
    request: Request,
    x_tenant_id: Annotated[
        str | None,
        Header(alias="X-Tenant-Id", description="Required active organization selector."),
    ] = None,
    x_session_generation: Annotated[
        str | None,
        Header(alias="X-Session-Generation", description="Required current browser generation."),
    ] = None,
) -> UUID:
    selectors = request.headers.getlist("x-tenant-id")
    try:
        if len(selectors) != 1 or str(UUID(selectors[0])) != selectors[0]:
            raise ValueError
        return UUID(selectors[0])
    except (ValueError, TypeError):
        raise HTTPException(404) from None


SelectedTenant = Annotated[UUID, Depends(selected_tenant)]


@router.get("", response_model=WorkspaceList, operation_id="list_workspaces")
async def listing(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    pagination: Annotated[PaginationParams, Query()],
) -> WorkspaceList:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        return await list_workspaces(context, pagination.limit, pagination.offset)


@router.post("", response_model=Workspace, status_code=201, operation_id="create_workspace")
async def creation(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: WorkspaceCreate
) -> Workspace:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        return await create_workspace(context, value)


@router.post(
    "/pair", response_model=list[Workspace], status_code=201, operation_id="create_workspace_pair"
)
async def creation_pair(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: WorkspaceCreatePair
) -> list[Workspace]:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        personal = await create_workspace(context, value.personal)
        business = await create_workspace(context, value.business)
        return [personal, business]


@router.get("/scope", response_model=ScopeResponse, operation_id="resolve_workspace_scope")
async def scope(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    mode: Literal["workspace", "unified"] = "unified",
    workspace_id: Annotated[list[UUID] | None, Query(max_length=100)] = None,
) -> ScopeResponse:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        resolved = await resolve_scope(context, mode, workspace_id)
        return ScopeResponse(
            tenant_id=tenant, mode=resolved.mode, workspace_ids=resolved.workspace_ids
        )


@router.get("/{workspace_id}", response_model=Workspace, operation_id="get_workspace")
async def details(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, workspace_id: UUID
) -> Workspace:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        return await get_workspace(context, workspace_id)


@router.patch("/{workspace_id}", response_model=Workspace, operation_id="patch_workspace")
async def settings(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    workspace_id: UUID,
    value: WorkspacePatch,
) -> Workspace:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        return await patch_workspace(context, workspace_id, value)
