"""Producer coherence, contributor conservation and bounded comparison contracts."""

from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.income_cashflow import (
    CashRequest,
    IncomeRequest,
    aggregate_cash,
    aggregate_income,
)
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.period_trends import (
    DateWindow,
    PeriodPair,
    PeriodSnapshot,
    compare,
    month_to_date,
    previous_period,
)
from fincopilot_financial_domain.spending_analytics import SpendingRequest, aggregate
from test_economic_contributions_invariants import contribution
from test_income_cashflow_invariants import CASH_METRICS, INCOME_METRICS, ready, typed

ACCOUNT = UUID(int=101)
PAIR = PeriodPair(
    DateWindow(date(2026, 11, 1), date(2026, 11, 3)),
    DateWindow(date(2026, 10, 1), date(2026, 10, 3)),
)


def snapshot(window, amounts=(-1000,), *, complete=True):
    values = tuple(
        contribution(
            typed(
                index,
                amount,
                kind="expense",
                code="expenses.equipment",
                merchant="Synthetic shop " + str(index % 2),
                account=ACCOUNT,
                day=window.start,
            )
        )
        for index, amount in enumerate(amounts, 1)
    )
    proof = ready(INCOME_METRICS + CASH_METRICS) if complete else ()
    spending = aggregate(
        values,
        SpendingRequest(window.start, window.end_exclusive),
        tuple(
            value
            for value in proof
            if value.metric_id in {"gross_spending", "spending_refunds", "net_spending"}
        ),
    )
    return PeriodSnapshot(
        spending,
        aggregate_income(
            values,
            IncomeRequest(window.start, window.end_exclusive),
            tuple(value for value in proof if value.metric_id in INCOME_METRICS),
        ),
        aggregate_cash(
            values,
            CashRequest(window.start, window.end_exclusive),
            tuple(value for value in proof if value.metric_id in CASH_METRICS),
        ),
        (ACCOUNT,),
        ((ACCOUNT, "a" * 64),),
    )


def metric(report, name="net_spending"):
    return next(value for value in report.groups[0].metrics if value.metric_id == name)


def test_each_contributor_axis_reconciles_to_the_exact_net_change():
    result = compare(
        snapshot(PAIR.current, (-1000, -2000, -3000)), snapshot(PAIR.previous, (-1500,)), PAIR
    )
    assert metric(result).absolute_change == Money(4500, "USD", 2)
    assert metric(result).observed_count_change == 2
    for dimension in ("merchant", "category", "subcategory"):
        changes = [
            value.change.absolute_change.amount_minor
            for value in result.groups[0].contributors
            if value.dimension == dimension
        ]
        assert sum(changes) == 4500
    assert len(metric(result).current_ids) == 3 and len(metric(result).previous_ids) == 1


def test_absent_partial_bucket_is_not_fabricated_zero_or_count_change():
    result = compare(
        snapshot(PAIR.current, (-1000, -2000), complete=False),
        snapshot(PAIR.previous, (-1500,), complete=False),
        PAIR,
    )
    missing = next(
        value
        for value in result.groups[0].contributors
        if value.dimension == "merchant" and value.key.endswith("0")
    )
    assert missing.change.previous_observed is None
    assert missing.change.observed_change is None and not missing.change.comparable


def test_presentation_period_grouping_does_not_change_the_compared_financial_axes():
    current = snapshot(PAIR.current)
    altered = replace(
        current,
        spending=replace(current.spending, request=replace(current.spending.request, period="day")),
    )
    # Presentation grouping differs, but the independently compared merchant and
    # category axes and financial metric requests are unchanged.
    assert metric(compare(altered, snapshot(PAIR.previous), PAIR)).comparable


def test_internal_snapshot_rejects_mixed_financial_bases_and_duplicate_currency_groups():
    current = snapshot(PAIR.current)
    with pytest.raises(FinancialValidation):
        replace(
            current,
            income=replace(
                current.income, request=replace(current.income.request, basis="economic_purpose")
            ),
        )
    with pytest.raises(FinancialValidation):
        replace(current, spending=replace(current.spending, groups=current.spending.groups * 2))


@pytest.mark.parametrize(
    "window", [DateWindow(date(1, 1, 1), date(1, 1, 2)), DateWindow(date(1, 1, 1), date(1, 1, 8))]
)
def test_previous_period_never_wraps_under_the_minimum_date(window):
    with pytest.raises(FinancialValidation):
        previous_period(window)


def test_month_to_date_clips_to_previous_month_at_the_maximum_date():
    actual = month_to_date(date.max)
    assert actual.current.end_exclusive == date.max
    assert actual.current.days == actual.previous.days == 30
    assert actual.requested_as_of == date.max and actual.warnings


def test_overlapping_comparison_windows_are_rejected():
    with pytest.raises(FinancialValidation):
        PeriodPair(PAIR.current, PAIR.current)
