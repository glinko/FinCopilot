"""Closed browser delivery of existing planning and protected lifecycle results."""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Literal, Self
from uuid import UUID

from pydantic import Field

from fincopilot_api import insight_rules, liquidity, planning_inputs, recurring_series
from fincopilot_api.analytics_contracts import (
    MetricReadinessView,
    Revision,
    _wire,
)
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.finance_contracts import MoneyValue


class SettlementView(ApiModel):
    transaction_id: UUID
    source_revision: int
    status: Literal["posted", "pending"]
    cash_reflection: Literal["unverified"]


class PlanningOccurrenceView(planning_inputs.OccurrenceInput):
    tenant_id: UUID
    plan_id: UUID
    workspace_id: UUID
    revision: int
    effective_state: Literal["confirmed", "dismissed", "needs_review", "matched_pending", "settled"]
    series_revision: int | None
    settlement_id: UUID | None
    settlement: SettlementView | None
    reason: str | None
    current_evidence_revision: Revision
    created_at: UtcDatetime
    updated_at: UtcDatetime

    @classmethod
    def from_domain(cls, value: planning_inputs.OccurrenceView) -> Self:
        return cls.model_validate(value.model_dump())


class PreparedOccurrence(ApiModel):
    id: UUID
    account_id: UUID
    kind: Literal["bill", "essential_spending", "debt_payment", "expected_income"]
    amount: planning_inputs.AmountInput | None
    due: planning_inputs.DueInput | None
    state: Literal["confirmed", "dismissed", "needs_review", "matched_pending", "settled"]
    origin: Literal["manual", "recurring"]
    series_id: UUID | None


class CalendarEntryView(ApiModel):
    occurrence: PreparedOccurrence
    presentation: Literal[
        "confirmed_upcoming", "overdue_unmatched", "matched_pending", "settled", "needs_review"
    ]


class PreparedPlanView(ApiModel):
    outflows: tuple[PreparedOccurrence, ...]
    conditional_income: tuple[PreparedOccurrence, ...]
    calendar: tuple[CalendarEntryView, ...]
    reserve_floor: MoneyValue | None
    incremental_reserve: MoneyValue | None
    missing_requirements: tuple[str, ...]
    readiness: Literal["ready", "not_ready"]
    conditional_missing: tuple[str, ...]
    estimate: None


class PlanningCalendarResponse(ApiModel):
    inputs: planning_inputs.PlanInput
    items: tuple[PlanningOccurrenceView, ...]
    prepared: PreparedPlanView
    plan_revision: int
    evidence_revision: Revision
    truncated: bool

    @classmethod
    def from_domain(cls, value: planning_inputs.CalendarView) -> Self:
        return cls.model_validate(value.model_dump())


class CashPathView(ApiModel):
    estimate: MoneyValue
    reserve_shortfall: MoneyValue
    nominal_cash_shortfall: MoneyValue
    minimum_cash: MoneyValue
    minimum_headroom: MoneyValue
    minimum_headroom_date: date
    ending_cash: MoneyValue
    daily_allowance: MoneyValue
    income_assumptions: tuple[tuple[UUID, date, MoneyValue], ...]


class LiquidityReportView(ApiModel):
    inputs: planning_inputs.PlanInput
    metric_id: Literal["safe_to_spend_estimate", "business_unallocated_cash"]
    readiness: Literal["ready", "not_ready"]
    primary: CashPathView | None
    conditional: CashPathView | None
    starting_cash: MoneyValue | None
    reserve: MoneyValue | None
    missing_requirements: tuple[str, ...]
    conditional_missing: tuple[str, ...]
    observation_ids: tuple[UUID, ...]
    included_commitments: tuple[UUID, ...]
    excluded_accounts: tuple[UUID, ...]
    pending_policy: str
    rule_version: str


class LiquidityResponse(ApiModel):
    plan_id: UUID
    report: LiquidityReportView
    scope_key: Revision
    authority_revision: Revision
    revision: Revision
    evaluated_at: UtcDatetime
    balance_revision: Revision
    planning_revision: Revision
    balance_observed_at: tuple[tuple[UUID, UtcDatetime | None], ...]
    warnings: tuple[str, ...]
    metric_readiness: MetricReadinessView

    @classmethod
    def from_domain(cls, value: liquidity.OwnerLiquidity) -> Self:
        return cls.model_validate(_wire(value))


class NextExpectedView(ApiModel):
    start: date
    end_inclusive: date


class SeriesPeriodView(ApiModel):
    start: date
    end_exclusive: date


class SeriesCandidateView(ApiModel):
    key: Revision
    evidence_revision: Revision
    account_id: UUID
    workspace_id: UUID
    merchant: str
    kind: Literal["expense", "income", "transfer", "card_repayment", "financing"]
    direction: Literal["inflow", "outflow"]
    cadence: Literal[
        "weekly", "biweekly", "semimonthly", "monthly", "quarterly", "annual", "ambiguous"
    ]
    typical_amount: MoneyValue
    min_amount: MoneyValue
    max_amount: MoneyValue
    variable: bool
    last_observed_date: date
    next_expected: NextExpectedView | None
    transaction_ids: tuple[UUID, ...]
    source_revisions: tuple[int, ...]
    evidence_level: Literal["low", "moderate"]
    status: Literal["inferred", "needs_review", "possibly_inactive"]
    missing_requirements: tuple[str, ...]
    warnings: tuple[str, ...]
    method_version: str
    period: SeriesPeriodView
    evaluated_on: date
    delivery: Literal["captured_requires_refresh"] | None = None


