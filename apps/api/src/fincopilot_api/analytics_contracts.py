"""Closed analytics transport shapes; mapping supplies no financial authority.

Only freshly authorized producer results belong here. Money and exact rational
components are decimal strings, including nested medians, variance and ratios.
Internal readiness inputs and balance source-policy windows are never exposed.
"""

from dataclasses import fields, is_dataclass
from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID

from fincopilot_financial_domain.income_cashflow import ExactRational
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.period_trends import ExactRatio
from fincopilot_financial_domain.quality import Status
from fincopilot_financial_domain.spending_analytics import ExactMedian
from pydantic import Field, model_validator

from fincopilot_api.analytics_readiness import OwnerReadiness
from fincopilot_api.analytics_scope import (
    AnalyticsQuery,
    EvidenceRef,
    OwnerWindow,
    RecipientSummary,
    recipient_data,
)
from fincopilot_api.balance_analytics import OwnerBalances
from fincopilot_api.business_projection_routes import BusinessProjection
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.finance_contracts import MoneyValue
from fincopilot_api.financial_history import FinancialRecord
from fincopilot_api.income_cashflow import OwnerCashflow
from fincopilot_api.period_trends import OwnerTrends
from fincopilot_api.spending_analytics import OwnerSpending

ExactInteger = Annotated[str, Field(pattern=r"^(?:0|-?[1-9][0-9]*)$", max_length=64)]
PositiveInteger = Annotated[str, Field(pattern=r"^[1-9][0-9]*$", max_length=64)]
Revision = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Currency = Literal["USD", "EUR"]
Basis = Literal["account_activity", "economic_purpose", "cash_movement", "recipient_contribution"]


def _wire(value: object) -> object:
    """Translate known result values before closed-model validation, never JSON floats."""
    if isinstance(value, Money):
        return value.to_json()
    if isinstance(value, (ExactMedian, ExactRational, ExactRatio)):
        return {
            field.name: str(getattr(value, field.name))
            if field.name in {"numerator", "numerator_minor", "denominator"}
            else _wire(getattr(value, field.name))
            for field in fields(value)
        }
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _wire(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, (tuple, list)):
        return [_wire(item) for item in value]
    return value


class ExactMedianView(ApiModel):
    numerator_minor: ExactInteger
    denominator: Literal["1", "2"]
    currency: Currency
    currency_exponent: Literal[2]


class ExactRationalView(ApiModel):
    numerator: ExactInteger
    denominator: PositiveInteger
    unit: Literal["minor", "minor_squared"]
    currency: Currency
    currency_exponent: Literal[2]


class ExactRatioView(ApiModel):
    numerator: ExactInteger
    denominator: PositiveInteger


class SpendingRequestView(ApiModel):
    start: date
    end_exclusive: date
    basis: Literal["account_activity", "economic_purpose"]
    period: Literal["day", "week", "month"]
    purpose_workspaces: tuple[UUID, ...] | None
    purposes: tuple[Literal["personal", "business", "unknown"], ...] | None


class SpendingAmountsView(ApiModel):
    gross: MoneyValue
    refunds: MoneyValue
    net: MoneyValue
    transaction_count: int
    allocation_count: int
    purchase_count: int
    refund_count: int
    typical_gross: ExactMedianView | None
    transaction_ids: tuple[UUID, ...]


class DirectionalActivityView(ApiModel):
    inflows: MoneyValue
    outflows: MoneyValue
    signed: MoneyValue
    transaction_count: int
    allocation_count: int
    transaction_ids: tuple[UUID, ...]
    reasons: tuple[str, ...]


class SpendingBucketView(ApiModel):
    dimension: Literal[
        "category", "subcategory", "merchant", "period", "source_workspace", "purpose"
    ]
    key: str
    amounts: SpendingAmountsView
    unresolved: DirectionalActivityView | None
    workspace_id: UUID | None
    purpose: str | None
    start: date | None
    end_exclusive: date | None


class SpendingGroupView(ApiModel):
    currency: Currency
    currency_exponent: Literal[2]
    status: Status
    observed: SpendingAmountsView | None
    complete: SpendingAmountsView | None
    buckets: tuple[SpendingBucketView, ...]
    unresolved: DirectionalActivityView | None
    pending: DirectionalActivityView | None
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]
    comparison_eligible: bool
    coverage: Literal["observed_subset", "complete_selected_period"]


