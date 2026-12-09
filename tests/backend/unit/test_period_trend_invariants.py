"""Literal period/precision oracles over the actual P207/P208 aggregators."""

from dataclasses import replace
from datetime import date, datetime, timezone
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
    full_months,
    month_to_date,
    previous_period,
)
from fincopilot_financial_domain.spending_analytics import SpendingRequest, aggregate
from test_economic_contributions_invariants import contribution
from test_income_cashflow_invariants import CASH_METRICS, INCOME_METRICS, ready, typed

ACCOUNT = UUID(int=801)
PERIODS = PeriodPair(
    DateWindow(date(2026, 3, 1), date(2026, 3, 4)),
    DateWindow(date(2026, 2, 1), date(2026, 2, 4)),
)


def value(identity, minor, day, *, kind="expense", **changes):
    return contribution(
        typed(
            identity,
            minor,
            day=day,
            account=ACCOUNT,
            kind=kind,
            code="expenses.utilities",
            **changes,
        )
    )


def snapshot(values, window, *, proofs=True, accounts=(ACCOUNT,), family="a" * 64):
    values = tuple(values)
    economic = ready(INCOME_METRICS) if proofs else ()
    cash = ready(CASH_METRICS, basis="cash_movement") if proofs else ()
    return PeriodSnapshot(
        aggregate(
            values,
            SpendingRequest(window.start, window.end_exclusive),
            tuple(
                proof
                for proof in economic
                if proof.metric_id in {"gross_spending", "spending_refunds", "net_spending"}
            ),
        ),
        aggregate_income(values, IncomeRequest(window.start, window.end_exclusive), economic),
        aggregate_cash(values, CashRequest(window.start, window.end_exclusive), cash),
        accounts,
        tuple((identity, family) for identity in accounts),
    )


def metric(result, name="net_spending", currency="USD"):
    group = next(item for item in result.groups if item.currency == currency)
    return next(item for item in group.metrics if item.metric_id == name)


def compared(values, *, current_options=None, previous_options=None):
    return compare(
        snapshot(values, PERIODS.current, **(current_options or {})),
        snapshot(values, PERIODS.previous, **(previous_options or {})),
        PERIODS,
    )


@pytest.mark.parametrize(
    "as_of,current_end,previous_start,previous_end,clipped",
    [
        (date(2026, 3, 31), date(2026, 3, 29), date(2026, 2, 1), date(2026, 3, 1), True),
        (date(2024, 3, 31), date(2024, 3, 30), date(2024, 2, 1), date(2024, 3, 1), True),
        (date(2024, 3, 29), date(2024, 3, 30), date(2024, 2, 1), date(2024, 3, 1), False),
        (date(2026, 5, 31), date(2026, 5, 31), date(2026, 4, 1), date(2026, 5, 1), True),
        (date(2026, 4, 30), date(2026, 5, 1), date(2026, 3, 1), date(2026, 3, 31), False),
        (date(2026, 1, 1), date(2026, 1, 2), date(2025, 12, 1), date(2025, 12, 2), False),
    ],
)
def test_month_to_date_uses_common_elapsed_dates_and_discloses_clipping(
    as_of, current_end, previous_start, previous_end, clipped
):
    periods = month_to_date(as_of)
    assert periods.current.start == as_of.replace(day=1)
    assert periods.current.end_exclusive == current_end
    assert periods.previous == DateWindow(previous_start, previous_end)
    assert periods.current.days == periods.previous.days
    assert periods.requested_as_of == as_of
    assert bool(periods.warnings) == clipped


def test_full_calendar_months_preserve_their_actual_unequal_lengths():
    periods = full_months(2024, 3)
    assert periods.current == DateWindow(date(2024, 3, 1), date(2024, 4, 1))
    assert periods.previous == DateWindow(date(2024, 2, 1), date(2024, 3, 1))
    assert periods.current.days == 31 and periods.previous.days == 29
    assert periods.mode == "full_months"


def test_adjacent_previous_period_preserves_leap_day_without_timezone_conversion():
    actual = previous_period(DateWindow(date(2024, 3, 1), date(2024, 3, 3)))
    assert actual.previous == DateWindow(date(2024, 2, 28), date(2024, 3, 1))


