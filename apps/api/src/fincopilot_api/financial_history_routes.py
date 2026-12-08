"""Financial browser over current restricted services, separate from acquisition."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fincopilot_financial_domain.models import Allocation
from fincopilot_financial_domain.quality import Policy
from fincopilot_financial_domain.quality import Request as QualityRequest
from pydantic import Field
from sqlalchemy.exc import DBAPIError

from fincopilot_api import attribution, data_quality, taxonomy
from fincopilot_api import financial_history as history
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_contracts import AllocationEntry
from fincopilot_api.finance_routes import CurrentUser, WorkspaceIDs, operation
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/financial",
    tags=["financial-browser"],
    responses={code: {"model": ErrorEnvelope} for code in (401, 403, 404, 409, 422, 503)},
)


class CategoryOption(ApiModel):
    code: str
    parent: str | None
    label: str


class CategoryCatalogue(ApiModel):
    version: int
    categories: list[CategoryOption]


class CategoryConfirmation(ApiModel):
    source_revision: int = Field(ge=1, le=2147483647, strict=True)
    classification_revision: int = Field(ge=0, le=2147483647, strict=True)
    category_revision: int = Field(ge=0, le=2147483647, strict=True)
    category_code: str = Field(min_length=1, max_length=63)
    request_id: UUID


class PurposeConfirmation(ApiModel):
    input_token: str = Field(pattern=r"^[a-f0-9]{64}$")
    review_revision: int = Field(ge=0, le=2147483647, strict=True)
    purpose: Literal["personal", "business", "mixed", "transfer", "unknown"]
    state: Literal["confirmed", "rejected"] = "confirmed"
    request_id: UUID
    entries: list[AllocationEntry] | None = Field(default=None, min_length=1, max_length=100)


class QualityMetric(ApiModel):
    name: str
    numerator: int
    denominator: int | None
    basis: str


class QualityDimension(ApiModel):
    name: str
    status: str
    reasons: list[str]


class QualityGroup(ApiModel):
    currency: str
    exponent: int
    capability: str
    purpose: str
    status: str
    missing_requirements: list[str]
    warnings: list[str]
    dimensions: list[QualityDimension]
    metrics: list[QualityMetric]
    start: date
    end: date
    evaluated_at: datetime
    policy_version: str
    rule_version: str


class QualityEvaluation(ApiModel):
    tenant_id: UUID
    capability: str
    purpose: str
    status: str
    accounts: list[data_quality.AccountObservation]
    groups: list[QualityGroup]
    accounts_truncated: bool
    records_truncated: bool
    evaluated_at: datetime
    warnings: list[str]
    rule_version: str
    balance_max_age_hours: int
    transaction_max_age_hours: int


@asynccontextmanager
async def browser_operation(
    request: Request,
    principal: CurrentUser,
    mode: Literal["workspace", "unified"],
    ids: list[UUID] | None,
) -> AsyncIterator[tuple[VerifiedTenantTransaction, WorkspaceScope]]:
    try:
        async with operation(request, principal, mode, ids) as value:
            yield value
    except DBAPIError as error:
        status = {"42501": 404, "40001": 409, "23514": 422, "22023": 422}.get(
            str(getattr(error.orig, "sqlstate", ""))
        )
        if status is None:
            raise
        raise HTTPException(status) from None


@router.get(
    "/categories", response_model=CategoryCatalogue, operation_id="financial_category_catalogue"
)
async def categories(
    request: Request, principal: CurrentUser, tenant: SelectedTenant
) -> CategoryCatalogue:
    async with browser_operation(request, principal, "unified", None) as (context, _):
        return CategoryCatalogue.model_validate(await taxonomy.catalogue(context))


@router.get(
    "/transactions", response_model=history.HistoryPage, operation_id="browse_local_transactions"
)
async def transactions(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    filters: Annotated[history.HistoryFilter, Depends()],
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
    cursor: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=25)] = 25,
) -> history.HistoryPage:
    async with browser_operation(request, principal, mode, workspace_id) as (context, scope):
        return await history.page(context, scope, filters, cursor, limit)


@router.get(
    "/transactions/{identity}",
    response_model=history.FinancialRecord,
    operation_id="read_local_transaction",
)
async def transaction(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    identity: UUID,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> history.FinancialRecord:
    async with browser_operation(request, principal, mode, workspace_id) as (context, scope):
        return await history.record(context, scope, identity)


@router.get(
    "/transactions/{identity}/history",
    response_model=history.SourceHistory,
    operation_id="read_local_bank_history",
)
async def bank_history(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    identity: UUID,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> history.SourceHistory:
    async with browser_operation(request, principal, mode, workspace_id) as (context, scope):
        return await history.source_history(context, scope, identity, limit, offset)


@router.post(
    "/transactions/{identity}/category",
    response_model=history.FinancialRecord,
    operation_id="confirm_stable_category",
)
async def confirm_category(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    identity: UUID,
    value: CategoryConfirmation,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> history.FinancialRecord:
    async with browser_operation(request, principal, mode, workspace_id) as (context, scope):
        await history.record(context, scope, identity)
        await taxonomy.confirm(
            context,
            identity,
            value.source_revision,
            value.classification_revision,
            value.category_revision,
            value.category_code,
            value.request_id,
        )
        return await history.record(context, scope, identity)


@router.post(
    "/transactions/{identity}/purpose",
    response_model=history.FinancialRecord,
    operation_id="confirm_transaction_purpose",
)
async def confirm_purpose(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    identity: UUID,
    value: PurposeConfirmation,
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> history.FinancialRecord:
    async with browser_operation(request, principal, mode, workspace_id) as (context, scope):
        await history.record(context, scope, identity)
        await attribution.review(
            context,
            identity,
            value.input_token,
            value.review_revision,
            value.purpose,
            value.state,
            value.request_id,
            tuple(Allocation(p.workspace_id, p.amount.domain(), p.purpose) for p in value.entries)
            if value.entries is not None
            else None,
        )
        return await history.record(context, scope, identity)


@router.get(
    "/data-quality",
    response_model=QualityEvaluation,
    operation_id="evaluate_local_data_quality",
)
async def quality(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    start: date,
    end: date,
    balance_max_age_hours: Annotated[int, Query(ge=1, le=8784)],
    transaction_max_age_hours: Annotated[int, Query(ge=1, le=8784)],
    capability: Literal[
        "account_overview", "spending_breakdown", "business_expense_review"
    ] = "account_overview",
    workspace_id: WorkspaceIDs = None,
    mode: Literal["workspace", "unified"] = "workspace",
) -> QualityEvaluation:
    # Explicit caller-chosen evaluation policy, never a product freshness SLA.
    policy = Policy(
        "explicit-browser-evaluation-v1",
        timedelta(hours=balance_max_age_hours),
        timedelta(hours=transaction_max_age_hours),
    )
    async with browser_operation(request, principal, mode, workspace_id) as (context, scope):
        report = await data_quality.evaluate(
            context,
            scope,
            QualityRequest(start, end, datetime.now(timezone.utc), capability),
            policy,
        )
        values = asdict(report)
        for group in values["groups"]:
            group["metrics"] = [dict(name=name, **metric) for name, metric in group["metrics"]]
        return QualityEvaluation.model_validate(
            {
                **values,
                "balance_max_age_hours": balance_max_age_hours,
                "transaction_max_age_hours": transaction_max_age_hours,
            }
        )