class SpendingReportView(ApiModel):
    request: SpendingRequestView
    groups: tuple[SpendingGroupView, ...]
    rule_version: str


class AnalyticsEnvelope(ApiModel):
    scope_key: Revision
    authority_revision: Revision
    revision: Revision
    evaluated_at: UtcDatetime
    rule_version: str


class SpendingResponse(AnalyticsEnvelope):
    report: SpendingReportView
    source_revision: Revision

    @classmethod
    def from_domain(cls, value: OwnerSpending) -> Self:
        return cls.model_validate(_wire(value))


class MetricValueView(ApiModel):
    metric_id: str
    basis: str
    observed: MoneyValue | None
    complete: MoneyValue | None
    status: Status
    missing_requirements: tuple[str, ...]
    warnings: tuple[str, ...]
    transaction_ids: tuple[UUID, ...]
    comparison_eligible: bool


class IncomeSourceView(ApiModel):
    key: str
    workspace_id: UUID
    account_id: UUID
    merchant: str | None
    kind: Literal["salary", "contractor", "business", "other_confirmed", "unknown_classification"]
    category_code: str
    amount: MoneyValue
    transaction_count: int
    allocation_count: int
    observed_dates: tuple[date, ...]
    interval_days: tuple[int, ...]
    minimum: MoneyValue
    maximum: MoneyValue
    mean: ExactRationalView
    variance: ExactRationalView
    amount_varies: bool
    interval_varies: bool
    transaction_ids: tuple[UUID, ...]


class IncomeGroupView(ApiModel):
    currency: Currency
    currency_exponent: Literal[2]
    income: MetricValueView
    economic_surplus: MetricValueView
    spending: SpendingGroupView | None
    sources: tuple[IncomeSourceView, ...]
    unresolved: DirectionalActivityView | None
    pending: DirectionalActivityView | None
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]


class IncomeReportView(ApiModel):
    request: SpendingRequestView
    groups: tuple[IncomeGroupView, ...]
    rule_version: str


class CashRequestView(ApiModel):
    start: date
    end_exclusive: date
    period: Literal["day", "week", "month"]


class CashBucketView(ApiModel):
    key: str
    account_id: UUID | None
    workspace_id: UUID | None
    start: date | None
    end_exclusive: date | None
    inflows: MoneyValue
    outflows: MoneyValue
    net: MoneyValue
    financing_inflows: MoneyValue
    financing_outflows: MoneyValue
    transaction_count: int
    transaction_ids: tuple[UUID, ...]


class CrossContextLegView(ApiModel):
    posting_id: UUID
    relationship_source_id: UUID
    relationship_target_id: UUID
    source_workspace_id: UUID
    target_workspace_id: UUID
    amount: MoneyValue


class CashGroupView(ApiModel):
    currency: Currency
    currency_exponent: Literal[2]
    inflows: MetricValueView
    outflows: MetricValueView
    net: MetricValueView
    financing_inflows: MetricValueView
    financing_outflows: MetricValueView
    cross_context_transfers: MetricValueView
    transfer_activity: DirectionalActivityView | None
    unresolved: DirectionalActivityView | None
    pending: DirectionalActivityView | None
    accounts: tuple[CashBucketView, ...]
    workspaces: tuple[CashBucketView, ...]
    periods: tuple[CashBucketView, ...]
    cross_context_legs: tuple[CrossContextLegView, ...]
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]


class CashflowReportView(ApiModel):
    request: CashRequestView
    groups: tuple[CashGroupView, ...]
    rule_version: str


class CashflowResponse(AnalyticsEnvelope):
    income: IncomeReportView
    cash: CashflowReportView
    source_revision: Revision

    @classmethod
    def from_domain(cls, value: OwnerCashflow) -> Self:
        return cls.model_validate(_wire(value))


class BalanceObservationView(ApiModel):
    id: UUID
    current: MoneyValue | None
    available: MoneyValue | None
    observed_at: UtcDatetime | None
    recorded_at: UtcDatetime
    origin: Literal["provider_record_instant", "mock_balance_observation_v1"] | None
    rule_version: Literal["balance-v1"] | None
    source_key: Revision | None


class BalanceRequestView(ApiModel):
    evaluated_at: UtcDatetime
    history_start: UtcDatetime | None
    history_end_exclusive: UtcDatetime | None