def test_exact_absolute_relative_change_and_evidence_sets_use_the_same_records():
    previous = value(8011, -29500, date(2026, 2, 2))
    current = value(8012, -46000, date(2026, 3, 2))
    result = compared((previous, current))
    actual = metric(result)
    assert actual.comparable
    assert actual.current_observed == Money(46000, "USD", 2)
    assert actual.previous_observed == Money(29500, "USD", 2)
    assert actual.observed_change == actual.absolute_change == Money(16500, "USD", 2)
    assert (actual.relative_change.numerator, actual.relative_change.denominator) == (33, 59)
    assert actual.current_ids == (current.record.posting.id,)
    assert actual.previous_ids == (previous.record.posting.id,)
    contributors = [item for item in result.groups[0].contributors if item.dimension == "merchant"]
    assert len(contributors) == 1
    assert contributors[0].change.absolute_change == actual.absolute_change


def test_zero_previous_net_has_a_defined_absolute_change_and_undefined_relative_change():
    result = compared(
        (
            value(8021, -500, date(2026, 2, 1)),
            value(8022, 500, date(2026, 2, 2), kind="refund"),
            value(8023, -1000, date(2026, 3, 2)),
        )
    )
    actual = metric(result)
    assert actual.comparable and actual.previous_observed == Money(0, "USD", 2)
    assert actual.absolute_change == Money(1000, "USD", 2)
    assert actual.relative_change is None
    assert "zero_baseline" in actual.warnings


def test_negative_refund_baseline_is_not_a_misleading_percentage():
    actual = metric(
        compared(
            (
                value(8031, 2000, date(2026, 2, 2), kind="refund"),
                value(8032, 1000, date(2026, 3, 2), kind="refund"),
            )
        )
    )
    assert actual.previous_observed == Money(-2000, "USD", 2)
    assert actual.absolute_change == Money(1000, "USD", 2)
    assert actual.relative_change is None
    assert "negative_baseline" in actual.warnings


@pytest.mark.parametrize(
    "current_options,previous_options",
    [
        ({"proofs": False}, {}),
        ({}, {"proofs": False}),
        ({"accounts": (ACCOUNT, UUID(int=802))}, {}),
        ({"family": "b" * 64}, {}),
    ],
)
def test_missing_history_new_account_or_source_switch_withholds_definitive_change(
    current_options, previous_options
):
    actual = metric(
        compared(
            (value(8041, -1000, date(2026, 2, 2)), value(8042, -500, date(2026, 3, 2))),
            current_options=current_options,
            previous_options=previous_options,
        )
    )
    assert actual.observed_change == Money(-500, "USD", 2)
    assert not actual.comparable
    assert actual.absolute_change is None and actual.relative_change is None
    assert actual.warnings


def test_changed_classification_policy_cannot_be_presented_as_a_definitive_trend():
    values = (value(8051, -1000, date(2026, 2, 2)), value(8052, -500, date(2026, 3, 2)))
    current = snapshot(values, PERIODS.current)
    previous = replace(snapshot(values, PERIODS.previous), classification_policy="historical-v0")
    actual = metric(compare(current, previous, PERIODS))
    assert not actual.comparable and actual.absolute_change is None
    assert "classification_policy_changed" in actual.warnings


def test_current_end_exclusive_does_not_borrow_a_later_transaction():
    values = (
        value(8061, -1000, date(2026, 2, 2)),
        value(8062, -500, date(2026, 3, 3)),
        value(8063, -9000, date(2026, 3, 4)),
    )
    actual = metric(compared(values))
    assert actual.current_observed == Money(500, "USD", 2)
    assert actual.current_ids == (values[1].record.posting.id,)


def test_new_currency_has_no_invented_zero_previous_total():
    values = (
        value(8071, -1000, date(2026, 2, 2)),
        value(8072, -500, date(2026, 3, 2)),
        value(8073, -2000, date(2026, 3, 2), currency="EUR"),
    )
    actual = metric(compared(values), currency="EUR")
    assert actual.current_observed == Money(2000, "EUR", 2)
    assert actual.previous_observed is None
    assert actual.absolute_change is None and not actual.comparable


def test_date_window_rejects_datetime_and_overlapping_periods():
    with pytest.raises(FinancialValidation):
        DateWindow(datetime(2026, 3, 1, tzinfo=timezone.utc), date(2026, 3, 4))
    with pytest.raises(FinancialValidation):
        PeriodPair(PERIODS.current, DateWindow(date(2026, 3, 2), date(2026, 3, 5)))
