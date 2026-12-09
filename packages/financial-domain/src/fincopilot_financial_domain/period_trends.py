"""Exact observed changes and qualified comparisons of current authorized periods.

Inputs are internal producer results, never authorization or completeness claims.
The server re-collects both windows under the same current rights and definitions.
"""

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.income_cashflow import CashflowReport, IncomeReport, MetricValue
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.spending_analytics import SpendingGroup, SpendingReport

RULE = "period-trends-v1"
Mode = Literal["equal_elapsed", "full_months", "custom"]


@dataclass(frozen=True, slots=True)
class DateWindow:
    start: date
    end_exclusive: date

    def __post_init__(self) -> None:
        if (
            type(self.start) is not date
            or type(self.end_exclusive) is not date
            or not 0 < (self.end_exclusive - self.start).days <= 3660
        ):
            raise FinancialValidation("Invalid comparison period")

    @property
    def days(self) -> int:
        return (self.end_exclusive - self.start).days


@dataclass(frozen=True, slots=True)
class PeriodPair:
    current: DateWindow
    previous: DateWindow
    mode: Mode = "equal_elapsed"
    warnings: tuple[str, ...] = ()
    requested_as_of: date | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.current, DateWindow)
            or not isinstance(self.previous, DateWindow)
            or self.mode not in {"equal_elapsed", "full_months", "custom"}
            or self.previous.end_exclusive > self.current.start
            or type(self.warnings) is not tuple
            or any(type(value) is not str for value in self.warnings)
            or (self.requested_as_of is not None and type(self.requested_as_of) is not date)
        ):
            raise FinancialValidation("Invalid comparison windows")
        if self.mode == "equal_elapsed" and self.current.days != self.previous.days:
            raise FinancialValidation("Elapsed comparison windows must have equal lengths")
        if self.mode == "full_months" and any(
            window.start.day != 1 or window.end_exclusive != _next_month(window.start)
            for window in (self.current, self.previous)
        ):
            raise FinancialValidation("Calendar comparison requires full months")


def _previous_month(value: date) -> date:
    if value.month == 1:
        return date(value.year - 1, 12, 1)
    return date(value.year, value.month - 1, 1)


def _next_month(value: date) -> date:
    if value.month == 12:
        return date(value.year + 1, 1, 1)
    return date(value.year, value.month + 1, 1)


def month_to_date(as_of: date) -> PeriodPair:
    """Compare common elapsed calendar days; disclose any current-month clipping."""
    if type(as_of) is not date or as_of.year == 1:
        raise FinancialValidation("Invalid month-to-date reporting date")
    current = as_of.replace(day=1)
    previous = _previous_month(current)
    elapsed = min(as_of.day, calendar.monthrange(previous.year, previous.month)[1])
    try:
        return PeriodPair(
            DateWindow(current, current + timedelta(days=elapsed)),
            DateWindow(previous, previous + timedelta(days=elapsed)),
            warnings=("current_window_clipped_to_comparable_elapsed_days",)
            if elapsed != as_of.day
            else (),
            requested_as_of=as_of,
        )
    except (OverflowError, ValueError):
        raise FinancialValidation("Comparison period exceeds date bounds") from None


def previous_period(window: DateWindow) -> PeriodPair:
    if not isinstance(window, DateWindow):
        raise FinancialValidation("Invalid comparison period")
    try:
        previous = DateWindow(window.start - timedelta(days=window.days), window.start)
    except (OverflowError, ValueError):
        raise FinancialValidation("Comparison period exceeds date bounds") from None
    return PeriodPair(window, previous)


def full_months(year: int, month: int) -> PeriodPair:
    if type(year) is not int or type(month) is not int:
        raise FinancialValidation("Invalid calendar month")
    try:
        current = date(year, month, 1)
        previous = _previous_month(current)
        pair = PeriodPair(
            DateWindow(current, _next_month(current)),
            DateWindow(previous, current),
            "full_months",
        )
    except (ValueError, OverflowError):
        raise FinancialValidation("Invalid calendar month") from None
    return pair


@dataclass(frozen=True, slots=True)
class ExactRatio:
    """Unitless relative change, not rounded percent; multiply by100 for display."""

    numerator: int
    denominator: int


