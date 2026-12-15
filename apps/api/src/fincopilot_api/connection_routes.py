"""BFF source lifecycle; only an explicit repair launch can return a browser capability."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import connection_lifecycle as lifecycle
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.connectors import AttemptProof, ConnectorFailure, digest
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.providers.contracts import ProviderError
from fincopilot_api.sandbox_connector import (
    SandboxCallback,
    SandboxConnector,
    SandboxRepairLaunch,
    SandboxView,
)
from fincopilot_api.sandbox_connector_routes import closed, network_browser_guard, service
from fincopilot_api.sessions import require_principal
from fincopilot_api.tenancy import VerifiedTenantTransaction, verified_tenant_transaction
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/connections",
    tags=["connection-lifecycle"],
    responses={code: {"model": ErrorEnvelope} for code in (401, 403, 404, 409, 422, 429, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


async def enabled(request: Request, context: VerifiedTenantTransaction, connection: UUID) -> bool:
    value = getattr(request.app.state, "sandbox_connector", None)
    if (
        not isinstance(value, SandboxConnector)
        or not value.cleanup_healthy
        or value.config.tenant_id != context.scope.tenant_id
    ):
        return False
    configuration = (
        await context.session.execute(
            text(
                "SELECT configuration_id FROM app.provider_source_bindings WHERE tenant_id=:tenant AND connection_id=:id"
            ),
            {"tenant": context.scope.tenant_id, "id": connection},
        )
    ).scalar_one_or_none()
    return configuration == value.config.configuration_id


@router.get("", response_model=list[lifecycle.LifecycleView], operation_id="list_source_lifecycles")
async def connections(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
    workspace_id: UUID | None = None,
) -> list[lifecycle.LifecycleView]:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            ids = (
                (
                    await context.session.execute(
                        text(
                            "SELECT id FROM app.connections WHERE tenant_id=:tenant AND (CAST(:workspace AS uuid) IS NULL OR workspace_id=:workspace) ORDER BY id LIMIT :limit OFFSET :offset"
                        ),
                        {
                            "tenant": tenant,
                            "limit": limit,
                            "offset": offset,
                            "workspace": workspace_id,
                        },
                    )
                )
                .scalars()
                .all()
            )
            return [
                await lifecycle.current(
                    context, identity, await enabled(request, context, identity)
                )
                for identity in ids
            ]
    except ConnectorFailure as error:
        raise closed(error) from None


@router.get(
    "/{connection_id}", response_model=lifecycle.LifecycleView, operation_id="read_source_lifecycle"
)
async def current(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, connection_id: UUID
) -> lifecycle.LifecycleView:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await lifecycle.current(
                context, connection_id, await enabled(request, context, connection_id)
            )
    except ConnectorFailure as error:
        raise closed(error) from None


@router.post(
    "/{connection_id}/check",
    response_model=lifecycle.LifecycleView,
    operation_id="check_mock_connection",
)
async def check(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, connection_id: UUID
) -> lifecycle.LifecycleView:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            before = await lifecycle.current(context, connection_id)
            if before.provider == "mock":
                return await lifecycle.mock_check(context, connection_id)
            if before.provider != "quiltt" or not await enabled(request, context, connection_id):
                raise ConnectorFailure(404)
        async with network_browser_guard(request, principal, tenant):
            return await service(request, tenant).check_connection(principal, tenant, connection_id)
    except (ConnectorFailure, ProviderError) as error:
        raise closed(error) from None


@router.post(
    "/{connection_id}/disconnect",
    response_model=lifecycle.DisconnectReceipt,
    operation_id="disconnect_local_source",
)
async def disconnect(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    connection_id: UUID,
    value: lifecycle.LifecycleAction,
) -> lifecycle.DisconnectReceipt:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await lifecycle.disconnect(context, connection_id, value)
    except ConnectorFailure as error:
        raise closed(error) from None


@router.post(
    "/{connection_id}/refresh",
    response_model=lifecycle.RefreshFeedback,
    operation_id="request_source_refresh",
)
async def refresh(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    connection_id: UUID,
    value: lifecycle.LifecycleAction,
) -> lifecycle.RefreshFeedback:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await lifecycle.refresh(context, connection_id, value)
    except ConnectorFailure as error:
        raise closed(error) from None


@router.post(
    "/{connection_id}/repair",
    response_model=lifecycle.MockRepairView | SandboxRepairLaunch,
    operation_id="launch_scoped_source_repair",
)
async def repair(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    connection_id: UUID,
    value: lifecycle.RepairStart,
) -> lifecycle.MockRepairView | SandboxRepairLaunch:
    try:
        async with network_browser_guard(request, principal, tenant):
            async with verified_tenant_transaction(
                request.app.state.sessions, principal, tenant
            ) as context:
                before = await lifecycle.current(context, connection_id)
                if before.provider == "mock":
                    return await lifecycle.mock_start(
                        context, connection_id, value, request.headers["x-session-generation"]
                    )
            result = await service(request, tenant).start(
                principal,
                tenant,
                value,
                request.headers["x-session-generation"],
                repair_connection=connection_id,
            )
            if not isinstance(result, SandboxRepairLaunch):
                raise ConnectorFailure(503)
            return result
    except (ConnectorFailure, ProviderError) as error:
        raise closed(error) from None


@router.post(
    "/{connection_id}/repair/{attempt_id}/complete",
    response_model=lifecycle.MockRepairView | SandboxView,
    operation_id="verify_source_repair",
)
async def finish(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    connection_id: UUID,
    attempt_id: UUID,
    value: AttemptProof | SandboxCallback,
) -> lifecycle.MockRepairView | SandboxView:
    try:
        async with network_browser_guard(request, principal, tenant):
            async with verified_tenant_transaction(
                request.app.state.sessions, principal, tenant
            ) as context:
                before = await lifecycle.current(context, connection_id)
                if before.provider == "mock":
                    if not isinstance(value, AttemptProof):
                        raise ConnectorFailure(422)
                    return await lifecycle.mock_finish(
                        context,
                        connection_id,
                        attempt_id,
                        value.nonce,
                        request.headers["x-session-generation"],
                    )
            if not isinstance(value, SandboxCallback):
                raise ConnectorFailure(422)
            return await service(request, tenant).complete(
                principal,
                tenant,
                attempt_id,
                value,
                request.headers["x-session-generation"],
                repair_connection=connection_id,
            )
    except (ConnectorFailure, ProviderError) as error:
        raise closed(error) from None


@router.post(
    "/{connection_id}/repair/{attempt_id}/cancel",
    status_code=204,
    response_class=Response,
    operation_id="cancel_source_repair",
)
async def cancel(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    connection_id: UUID,
    attempt_id: UUID,
    value: AttemptProof,
) -> Response:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            # Bind the path to the actual repair before invoking the existing
            # cleanup-only cancellation (which does not require processing consent).
            sandbox = (
                await context.session.execute(
                    text(
                        "SELECT attempt_id FROM app.connection_repairs WHERE tenant_id=:tenant AND connection_id=:connection AND attempt_id=:attempt"
                    ),
                    {"tenant": tenant, "connection": connection_id, "attempt": attempt_id},
                )
            ).scalar_one_or_none()
            if sandbox is not None:
                await context.session.execute(
                    text("SELECT app.sandbox_connector_cancel(:id,:nonce,:browser)"),
                    {
                        "id": attempt_id,
                        "nonce": digest(value.nonce, "nonce"),
                        "browser": digest(request.headers["x-session-generation"], "browser"),
                    },
                )
            else:
                await lifecycle.mock_finish(
                    context,
                    connection_id,
                    attempt_id,
                    value.nonce,
                    request.headers["x-session-generation"],
                    True,
                )
        return Response(status_code=204)
    except ConnectorFailure as error:
        raise closed(error) from None
    except DBAPIError as error:
        raise closed(lifecycle.failure(error)) from None
