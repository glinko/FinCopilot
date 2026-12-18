"""Sandbox-only launch capabilities; ordinary financial endpoints never return tokens."""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from sqlalchemy import text

from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.connectors import AttemptProof, ConnectorFailure
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.privacy_routes import failure
from fincopilot_api.providers.contracts import ProviderError
from fincopilot_api.providers.quiltt import ConnectivityOrigin
from fincopilot_api.sandbox_connector import (
    SandboxCallback,
    SandboxConnector,
    SandboxLaunch,
    SandboxStart,
    SandboxView,
)
from fincopilot_api.sessions import require_principal
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/connectors/quiltt",
    tags=["sandbox-connectors"],
    responses={code: {"model": ErrorEnvelope} for code in (401, 403, 404, 409, 422, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


@asynccontextmanager
async def network_browser_guard(
    request: Request, principal: Principal, tenant: UUID
) -> AsyncIterator[None]:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        # Only this outer BFF/tenant guard waits on bounded network work. Source
        # transactions retain their normal financial statement/lock/idle limits.
        await context.session.execute(
            text("SELECT set_config('idle_in_transaction_session_timeout','50000',true)")
        )
        try:
            async with asyncio.timeout(40):
                yield
        except TimeoutError:
            raise ConnectorFailure(503) from None


class SandboxAvailability(ApiModel):
    enabled: bool
    expected_connectivity_origin: ConnectivityOrigin


def service(request: Request, tenant: UUID) -> SandboxConnector:
    value = getattr(request.app.state, "sandbox_connector", None)
    if not isinstance(value, SandboxConnector):
        raise HTTPException(503)
    if value.config.tenant_id != tenant:
        raise HTTPException(404)
    return value


@router.get("", response_model=SandboxAvailability, operation_id="sandbox_connector_availability")
async def availability(
    request: Request, principal: CurrentUser, tenant: SelectedTenant
) -> SandboxAvailability:
    async with browser_tenant_transaction(request, principal, tenant):
        value = getattr(request.app.state, "sandbox_connector", None)
        return SandboxAvailability(
            enabled=isinstance(value, SandboxConnector)
            and value.config.tenant_id == tenant
            and value.cleanup_healthy,
            expected_connectivity_origin=value.config.provider.expected_connectivity_origin
            if isinstance(value, SandboxConnector) and value.config.tenant_id == tenant
            else "MOCK",
        )


def closed(error: Exception) -> HTTPException:
    if isinstance(error, ConnectorFailure):
        return HTTPException(error.status)
    if isinstance(error, (FinancialAccessDenied, FinancialConflict, FinancialValidation)):
        return failure(error)
    return HTTPException(503)


@router.post("", response_model=SandboxLaunch, operation_id="launch_quiltt_sandbox_connector")
async def start(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: SandboxStart
) -> SandboxLaunch:
    try:
        async with network_browser_guard(request, principal, tenant):
            return await service(request, tenant).start(
                principal, tenant, value, request.headers["x-session-generation"]
            )
    except (
        ConnectorFailure,
        ProviderError,
        FinancialAccessDenied,
        FinancialConflict,
        FinancialValidation,
    ) as error:
        raise closed(error) from None


@router.post(
    "/{attempt_id}/status",
    response_model=SandboxView,
    operation_id="quiltt_sandbox_connector_status",
)
async def status(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    attempt_id: UUID,
    value: AttemptProof,
) -> SandboxView:
    try:
        async with browser_tenant_transaction(request, principal, tenant):
            return await service(request, tenant).status(
                principal, tenant, attempt_id, value.nonce, request.headers["x-session-generation"]
            )
    except (ConnectorFailure, ProviderError) as error:
        raise closed(error) from None


@router.post(
    "/{attempt_id}/complete",
    response_model=SandboxView,
    operation_id="verify_quiltt_sandbox_connector",
)
async def complete(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    attempt_id: UUID,
    value: SandboxCallback,
) -> SandboxView:
    try:
        async with network_browser_guard(request, principal, tenant):
            return await service(request, tenant).complete(
                principal, tenant, attempt_id, value, request.headers["x-session-generation"]
            )
    except (ConnectorFailure, ProviderError) as error:
        raise closed(error) from None


@router.post(
    "/{attempt_id}/cancel",
    status_code=204,
    response_class=Response,
    operation_id="cancel_quiltt_sandbox_connector",
)
async def cancel(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    attempt_id: UUID,
    value: AttemptProof,
) -> Response:
    try:
        async with browser_tenant_transaction(request, principal, tenant):
            await service(request, tenant).cancel(
                principal, tenant, attempt_id, value.nonce, request.headers["x-session-generation"]
            )
        return Response(status_code=204)
    except (ConnectorFailure, ProviderError) as error:
        raise closed(error) from None