@dataclass(frozen=True, slots=True)
class PeriodSnapshot:
    spending: SpendingReport
    income: IncomeReport
    cash: CashflowReport
    account_ids: tuple[UUID, ...]
    source_families: tuple[tuple[UUID, str], ...]
    classification_policy: str = "current-confirmed-v1"

    def __post_init__(self) -> None:
        if (
            not isinstance(self.spending, SpendingReport)
            or not isinstance(self.income, IncomeReport)
            or not isinstance(self.cash, CashflowReport)
            or type(self.account_ids) is not tuple
            or len(self.account_ids) > 100
            or any(type(value) is not UUID for value in self.account_ids)
            or len(set(self.account_ids)) != len(self.account_ids)
            or type(self.source_families) is not tuple
            or len(self.source_families) != len(self.account_ids)
            or {value[0] for value in self.source_families} != set(self.account_ids)
            or any(
                type(identity) is not UUID
                or type(proof) is not str
                or len(proof) != 64
                or any(char not in "abcdef0123456789" for char in proof)
                for identity, proof in self.source_families
            )
            or type(self.classification_policy) is not str
            or not self.classification_policy
            or len(self.classification_policy) > 128
        ):
            raise FinancialValidation("Invalid internal comparison snapshot")
        left, right = self.spending.request, self.income.request
        if (
            left.start,
            left.end_exclusive,
            left.basis,
            left.purposes,
            left.purpose_workspaces,
        ) != (
            right.start,
            right.end_exclusive,
            right.basis,
            right.purposes,
            right.purpose_workspaces,
        ):
            raise FinancialValidation("Comparison producer selection mismatch")
        if (left.start, left.end_exclusive) != (
            self.cash.request.start,
            self.cash.request.end_exclusive,
        ):
            raise FinancialValidation("Comparison producer period mismatch")
        for report in (self.spending, self.income, self.cash):
            keys = [(value.currency, value.currency_exponent) for value in report.groups]
            if len(keys) != len(set(keys)):
                raise FinancialValidation("Duplicate comparison currency group")


@dataclass(frozen=True, slots=True)
class MetricComparison:
    metric_id: str
    current_observed: Money | None
    previous_observed: Money | None
    observed_change: Money | None
    absolute_change: Money | None
    relative_change: ExactRatio | None
    comparable: bool
    warnings: tuple[str, ...]
    current_ids: tuple[UUID, ...]
    previous_ids: tuple[UUID, ...]
    observed_count_change: int | None = None
    basis: str = "account_activity"


@dataclass(frozen=True, slots=True)
class Contributor:
    dimension: Literal["merchant", "category", "subcategory"]
    key: str
    change: MetricComparison


