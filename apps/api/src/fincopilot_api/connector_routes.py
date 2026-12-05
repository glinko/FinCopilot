"""Synthetic connect API: current BFF generation/CSRF and Owner consent are mandatory."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)

from fincopilot_api import connectors, privacy
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.privacy_routes import failure
from fincopilot_api.sessions import require_principal
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/connectors",
    tags=["connectors"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 403, 404, 409, 422, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


@router.post("", response_model=connectors.Attempt, operation_id="start_synthetic_connector")
async def start(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: connectors.Start
) -> connectors.Attempt:
    if not value.confirmed:
        raise HTTPException(422)
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            # The explicit checked UI action requests this existing synthetic
            # purpose. No scope is granted by rollout or a callback alone.
            await privacy.grant(
                context, value.workspace_id, "financial_data", value.consent_version
            )
            return await connectors.start(context, value, request.headers["x-session-generation"])
    except connectors.ConnectorFailure as error:
        raise HTTPException(error.status) from None
    except (FinancialAccessDenied, FinancialConflict, FinancialValidation) as error:
        raise failure(error) from None


@router.post(
    "/{attempt_id}/complete",
    response_model=connectors.Attempt,
    operation_id="verify_connector_callback",
)
async def complete(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    attempt_id: UUID,
    value: connectors.Callback,
) -> connectors.Attempt:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await connectors.complete(
                context, attempt_id, value, request.headers["x-session-generation"]
            )
    except connectors.ConnectorFailure as error:
        raise HTTPException(error.status) from None


@router.post(
    "/{attempt_id}/status",
    response_model=connectors.Attempt,
    operation_id="read_scoped_connector_attempt",
)
async def status(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    attempt_id: UUID,
    value: connectors.AttemptProof,
) -> connectors.Attempt:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await connectors.current(
                context, attempt_id, value.nonce, request.headers["x-session-generation"]
            )
    except connectors.ConnectorFailure as error:
        raise HTTPException(error.status) from None


@router.post(
    "/{attempt_id}/cancel",
    status_code=204,
    response_class=Response,
    operation_id="cancel_connector_attempt",
)
async def cancel(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    attempt_id: UUID,
    value: connectors.AttemptProof,
) -> Response:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            await connectors.cancel(
                context, attempt_id, value.nonce, request.headers["x-session-generation"]
            )
        return Response(status_code=204)
    except connectors.ConnectorFailure as error:
        raise HTTPException(error.status) from None
