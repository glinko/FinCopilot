"""Explicit mutations and current reads of protected Owner analytics decisions."""

from datetime import date, datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.insight_rules import RulePolicy
from fincopilot_financial_domain.period_trends import DateWindow, PeriodPair
from pydantic import Field, StrictBool, field_validator, model_validator

from fincopilot_api import insight_rules, liquidity, planning_inputs, recurring_series
from fincopilot_api.analytics_contracts import Revision
from fincopilot_api.analytics_lifecycle_contracts import (
    DecisionHistoryResponse,
    InsightPageResponse,
    InsightResponse,
    InsightsRefreshResponse,
    LiquidityResponse,
    PlanningCalendarResponse,
    PlanningOccurrenceView,
    RecurringPageResponse,
    RecurringRefreshResponse,
    RecurringSeriesResponse,
)
from fincopilot_api.analytics_routes import OwnerRequest, metric_profile, owner_operation
from fincopilot_api.analytics_scope import date_only_value
from fincopilot_api.balance_analytics import ReportingCalendar
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/analytics/owner",
    tags=["owner-analytics-lifecycle"],
    responses={code: {"model": ErrorEnvelope} for code in (401, 403, 404, 409, 422, 503)},
)


class ObjectRequest(OwnerRequest):
    id: UUID


class PageRequest(OwnerRequest):
    cursor: UUID | None = None
    limit: int = Field(default=25, ge=1, le=25, strict=True)


class HistoryRequest(ObjectRequest):
    after_revision: int = Field(default=0, ge=0, le=2147483645, strict=True)
    limit: int = Field(default=25, ge=1, le=25, strict=True)


class ExplicitRequest(OwnerRequest):
    confirmed: StrictBool

    @model_validator(mode="after")
    def explicit(self) -> "ExplicitRequest":
        if not self.confirmed:
            raise ValueError("Explicit confirmation required")
        return self


class PlanWrite(ExplicitRequest):
    data: planning_inputs.PlanInput
    decision: planning_inputs.PlanDecision


class PlanPrepare(OwnerRequest):
    data: planning_inputs.PlanInput


class PlanProof(ApiModel):
    evidence_revision: Revision


class OccurrenceWrite(ExplicitRequest):
    plan_id: UUID
    data: planning_inputs.OccurrenceInput
    decision: planning_inputs.WriteDecision


class SettlementWrite(ExplicitRequest):
    id: UUID
    decision: planning_inputs.SettlementDecision


class SeriesWrite(ExplicitRequest):
    id: UUID
    decision: recurring_series.SeriesReview


class InsightDismissWrite(ExplicitRequest):
    id: UUID
    decision: insight_rules.InsightDismiss


class InsightFeedbackWrite(ExplicitRequest):
    id: UUID
    decision: insight_rules.InsightFeedback


class InsightRefresh(ExplicitRequest):
    plan_id: UUID | None = None
    previous_start: date | None = None
    previous_end_exclusive: date | None = None
    comparison_mode: Literal["equal_elapsed", "full_months", "custom"] = "custom"

    @field_validator("previous_start", "previous_end_exclusive", mode="before")
    @classmethod
    def optional_previous_date_only(cls, value: object) -> object:
        return None if value is None else date_only_value(value)

    def periods(self) -> PeriodPair | None:
        if self.previous_start is None or self.previous_end_exclusive is None:
            return None
        return PeriodPair(
            DateWindow(self.query.start, self.query.end_exclusive),
            DateWindow(self.previous_start, self.previous_end_exclusive),
            self.comparison_mode,
        )

    @model_validator(mode="after")
    def valid_comparison(self) -> "InsightRefresh":
        if (self.previous_start is None) != (self.previous_end_exclusive is None):
            raise ValueError("Both comparison dates required")
        try:
            self.periods()
        except FinancialValidation:
            raise ValueError("Invalid comparison windows") from None
        return self


class LiquidityRequest(ObjectRequest):
    include_confirmed_income: StrictBool = False


def reporting_calendar(request: Request) -> ReportingCalendar | None:
    value = getattr(request.app.state, "analytics_calendar", None)
    if value is not None and not isinstance(value, ReportingCalendar):
        raise HTTPException(503)
    return value


def insight_policy(request: Request) -> RulePolicy | None:
    value = getattr(request.app.state, "analytics_insight_policy", None)
    if value is not None and not isinstance(value, RulePolicy):
        raise HTTPException(503)
    return value