@dataclass(frozen=True, slots=True)
class TrendGroup:
    currency: str
    currency_exponent: int
    metrics: tuple[MetricComparison, ...]
    contributors: tuple[Contributor, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TrendReport:
    periods: PeriodPair
    groups: tuple[TrendGroup, ...]
    warnings: tuple[str, ...]
    rule_version: str = RULE


def _change(
    metric: str,
    current: Money | None,
    previous: Money | None,
    comparable: bool,
    warnings: set[str],
    current_ids: tuple[UUID, ...],
    previous_ids: tuple[UUID, ...],
    count_change: int | None = None,
    basis: str = "account_activity",
) -> MetricComparison:
    reasons = set(warnings)
    observed = current - previous if current is not None and previous is not None else None
    if observed is None:
        comparable = False
        reasons.add("period_amount_unavailable")
    ratio = None
    if comparable and observed is not None and previous is not None:
        if previous.amount_minor > 0:
            exact = Fraction(observed.amount_minor, previous.amount_minor)
            ratio = ExactRatio(exact.numerator, exact.denominator)
        else:
            reasons.add("zero_baseline" if previous.amount_minor == 0 else "negative_baseline")
    return MetricComparison(
        metric,
        current,
        previous,
        observed,
        observed if comparable else None,
        ratio,
        comparable,
        tuple(sorted(reasons)),
        current_ids,
        previous_ids,
        count_change,
        basis,
    )


def _spending_metric(
    value: SpendingGroup | None, metric: str
) -> tuple[Money | None, bool, tuple[UUID, ...], int | None, set[str]]:
    field = {"gross_spending": "gross", "spending_refunds": "refunds", "net_spending": "net"}[
        metric
    ]
    if value is None:
        return None, False, (), None, {"currency_period_unavailable"}
    observed = value.observed
    return (
        getattr(observed, field) if observed else None,
        value.complete is not None and value.comparison_eligible,
        observed.transaction_ids if observed else (),
        observed.transaction_count if observed else None,
        set(value.missing_requirements) | set(value.warnings),
    )


def _metric(
    value: MetricValue | None,
) -> tuple[Money | None, bool, tuple[UUID, ...], int | None, set[str]]:
    if value is None:
        return None, False, (), None, {"currency_period_unavailable"}
    return (
        value.observed,
        value.complete is not None and value.comparison_eligible,
        value.transaction_ids,
        len(value.transaction_ids),
        set(value.missing_requirements) | set(value.warnings),
    )


def compare(current: PeriodSnapshot, previous: PeriodSnapshot, periods: PeriodPair) -> TrendReport:
    if (
        not isinstance(current, PeriodSnapshot)
        or not isinstance(previous, PeriodSnapshot)
        or not isinstance(periods, PeriodPair)
    ):
        raise FinancialValidation("Invalid period comparison")
    for snapshot, window in ((current, periods.current), (previous, periods.previous)):
        for result in (snapshot.spending, snapshot.income, snapshot.cash):
            if (result.request.start, result.request.end_exclusive) != (
                window.start,
                window.end_exclusive,
            ):
                raise FinancialValidation("Comparison report period mismatch")
    warnings = set(periods.warnings)
    if periods.current.days != periods.previous.days:
        warnings.add("different_calendar_lengths")
    incompatible = set()
    if set(current.account_ids) != set(previous.account_ids):
        incompatible.add("different_account_inventory")
    if set(current.source_families) != set(previous.source_families):
        incompatible.add("different_current_source_evidence")
    if current.classification_policy != previous.classification_policy:
        incompatible.add("classification_policy_changed")
    for left_report, right_report in (
        (current.spending, previous.spending),
        (current.income, previous.income),
        (current.cash, previous.cash),
    ):
        if left_report.rule_version != right_report.rule_version:
            incompatible.add("calculation_policy_changed")
    left_request, right_request = current.spending.request, previous.spending.request
    if (
        left_request.basis,
        left_request.purposes,
        left_request.purpose_workspaces,
    ) != (right_request.basis, right_request.purposes, right_request.purpose_workspaces):
        incompatible.add("different_reporting_basis_or_purpose")
    if periods.mode == "custom" and periods.current.days != periods.previous.days:
        incompatible.add("unequal_elapsed_periods")
    warnings |= incompatible
    currencies = {
        (group.currency, group.currency_exponent)
        for snapshot in (current, previous)
        for result in (snapshot.spending, snapshot.income, snapshot.cash)
        for group in result.groups
    }
    groups = []
    for currency, exponent in sorted(currencies):
        spending = [
            next(
                (
                    g
                    for g in snapshot.spending.groups
                    if (g.currency, g.currency_exponent) == (currency, exponent)
                ),
                None,
            )
            for snapshot in (current, previous)
        ]
        metrics = []
        for metric in (
            "gross_spending",
            "spending_refunds",
            "net_spending",
            "economic_income",
            "economic_surplus",
            "net_cash_movement",
        ):
            values = []
            for index, snapshot in enumerate((current, previous)):
                if metric in {"gross_spending", "spending_refunds", "net_spending"}:
                    values.append(_spending_metric(spending[index], metric))
                else:
                    report = snapshot.cash if metric == "net_cash_movement" else snapshot.income
                    group = next(
                        (
                            g
                            for g in report.groups
                            if (g.currency, g.currency_exponent) == (currency, exponent)
                        ),
                        None,
                    )
                    field = (
                        "net"
                        if metric == "net_cash_movement"
                        else "income"
                        if metric == "economic_income"
                        else "economic_surplus"
                    )
                    values.append(_metric(getattr(group, field) if group is not None else None))
            left, right = values
            reasons = set(warnings) | left[4] | right[4]
            eligible = not incompatible and left[1] and right[1]
            if not eligible:
                reasons.add("complete_comparable_history_required")
            metrics.append(
                _change(
                    metric,
                    left[0],
                    right[0],
                    eligible,
                    reasons,
                    left[2],
                    right[2],
                    left[3] - right[3] if left[3] is not None and right[3] is not None else None,
                    "cash_movement" if metric == "net_cash_movement" else left_request.basis,
                )
            )
        contributors = []
        left_group, right_group = spending
        net = next(value for value in metrics if value.metric_id == "net_spending")
        keys = {
            (bucket.dimension, bucket.key)
            for group in spending
            if group is not None
            for bucket in group.buckets
            if bucket.dimension in {"merchant", "category", "subcategory"}
        }
        for dimension, key in sorted(keys):
            buckets = [
                next((b for b in group.buckets if b.dimension == dimension and b.key == key), None)
                if group
                else None
                for group in spending
            ]
            # A missing bucket is genuinely zero only in a complete period with
            # the same inventory; an absent currency/report never proves zero.
            amounts = [
                b.amounts.net
                if b
                else Money(0, currency, exponent)
                if group and group.complete is not None
                else None
                for b, group in zip(buckets, spending, strict=True)
            ]
            reasons = set(net.warnings)
            eligible = net.comparable
            if key in {"unknown", "unknown_classification", "uncategorized"} or key.startswith(
                "unknown."
            ):
                eligible = False
                reasons.add("unknown_group_identity")
            if dimension == "merchant":
                reasons.add("merchant_label_group_not_verified_identity")
            contributors.append(
                Contributor(
                    dimension,
                    key,
                    _change(
                        "net_spending",
                        amounts[0],
                        amounts[1],
                        eligible,
                        reasons,
                        buckets[0].amounts.transaction_ids if buckets[0] else (),
                        buckets[1].amounts.transaction_ids if buckets[1] else (),
                        (buckets[0].amounts.transaction_count if buckets[0] else 0)
                        - (buckets[1].amounts.transaction_count if buckets[1] else 0)
                        if all(amount is not None for amount in amounts)
                        else None,
                        left_request.basis,
                    ),
                )
            )
        contributors.sort(
            key=lambda value: (
                -(
                    abs(value.change.observed_change.amount_minor)
                    if value.change.observed_change
                    else -1
                ),
                value.dimension,
                value.key,
            )
        )
        groups.append(
            TrendGroup(
                currency, exponent, tuple(metrics), tuple(contributors), tuple(sorted(warnings))
            )
        )
    return TrendReport(periods, tuple(groups), tuple(sorted(warnings)))
