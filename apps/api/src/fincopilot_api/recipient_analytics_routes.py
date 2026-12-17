"""Read-only selected-grant analytics; POST bodies do not mutate financial state."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from pydantic import Field

from fincopilot_api import analytics_scope
from fincopilot_api.analytics_contracts import RecipientEvidencePage, RecipientSummaryResponse
from fincopilot_api.analytics_scope import EvidenceRef, RecipientQuery
from fincopilot_api.business_projection_routes import BusinessProjection, recipient_operation
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/analytics/recipient",
    tags=["recipient-analytics"],
    responses={
        status: {"model": ErrorEnvelope} for status in (400, 401, 403, 404, 409, 422, 500, 503)
    },
)


class RecipientEvidencePageRequest(ApiModel):
    selection: RecipientQuery
    offset: int = Field(default=0, ge=0, le=100, strict=True)
    limit: int = Field(default=25, ge=1, le=25, strict=True)


class RecipientEvidenceResolveRequest(ApiModel):
    selection: RecipientQuery
    reference: EvidenceRef


@asynccontextmanager
async def operation(
    request: Request, principal: CurrentUser, tenant: UUID
) -> AsyncIterator[VerifiedTenantTransaction]:
    try:
        # Selected tenant, current generation and POST CSRF are checked here.
        # Never resolve source Owner scope or substitute the recipient identity.
        async with recipient_operation(request, principal, tenant) as context:
            await analytics_scope.require_dashboard(context)
            yield context
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None


@router.post(
    "/summary",
    response_model=RecipientSummaryResponse,
    operation_id="read_recipient_analytics_summary",
)
async def summary(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, selection: RecipientQuery
) -> RecipientSummaryResponse:
    async with operation(request, principal, tenant) as context:
        current = await analytics_scope.select_recipient(context, selection)
        value = await analytics_scope.recipient_summary(context, current)
        return RecipientSummaryResponse.from_domain(value)


@router.post(
    "/evidence/page",
    response_model=RecipientEvidencePage,
    operation_id="page_recipient_analytics_evidence",
)
async def evidence_page(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    body: RecipientEvidencePageRequest,
) -> RecipientEvidencePage:
    async with operation(request, principal, tenant) as context:
        current = await analytics_scope.select_recipient(context, body.selection)
        value = await analytics_scope.recipient_summary(context, current)
        return RecipientEvidencePage.from_domain(value, offset=body.offset, limit=body.limit)


@router.post(
    "/evidence/resolve",
    response_model=BusinessProjection,
    operation_id="resolve_recipient_analytics_evidence",
)
async def evidence_resolve(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    body: RecipientEvidenceResolveRequest,
) -> BusinessProjection:
    async with operation(request, principal, tenant) as context:
        current = await analytics_scope.select_recipient(context, body.selection)
        value = await analytics_scope.resolve_recipient_evidence(context, current, body.reference)
        return BusinessProjection.model_validate(value)