class IncompatibleSeriesView(ApiModel):
    evidence_status: Literal["incompatible"]
    requires_refresh: Literal[True]


class SeriesOverrideView(ApiModel):
    cadence: recurring_series.Cadence | None = None
    amount_minor: str | None = Field(default=None, pattern=r"^[1-9][0-9]{0,18}$")
    expected_start: date | None = None
    expected_end: date | None = None


class RecurringSeriesResponse(ApiModel):
    id: UUID
    tenant_id: UUID
    workspace_id: UUID
    account_id: UUID
    key: str
    state: recurring_series.State
    effective_state: recurring_series.State
    revision: int
    evidence_revision: Revision
    current_evidence_revision: Revision
    candidate: SeriesCandidateView | IncompatibleSeriesView
    override: SeriesOverrideView
    created_at: UtcDatetime
    updated_at: UtcDatetime

    @classmethod
    def from_domain(cls, value: recurring_series.SeriesView) -> Self:
        return cls.model_validate(value.model_dump())


class RecurringPageResponse(ApiModel):
    items: tuple[RecurringSeriesResponse, ...]
    next_cursor: UUID | None


class RecurringRefreshResponse(ApiModel):
    items: tuple[RecurringSeriesResponse, ...]
    scope_key: Revision
    authority_revision: Revision
    revision: Revision
    evaluated_at: UtcDatetime
    truncated: bool
    ignored_transaction_ids: tuple[UUID, ...]
    warnings: tuple[str, ...]
    method_version: str

    @classmethod
    def from_domain(cls, value: recurring_series.OwnerRecurring) -> Self:
        return cls(
            items=tuple(RecurringSeriesResponse.from_domain(v) for v in value.items),
            scope_key=value.scope_key,
            authority_revision=value.authority_revision,
            revision=value.revision,
            evaluated_at=value.evaluated_at,
            truncated=value.truncated,
            ignored_transaction_ids=value.detection.ignored_transaction_ids,
            warnings=value.detection.warnings,
            method_version=value.detection.method_version,
        )


class InsightContentView(ApiModel):
    key: str
    rule_id: str
    rule_version: str
    title_key: str
    body_key: str
    priority: Literal["data_integrity", "cash_shortfall", "informational"]
    facts: dict[str, str]
    evidence_refs: tuple[UUID, ...]
    facts_revision: Revision
    profile_revision: Revision | None
    policy_revision: Revision | None
    evaluated_at: UtcDatetime


class InsightResponse(ApiModel):
    id: UUID
    tenant_id: UUID
    workspace_ids: tuple[UUID, ...]
    account_ids: tuple[UUID, ...]
    scope_key: str
    key: str
    rule_id: str
    state: Literal["active", "dismissed", "resolved"]
    effective_state: Literal["active", "dismissed", "resolved", "invalidated"]
    revision: int
    facts_revision: Revision
    evidence_revision: Revision
    current_evidence_revision: Revision
    period_start: date
    period_end_exclusive: date
    content: InsightContentView | None
    created_at: UtcDatetime
    updated_at: UtcDatetime
    feedback: Literal["helpful", "not_helpful"] | None
    reviewed: bool

    @classmethod
    def from_domain(cls, value: insight_rules.InsightView) -> Self:
        data = value.model_dump()
        # Captured/invalidated facts are deliberately withheld by the producer.
        data["content"] = value.content or None
        return cls.model_validate(data)


class InsightPageResponse(ApiModel):
    items: tuple[InsightResponse, ...]
    next_cursor: UUID | None


class InsightsRefreshResponse(ApiModel):
    items: tuple[InsightResponse, ...]
    scope_key: Revision
    authority_revision: Revision
    revision: Revision
    evaluated_at: UtcDatetime
    truncated: bool
    warnings: tuple[str, ...]
    policy_revision: Revision | None
    dashboard_limit: int
    rule_version: str

    @classmethod
    def from_domain(cls, value: insight_rules.OwnerInsights) -> Self:
        return cls(
            items=tuple(InsightResponse.from_domain(v) for v in value.items),
            scope_key=value.scope_key,
            authority_revision=value.authority_revision,
            revision=value.revision,
            evaluated_at=value.evaluated_at,
            truncated=value.truncated,
            warnings=value.batch.warnings,
            policy_revision=value.batch.policy_revision,
            dashboard_limit=value.batch.dashboard_limit,
            rule_version=value.batch.rule_version,
        )


class DecisionHistoryEntry(ApiModel):
    revision: int = Field(ge=1)
    state: str | None = None
    reason: str | None = None
    recorded_at: UtcDatetime | None = None
    updated_at: UtcDatetime | None = None


class DecisionHistoryResponse(ApiModel):
    items: tuple[DecisionHistoryEntry, ...] = Field(max_length=25)
    next_revision: int | None
    coverage: Literal["current_authorized", "source_incompatible", "captured_requires_refresh"]

    @classmethod
    def from_rows(
        cls,
        rows: Sequence[Mapping[str, object]],
        next_revision: int | None,
        coverage: Literal[
            "current_authorized", "source_incompatible", "captured_requires_refresh"
        ] = "current_authorized",
    ) -> Self:
        allowed = set(DecisionHistoryEntry.model_fields)
        return cls(
            items=tuple(
                DecisionHistoryEntry.model_validate(
                    {key: value for key, value in row.items() if key in allowed}
                )
                for row in rows
            ),
            next_revision=next_revision,
            coverage=coverage,
        )
