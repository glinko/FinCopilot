"""Read-only analytics over current Owner authority and the existing browser BFF."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from hmac import compare_digest
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.metric_readiness import MetricProfile
from fincopilot_financial_domain.period_trends import DateWindow, PeriodPair
from pydantic import Field, field_validator, model_validator

from fincopilot_api import (
    analytics_readiness,
    analytics_scope,
    balance_analytics,
    economic_contributions,
    financial_history,
    income_cashflow,
    period_trends,
    spending_analytics,
)
from fincopilot_api.analytics_contracts import (
    BalanceResponse,
    CashflowResponse,
    OwnerEvidencePage,
    OwnerMetricEvidenceResponse,
    ReadinessResponse,
    SpendingResponse,
    TrendsResponse,
)
from fincopilot_api.analytics_scope import (
    AnalyticsQuery,
    EvidenceRef,
    OwnerSelection,
    date_only_value,
    digest,
)
from fincopilot_api.business_projection_routes import recipient_operation
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.financial_history import FinancialRecord
from fincopilot_api.telemetry.metrics import freshness_signal
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/analytics/owner",
    tags=["owner-analytics"],
    responses={code: {"model": ErrorEnvelope} for code in (401, 403, 404, 409, 422, 503)},
)


class OwnerRequest(ApiModel):
    query: AnalyticsQuery


class FlowRequest(OwnerRequest):
    period: Literal["day", "week", "month"] = "month"


class ReadinessRequest(OwnerRequest):
    metric_id: str = Field(min_length=1, max_length=128)


class TrendsRequest(OwnerRequest):
    previous_start: date
    previous_end_exclusive: date
    mode: Literal["equal_elapsed", "full_months", "custom"] = "custom"

    @field_validator("previous_start", "previous_end_exclusive", mode="before")
    @classmethod
    def previous_date_only(cls, value: object) -> object:
        return date_only_value(value)

    def periods(self) -> PeriodPair:
        return PeriodPair(
            DateWindow(self.query.start, self.query.end_exclusive),
            DateWindow(self.previous_start, self.previous_end_exclusive),
            self.mode,
        )

    @model_validator(mode="after")
    def valid_periods(self) -> "TrendsRequest":
        try:
            self.periods()
        except FinancialValidation:
            raise ValueError("Invalid comparison windows") from None
        return self


class OwnerPageRequest(OwnerRequest):
    cursor: UUID | None = None
    limit: int = Field(default=25, ge=1, le=25, strict=True)


class OwnerEvidenceRequest(OwnerRequest):
    reference: EvidenceRef

    @model_validator(mode="after")
    def owner_only(self) -> "OwnerEvidenceRequest":
        if self.reference.kind != "owner":
            raise ValueError("Owner evidence required")
        return self


class OwnerMetricEvidenceRequest(OwnerRequest):
    source_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    transaction_ids: tuple[UUID, ...] = Field(min_length=1, max_length=25)

    @field_validator("transaction_ids")
    @classmethod
    def unique_transactions(cls, value: tuple[UUID, ...]) -> tuple[UUID, ...]:
        if len(set(value)) != len(value):
            raise ValueError("Unique metric contribution IDs required")
        return value


def metric_profile(request: Request) -> MetricProfile | None:
    # Only trusted server wiring can supply an explicit metric policy. Absence
    # preserves the producer's qualified/not_ready result; never invent an age.
    profile = getattr(request.app.state, "analytics_profile", None)
    if profile is not None and not isinstance(profile, MetricProfile):
        raise HTTPException(503)
    return profile


@asynccontextmanager
async def owner_operation(
    request: Request, principal: CurrentUser, tenant: UUID, query: AnalyticsQuery
) -> AsyncIterator[tuple[VerifiedTenantTransaction, OwnerSelection]]:
    try:
        async with recipient_operation(request, principal, tenant) as context:
            await analytics_scope.require_dashboard(context)
            yield context, await analytics_scope.select_owner(context, query)
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None


@router.post("/spending", response_model=SpendingResponse, operation_id="read_owner_spending")
async def spending(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: FlowRequest
) -> SpendingResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await spending_analytics.owner(
            context,
            selection,
            datetime.now(timezone.utc),
            profile=metric_profile(request),
            period=value.period,
        )
        return SpendingResponse.from_domain(result)


@router.post("/cashflow", response_model=CashflowResponse, operation_id="read_owner_cashflow")
async def cashflow(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: FlowRequest
) -> CashflowResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await income_cashflow.owner(
            context,
            selection,
            datetime.now(timezone.utc),
            profile=metric_profile(request),
            period=value.period,
        )
        return CashflowResponse.from_domain(result)


@router.post("/balances", response_model=BalanceResponse, operation_id="read_owner_balances")
async def balances(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: OwnerRequest
) -> BalanceResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await balance_analytics.owner(
            context, selection, datetime.now(timezone.utc), profile=metric_profile(request)
        )
        return BalanceResponse.from_domain(result)


@router.post("/trends", response_model=TrendsResponse, operation_id="read_owner_trends")
async def trends(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: TrendsRequest
) -> TrendsResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await period_trends.owner(
            context,
            selection,
            value.periods(),
            datetime.now(timezone.utc),
            profile=metric_profile(request),
        )
        return TrendsResponse.from_domain(result)


@router.post("/readiness", response_model=ReadinessResponse, operation_id="read_owner_readiness")
async def readiness(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ReadinessRequest
) -> ReadinessResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await analytics_readiness.evaluate_owner(
            context,
            selection,
            value.metric_id,
            datetime.now(timezone.utc),
            profile=metric_profile(request),
        )
        response = ReadinessResponse.from_domain(result)
        request.state.analytics_readiness = (response.status, freshness_signal(response.groups))
        return response


@router.post(
    "/evidence/page", response_model=OwnerEvidencePage, operation_id="page_owner_analytics_evidence"
)
async def evidence_page(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: OwnerPageRequest
) -> OwnerEvidencePage:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await analytics_scope.owner_records(context, selection, value.cursor, value.limit)
        return OwnerEvidencePage.from_domain(result)


@router.post(
    "/evidence/metric",
    response_model=OwnerMetricEvidenceResponse,
    operation_id="read_owner_metric_evidence",
)
async def metric_evidence(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: OwnerMetricEvidenceRequest,
) -> OwnerMetricEvidenceResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        # Replay the very same bounded canonical contribution collector used by
        # spending/cashflow. A history-page hash or report evaluation timestamp
        # cannot stand in for this source revision. The existing source/authority
        # locks remain held through the response's current record projections.
        window = await economic_contributions.contributions(context, selection)
        if not compare_digest(window.revision, value.source_revision):
            raise FinancialConflict("Metric source revision changed")
        current_ids = {item.record.posting.id for item in window.items}
        if not set(value.transaction_ids) <= current_ids:
            raise FinancialAccessDenied("Metric evidence unavailable")
        scope = WorkspaceScope(selection.tenant, "unified", selection.query.workspace_ids)
        items = tuple(
            [
                await financial_history.record(context, scope, identity)
                for identity in value.transaction_ids
            ]
        )
        if any(not analytics_scope.eligible(item, selection) for item in items):
            raise FinancialAccessDenied("Metric evidence unavailable")
        selection = await analytics_scope.current_owner(context, selection)
        return OwnerMetricEvidenceResponse(
            items=items,
            evidence=tuple(
                EvidenceRef(
                    kind="owner",
                    object_id=item.transaction.id,
                    scope_key=selection.scope_key,
                    revision=digest(
                        "owner-evidence-v1", selection.scope_key, item.model_dump(mode="json")
                    ),
                )
                for item in items
            ),
            scope_key=selection.scope_key,
            authority_revision=selection.authority_revision,
            source_revision=window.revision,
            truncated=window.truncated,
        )


@router.post(
    "/evidence/resolve",
    response_model=FinancialRecord,
    operation_id="resolve_owner_analytics_evidence",
)
async def evidence_resolve(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: OwnerEvidenceRequest
) -> FinancialRecord:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return await analytics_scope.resolve_owner_evidence(context, selection, value.reference)
