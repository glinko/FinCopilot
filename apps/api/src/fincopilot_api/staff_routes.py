"""Separate ADR-027 Sandbox authority and identified staff read transport."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)

from fincopilot_api import staff_authority
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.staff_authority import (
    AgreementDecision,
    AgreementState,
    DelegationDecision,
    DelegationState,
    SourceRightsDecision,
    SourceRightsState,
    StaffAuditPage,
    StaffDocument,
    StaffReadPage,
    StaffReadQuery,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/staff-analysis",
    tags=["sandbox-staff-analysis"],
    responses={
        status: {"model": ErrorEnvelope} for status in (400, 401, 403, 404, 409, 422, 500, 503)
    },
)


@asynccontextmanager
async def operation(
    request: Request, principal: CurrentUser, tenant: UUID
) -> AsyncIterator[VerifiedTenantTransaction]:
    try:
        # Staff uses its own authority/read functions, never source Owner scope.
        # Current browser identity, tenant, generation and write CSRF remain mandatory.
        async with browser_tenant_transaction(request, principal, tenant) as context:
            yield context
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None


@router.get(
    "/document", response_model=StaffDocument, operation_id="read_sandbox_staff_analysis_document"
)
async def document(
    request: Request, principal: CurrentUser, tenant: SelectedTenant
) -> StaffDocument:
    async with operation(request, principal, tenant) as context:
        return await staff_authority.document(context)


@router.post(
    "/agreement",
    response_model=AgreementState,
    operation_id="decide_sandbox_staff_analysis_agreement",
)
async def agreement(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, body: AgreementDecision
) -> AgreementState:
    async with operation(request, principal, tenant) as context:
        return await staff_authority.agreement(context, body)


@router.post(
    "/source-rights",
    response_model=SourceRightsState,
    operation_id="decide_sandbox_staff_analysis_source_rights",
)
async def source_rights(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, body: SourceRightsDecision
) -> SourceRightsState:
    async with operation(request, principal, tenant) as context:
        return await staff_authority.source_rights(context, body)


@router.post(
    "/delegations",
    response_model=DelegationState,
    operation_id="decide_sandbox_staff_analysis_delegation",
)
async def delegation(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, body: DelegationDecision
) -> DelegationState:
    async with operation(request, principal, tenant) as context:
        return await staff_authority.delegate(context, body)


@router.post(
    "/accounts/query",
    response_model=StaffReadPage,
    response_model_exclude_unset=True,
    operation_id="query_staff_analysis_accounts",
)
async def accounts(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, body: StaffReadQuery
) -> StaffReadPage:
    if body.kind != "accounts":
        raise HTTPException(422)
    async with operation(request, principal, tenant) as context:
        return await staff_authority.read(context, body)


@router.post(
    "/transactions/query",
    response_model=StaffReadPage,
    response_model_exclude_unset=True,
    operation_id="query_staff_analysis_transactions",
)
async def transactions(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, body: StaffReadQuery
) -> StaffReadPage:
    if body.kind != "transactions":
        raise HTTPException(422)
    async with operation(request, principal, tenant) as context:
        return await staff_authority.read(context, body)


@router.get("/audit", response_model=StaffAuditPage, operation_id="read_own_staff_analysis_audit")
async def audit(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    limit: Annotated[int, Query(ge=1, le=25)] = 25,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> StaffAuditPage:
    async with operation(request, principal, tenant) as context:
        return await staff_authority.audit_page(context, limit=limit, offset=offset)