@router.post(
    "/plans/history", response_model=DecisionHistoryResponse, operation_id="history_owner_plan"
)
async def plan_history(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: HistoryRequest
) -> DecisionHistoryResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await planning_inputs.history(
            context, selection, value.id, value.after_revision, value.limit
        )
        return DecisionHistoryResponse.from_rows(result["items"], result["next_revision"])


@router.post(
    "/recurring/history",
    response_model=DecisionHistoryResponse,
    operation_id="history_owner_recurring",
)
async def recurring_history(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: HistoryRequest
) -> DecisionHistoryResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await recurring_series.history(
            context, selection, value.id, value.after_revision, value.limit
        )
        return DecisionHistoryResponse.from_rows(
            result.items, result.next_revision, result.coverage
        )


@router.post(
    "/insights/history",
    response_model=DecisionHistoryResponse,
    operation_id="history_owner_insight",
)
async def insight_history(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: HistoryRequest
) -> DecisionHistoryResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await insight_rules.history(
            context,
            selection,
            value.id,
            value.after_revision,
            value.limit,
            evaluated_at=datetime.now(timezone.utc),
            profile=metric_profile(request),
        )
        return DecisionHistoryResponse.from_rows(
            result.items, result.next_revision, result.coverage
        )


@router.post("/plans/prepare", response_model=PlanProof, operation_id="prepare_owner_plan")
async def prepare_plan(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: PlanPrepare
) -> PlanProof:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return PlanProof(
            evidence_revision=await planning_inputs.scope_revision(context, selection, value.data)
        )


@router.post(
    "/plans/list",
    response_model=tuple[planning_inputs.PlanView, ...],
    operation_id="list_owner_plans",
)
async def list_plans(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: OwnerRequest
) -> tuple[planning_inputs.PlanView, ...]:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return await planning_inputs.list_plans(context, selection)


@router.post("/plans/read", response_model=planning_inputs.PlanView, operation_id="read_owner_plan")
async def read_plan(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ObjectRequest
) -> planning_inputs.PlanView:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return await planning_inputs.get_plan(context, selection, value.id)


@router.post(
    "/plans/write", response_model=planning_inputs.PlanView, operation_id="write_owner_plan"
)
async def write_plan(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: PlanWrite
) -> planning_inputs.PlanView:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return await planning_inputs.put_plan(context, selection, value.data, value.decision)


@router.post(
    "/occurrences/read", response_model=PlanningOccurrenceView, operation_id="read_owner_occurrence"
)
async def read_occurrence(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ObjectRequest
) -> PlanningOccurrenceView:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return PlanningOccurrenceView.from_domain(
            await planning_inputs.get_occurrence(context, selection, value.id)
        )


@router.post(
    "/occurrences/write",
    response_model=PlanningOccurrenceView,
    operation_id="write_owner_occurrence",
)
async def write_occurrence(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: OccurrenceWrite
) -> PlanningOccurrenceView:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return PlanningOccurrenceView.from_domain(
            await planning_inputs.put_occurrence(
                context, selection, value.plan_id, value.data, value.decision
            )
        )


@router.post(
    "/occurrences/settle",
    response_model=PlanningOccurrenceView,
    operation_id="settle_owner_occurrence",
)
async def settle_occurrence(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: SettlementWrite
) -> PlanningOccurrenceView:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return PlanningOccurrenceView.from_domain(
            await planning_inputs.settle(context, selection, value.id, value.decision)
        )


@router.post(
    "/plans/calendar",
    response_model=PlanningCalendarResponse,
    operation_id="read_owner_planning_calendar",
)
async def calendar(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ObjectRequest
) -> PlanningCalendarResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        clock = reporting_calendar(request)
        if clock is None or set(clock.workspace_ids) != set(selection.query.workspace_ids):
            raise HTTPException(503)
        result = await planning_inputs.calendar(
            context, selection, value.id, datetime.now(timezone.utc).astimezone(clock.zone).date()
        )
        return PlanningCalendarResponse.from_domain(result)


@router.post("/liquidity", response_model=LiquidityResponse, operation_id="read_owner_liquidity")
async def cash_available(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: LiquidityRequest
) -> LiquidityResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return LiquidityResponse.from_domain(
            await liquidity.owner(
                context,
                selection,
                value.id,
                datetime.now(timezone.utc),
                profile=metric_profile(request),
                calendar=reporting_calendar(request),
                include_confirmed_income=value.include_confirmed_income,
            )
        )