class BalanceMetricView(ApiModel):
    metric_id: str
    observed: MoneyValue | None
    complete: MoneyValue | None
    status: Status
    known_accounts: int
    eligible_accounts: int
    missing_account_ids: tuple[UUID, ...]
    observation_ids: tuple[UUID, ...]
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]


class BalanceGroupView(ApiModel):
    currency: Currency
    currency_exponent: Literal[2]
    workspace_id: UUID | None
    account_ids: tuple[UUID, ...]
    cash_current: BalanceMetricView
    cash_available: BalanceMetricView
    liabilities: BalanceMetricView
    net_position: BalanceMetricView
    debt_overpayment: MoneyValue | None
    warnings: tuple[str, ...]


class AccountBalanceResultView(ApiModel):
    account_id: UUID
    workspace_id: UUID
    account_type: str
    currency: Currency
    currency_exponent: Literal[2]
    latest: BalanceObservationView | None
    history: tuple[BalanceObservationView, ...]
    opening: BalanceObservationView | None
    closing: BalanceObservationView | None
    observed_delta: MoneyValue | None
    history_truncated: bool
    warnings: tuple[str, ...]


class BalanceReportView(ApiModel):
    request: BalanceRequestView
    groups: tuple[BalanceGroupView, ...]
    workspace_groups: tuple[BalanceGroupView, ...]
    accounts: tuple[AccountBalanceResultView, ...]
    rule_version: str


class SnapshotReconciliationView(ApiModel):
    account_id: UUID
    status: Literal["matched", "mismatch", "not_comparable"]
    observed_delta: MoneyValue | None
    cash_movement: MoneyValue | None
    warnings: tuple[str, ...]
    opening_id: UUID | None
    closing_id: UUID | None


class BalanceResponse(AnalyticsEnvelope):
    report: BalanceReportView
    accounts_truncated: bool
    reconciliation: tuple[SnapshotReconciliationView, ...]

    @classmethod
    def from_domain(cls, value: OwnerBalances) -> Self:
        # metric_windows are server-only collected authority/readiness inputs.
        return cls.model_validate(
            {
                field.name: _wire(getattr(value, field.name))
                for field in fields(value)
                if field.name != "metric_windows"
            }
        )


class DateWindowView(ApiModel):
    start: date
    end_exclusive: date


class PeriodPairView(ApiModel):
    current: DateWindowView
    previous: DateWindowView
    mode: Literal["equal_elapsed", "full_months", "custom"]
    warnings: tuple[str, ...]
    requested_as_of: date | None


class MetricComparisonView(ApiModel):
    metric_id: str
    current_observed: MoneyValue | None
    previous_observed: MoneyValue | None
    observed_change: MoneyValue | None
    absolute_change: MoneyValue | None
    relative_change: ExactRatioView | None
    comparable: bool
    warnings: tuple[str, ...]
    current_ids: tuple[UUID, ...]
    previous_ids: tuple[UUID, ...]
    observed_count_change: int | None
    basis: str


class ContributorView(ApiModel):
    dimension: Literal["merchant", "category", "subcategory"]
    key: str
    change: MetricComparisonView


class TrendGroupView(ApiModel):
    currency: Currency
    currency_exponent: Literal[2]
    metrics: tuple[MetricComparisonView, ...]
    contributors: tuple[ContributorView, ...]
    warnings: tuple[str, ...]


class TrendReportView(ApiModel):
    periods: PeriodPairView
    groups: tuple[TrendGroupView, ...]
    warnings: tuple[str, ...]
    rule_version: str


class TrendsResponse(AnalyticsEnvelope):
    report: TrendReportView
    current_revision: Revision
    previous_revision: Revision
    current_source_revision: Revision
    previous_source_revision: Revision
    previous_scope_key: Revision
    previous_query: AnalyticsQuery

    @classmethod
    def from_domain(cls, value: OwnerTrends) -> Self:
        return cls.model_validate(_wire(value))


class MetricReadinessView(ApiModel):
    metric_id: str
    definition_version: str
    basis: str
    currency: Currency | None
    exponent: Literal[2] | None
    status: Status
    missing_requirements: tuple[str, ...]
    warnings: tuple[str, ...]
    value: None
    observed_subset_available: bool
    comparison_eligible: bool
    profile_id: str | None
    profile_version: str | None
    profile_revision: Revision | None
    rule_version: str


