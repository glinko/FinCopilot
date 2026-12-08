"""Minimal consent controls through the existing current-tenant BFF transaction."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from sqlalchemy.exc import DBAPIError

from fincopilot_api import privacy
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.privacy_storage import PrivacyUnavailable
from fincopilot_api.sessions import require_principal
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/consents",
    tags=["privacy"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 403, 404, 409, 422, 500, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


class ConsentGrant(ApiModel):
    workspace_id: UUID
    purpose: Literal["financial_data", "synthetic_demo"]
    policy_version: Literal["phase0-synthetic-v1"]


class ConsentList(ApiModel):
    tenant_id: UUID
    items: list[privacy.Consent]
    limit: int
    offset: int
    has_more: bool


def failure(error: Exception) -> HTTPException:
    if isinstance(error, FinancialAccessDenied):
        return HTTPException(404)
    if isinstance(error, FinancialConflict):
        return HTTPException(409)
    return HTTPException(422)


@router.get("", response_model=ConsentList, operation_id="list_scoped_consents")
async def listing(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> ConsentList:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            items, more = await privacy.consent_page(context, limit, offset)
            return ConsentList(
                tenant_id=tenant, items=items, limit=limit, offset=offset, has_more=more
            )
    except (FinancialAccessDenied, FinancialConflict, FinancialValidation) as error:
        raise failure(error) from None


@router.post("", response_model=privacy.Consent, operation_id="grant_scoped_consent")
async def granting(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ConsentGrant
) -> privacy.Consent:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await privacy.grant(
                context, value.workspace_id, value.purpose, value.policy_version
            )
    except (FinancialAccessDenied, FinancialConflict, FinancialValidation) as error:
        raise failure(error) from None


@router.post(
    "/{consent_id}/revoke",
    status_code=204,
    response_class=Response,
    operation_id="revoke_scoped_consent",
)
async def revoking(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, consent_id: UUID
) -> Response:
    try:
        if request.app.state.settings.privacy_control_file is not None:
            from fincopilot_api.privacy_lifecycle import transaction

            async with transaction(request, principal, tenant) as (service, context):
                await service.revoke(context, consent_id)
            return Response(status_code=204)
        async with browser_tenant_transaction(request, principal, tenant) as context:
            await privacy.revoke(context, consent_id)
        return Response(status_code=204)
    except (FinancialAccessDenied, FinancialConflict, FinancialValidation) as error:
        raise failure(error) from None
    except DBAPIError as error:
        raise failure(privacy.database_error(error)) from None
    except (PrivacyUnavailable, OSError):
        raise HTTPException(503) from None