@router.post(
    "/recurring/page", response_model=RecurringPageResponse, operation_id="page_owner_recurring"
)
async def recurring_page(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: PageRequest
) -> RecurringPageResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await recurring_series.list_series(context, selection, value.limit, value.cursor)
        return RecurringPageResponse(
            items=tuple(RecurringSeriesResponse.from_domain(v) for v in result.items),
            next_cursor=result.next_cursor,
        )


@router.post(
    "/recurring/read", response_model=RecurringSeriesResponse, operation_id="read_owner_recurring"
)
async def recurring_read(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ObjectRequest
) -> RecurringSeriesResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return RecurringSeriesResponse.from_domain(
            await recurring_series.get(context, selection, value.id)
        )


@router.post(
    "/recurring/review",
    response_model=RecurringSeriesResponse,
    operation_id="review_owner_recurring",
)
async def recurring_review(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: SeriesWrite
) -> RecurringSeriesResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        response = RecurringSeriesResponse.from_domain(
            await recurring_series.review(context, selection, value.id, value.decision)
        )
        request.state.analytics_event = "recurring_" + value.decision.state
        return response


@router.post(
    "/recurring/refresh",
    response_model=RecurringRefreshResponse,
    operation_id="refresh_owner_recurring",
)
async def recurring_refresh(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ExplicitRequest
) -> RecurringRefreshResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        now = datetime.now(timezone.utc)
        clock = reporting_calendar(request)
        if clock is not None and set(clock.workspace_ids) != set(selection.query.workspace_ids):
            raise HTTPException(503)
        return RecurringRefreshResponse.from_domain(
            await recurring_series.refresh(
                context,
                selection,
                now,
                profile=metric_profile(request),
                reporting_date=now.astimezone(clock.zone).date() if clock else None,
            )
        )


@router.post(
    "/insights/page", response_model=InsightPageResponse, operation_id="page_owner_insights"
)
async def insights_page(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: PageRequest
) -> InsightPageResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        result = await insight_rules.list_insights(
            context,
            selection,
            value.limit,
            value.cursor,
            evaluated_at=datetime.now(timezone.utc),
            profile=metric_profile(request),
        )
        response = InsightPageResponse(
            items=tuple(InsightResponse.from_domain(v) for v in result.items),
            next_cursor=result.next_cursor,
        )
        if any(item.effective_state == "invalidated" for item in response.items):
            request.state.analytics_event = "insight_invalidated"
        return response


@router.post("/insights/read", response_model=InsightResponse, operation_id="read_owner_insight")
async def insights_read(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: ObjectRequest
) -> InsightResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        response = InsightResponse.from_domain(
            await insight_rules.get(
                context,
                selection,
                value.id,
                evaluated_at=datetime.now(timezone.utc),
                profile=metric_profile(request),
            )
        )
        if response.effective_state == "invalidated":
            request.state.analytics_event = "insight_invalidated"
        return response


@router.post(
    "/insights/dismiss", response_model=InsightResponse, operation_id="dismiss_owner_insight"
)
async def insights_dismiss(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: InsightDismissWrite
) -> InsightResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return InsightResponse.from_domain(
            await insight_rules.dismiss(
                context,
                selection,
                value.id,
                value.decision,
                evaluated_at=datetime.now(timezone.utc),
                profile=metric_profile(request),
            )
        )


@router.post(
    "/insights/feedback", response_model=InsightResponse, operation_id="feedback_owner_insight"
)
async def insights_feedback(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: InsightFeedbackWrite
) -> InsightResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        return InsightResponse.from_domain(
            await insight_rules.feedback(
                context,
                selection,
                value.id,
                value.decision,
                evaluated_at=datetime.now(timezone.utc),
                profile=metric_profile(request),
            )
        )


@router.post(
    "/insights/refresh",
    response_model=InsightsRefreshResponse,
    operation_id="refresh_owner_insights",
)
async def insights_refresh(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: InsightRefresh
) -> InsightsRefreshResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        now = datetime.now(timezone.utc)
        clock = reporting_calendar(request)
        if (value.plan_id is not None and clock is None) or (
            clock is not None and set(clock.workspace_ids) != set(selection.query.workspace_ids)
        ):
            raise HTTPException(503)
        response = InsightsRefreshResponse.from_domain(
            await insight_rules.refresh(
                context,
                selection,
                now,
                profile=metric_profile(request),
                reporting_date=now.astimezone(clock.zone).date() if clock else None,
                policy=insight_policy(request),
                periods=value.periods(),
                plan_id=value.plan_id,
                liquidity_calendar=clock,
            )
        )
        if any(item.effective_state == "invalidated" for item in response.items):
            request.state.analytics_event = "insight_invalidated"
        return response