class ReadinessResponse(AnalyticsEnvelope):
    metric_id: str
    status: Status
    groups: tuple[MetricReadinessView, ...]
    value: None

    @classmethod
    def from_domain(cls, value: OwnerReadiness) -> Self:
        return cls.model_validate(_wire(value))


class RecipientTotal(ApiModel):
    business_id: UUID
    currency: Currency
    currency_exponent: Literal[2]
    amount_minor: ExactInteger
    count: int = Field(ge=1, le=100)


class RecipientGroup(RecipientTotal):
    date: date
    merchant: str | None = Field(max_length=255)


class RecipientSummaryData(ApiModel):
    status: Literal["ready", "withheld"]
    reason: Literal["unproven_overlap", "canonical_proof_unavailable"] | None
    metric: Literal["granted_business_expenses_v1"]
    coverage: Literal["selected_grants_only"]
    items: tuple[BusinessProjection, ...] = Field(max_length=100)
    totals: tuple[RecipientTotal, ...] = Field(max_length=100)
    groups: tuple[RecipientGroup, ...] = Field(max_length=100)
    revision: Revision

    @model_validator(mode="after")
    def current_projection_shape(self) -> Self:
        recipient_data(self.model_dump(mode="json"))
        return self


class RecipientSummaryResponse(ApiModel):
    data: RecipientSummaryData
    evidence: tuple[EvidenceRef, ...] = Field(max_length=100)
    scope_key: Revision
    cache_key: Revision

    @classmethod
    def from_domain(cls, value: RecipientSummary) -> Self:
        return cls(
            data=RecipientSummaryData.model_validate(value.data),
            evidence=value.evidence,
            scope_key=value.scope_key,
            cache_key=value.cache_key,
        )


class OwnerEvidencePage(ApiModel):
    items: tuple[FinancialRecord, ...] = Field(max_length=25)
    evidence: tuple[EvidenceRef, ...] = Field(max_length=25)
    scope_key: Revision
    revision: Revision
    cache_key: Revision
    cursor: UUID | None
    limit: int = Field(ge=1, le=25)
    next_cursor: UUID | None
    coverage: Literal["bounded_local_window"]

    @classmethod
    def from_domain(cls, value: OwnerWindow) -> Self:
        return cls.model_validate(
            {field.name: getattr(value, field.name) for field in fields(value)}
        )


class OwnerMetricEvidenceResponse(ApiModel):
    """Current source facts for IDs from one exact metric contribution window.

    Bank amounts are not bucket amounts: allocations, linked refunds and
    economic exclusions remain the authoritative producer's separate result.
    """

    items: tuple[FinancialRecord, ...] = Field(min_length=1, max_length=25)
    evidence: tuple[EvidenceRef, ...] = Field(min_length=1, max_length=25)
    scope_key: Revision
    authority_revision: Revision
    source_revision: Revision
    truncated: bool
    coverage: Literal["bounded_local_window"] = "bounded_local_window"


class RecipientEvidencePage(ApiModel):
    items: tuple[BusinessProjection, ...] = Field(max_length=100)
    evidence: tuple[EvidenceRef, ...] = Field(max_length=100)
    scope_key: Revision
    revision: Revision
    cache_key: Revision
    offset: int = Field(ge=0, le=100)
    limit: int = Field(ge=1, le=100)
    next_offset: int | None = Field(ge=0, le=100)
    coverage: Literal["selected_grants_only"] = "selected_grants_only"

    @classmethod
    def from_domain(cls, value: RecipientSummary, offset: int = 0, limit: int = 25) -> Self:
        if (
            type(offset) is not int
            or not 0 <= offset <= 100
            or type(limit) is not int
            or not 1 <= limit <= 100
        ):
            raise ValueError("Invalid recipient evidence bounds")
        summary = RecipientSummaryResponse.from_domain(value)
        items = summary.data.items[offset : offset + limit]
        references = {ref.object_id: ref for ref in summary.evidence}
        return cls(
            items=items,
            evidence=tuple(references[item.id] for item in items),
            scope_key=summary.scope_key,
            revision=summary.data.revision,
            cache_key=summary.cache_key,
            offset=offset,
            limit=limit,
            next_offset=offset + limit if offset + limit < len(summary.data.items) else None,
        )
