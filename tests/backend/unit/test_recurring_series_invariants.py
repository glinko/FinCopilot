"""Independent literal cadence oracles; source records never imply an obligation."""

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.recurring_series import (
    DetectionRequest,
    SeriesCoverage,
    detect,
)
from test_economic_contributions_invariants import contribution
from test_income_cashflow_invariants import typed

ACCOUNT, WORKSPACE = UUID(int=710), UUID(int=1000)
START, END = date(2026, 1, 1), date(2026, 5, 1)


def observations(days, *, amounts=None, kind="expense", account=ACCOUNT, **changes):
    values = amounts or [-1599] * len(days)
    code = "income.salary" if kind == "income" else "expenses.utilities"
    merchant = changes.pop("merchant", "Independent synthetic merchant")
    return tuple(
        contribution(
            typed(
                7100 + index,
                minor,
                kind=kind,
                code=code,
                day=day,
                account=account,
                workspace=WORKSPACE,
                merchant=merchant,
                **changes,
            )
        )
        for index, (day, minor) in enumerate(zip(days, values, strict=True))
    )


def coverage(account=ACCOUNT, *, start=START, end=END, kind="expense", **changes):
    metric = "economic_income" if kind == "income" else "gross_spending"
    proof = MetricReadiness(
        **{
            "metric_id": metric,
            "definition_version": "1",
            "basis": "account_activity",
            "currency": "USD",
            "exponent": 2,
            "status": "ready",
            "missing_requirements": (),
            "warnings": (),
            "value": None,
            "observed_subset_available": True,
            "comparison_eligible": True,
            "profile_id": "independent-recurring-fixture",
            "profile_version": "fixture-v1",
            "profile_revision": "a" * 64,
            **changes,
        }
    )
    return SeriesCoverage(account, start, end, proof)


def report(values, *, start=START, end=END, evaluated=date(2026, 4, 1), proofs=()):
    return detect(tuple(values), DetectionRequest(start, end, evaluated), tuple(proofs))


def only(result):
    assert len(result.candidates) == 1
    return result.candidates[0]


def test_three_monthly_observations_have_actual_evidence_not_confirmed_obligation():
    values = observations([date(2026, month, 12) for month in (1, 2, 3)])
    item = only(report(values, proofs=(coverage(),)))
    assert item.cadence == "monthly"
    assert item.typical_amount == item.min_amount == item.max_amount == Money(1599, "USD", 2)
    assert item.transaction_ids == tuple(value.record.posting.id for value in values)
    assert item.last_observed_date == date(2026, 3, 12)
    assert item.status != "confirmed"
    assert item.next_expected.start <= date(2026, 4, 12) <= item.next_expected.end_inclusive
    assert not hasattr(item, "confidence")


def test_fourteen_day_salary_crosses_month_boundaries_without_becoming_twice_monthly():
    days = [date(2026, 1, 2) + timedelta(days=14 * index) for index in range(6)]
    item = only(report(observations(days, kind="income", amounts=[210000] * 6)))
    assert item.cadence == "biweekly"
    assert item.kind == "income" and item.direction == "inflow"
    assert item.typical_amount == Money(210000, "USD", 2)


def test_salary_on_fifteenth_and_month_end_is_semimonthly_not_fourteen_day():
    days = [
        date(2026, 1, 15),
        date(2026, 1, 31),
        date(2026, 2, 15),
        date(2026, 2, 28),
        date(2026, 3, 15),
        date(2026, 3, 31),
    ]
    item = only(report(observations(days, kind="income", amounts=[210000] * 6)))
    assert item.cadence == "semimonthly"


def test_calendar_month_end_across_february_is_monthly():
    item = only(report(observations([date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31)])))
    assert item.cadence == "monthly"
    assert item.next_expected.start <= date(2026, 4, 30) <= item.next_expected.end_inclusive


def test_weekend_shift_does_not_change_salary_into_a_new_cadence():
    item = only(
        report(
            observations(
                [date(2026, 1, 30), date(2026, 2, 27), date(2026, 3, 31)],
                kind="income",
                amounts=[250000] * 3,
            )
        )
    )
    assert item.cadence == "monthly"


def test_variable_utilities_keep_exact_observed_range_and_robust_typical_amount():
    values = observations(
        [date(2026, month, 10) for month in (1, 2, 3, 4)],
        amounts=[-10001, -14003, -12002, -90000],
    )
    item = only(report(values, evaluated=date(2026, 4, 11)))
    assert item.cadence == "monthly" and item.variable
    assert item.min_amount == Money(10001, "USD", 2)
    assert item.max_amount == Money(90000, "USD", 2)
    assert item.typical_amount == Money(12002, "USD", 2)


def test_alternating_bill_amounts_do_not_destroy_the_observed_monthly_series():
    values = observations(
        [date(2026, month, 10) for month in range(1, 7)],
        amounts=[-10000, -15000, -10000, -15000, -10000, -15000],
    )
    item = only(report(values, end=date(2026, 7, 1), evaluated=date(2026, 6, 11)))
    assert item.cadence == "monthly" and item.variable
    assert len(item.transaction_ids) == 6
    assert item.min_amount == Money(10000, "USD", 2)
    assert item.max_amount == Money(15000, "USD", 2)


def test_two_observations_are_low_evidence_and_not_a_confirmed_series():
    item = only(report(observations([date(2026, 1, 12), date(2026, 2, 12)])))
    assert item.evidence_level == "low"
    assert item.status != "confirmed"


def test_two_annual_observations_remain_tentative_even_with_complete_coverage():
    start, end = date(2024, 1, 1), date(2027, 1, 1)
    item = only(
        report(
            observations([date(2025, 2, 10), date(2026, 2, 10)]),
            start=start,
            end=end,
            evaluated=date(2026, 2, 11),
            proofs=(coverage(start=start, end=end),),
        )
    )
    assert item.cadence == "annual" and item.evidence_level == "low"
    assert item.status != "confirmed"


def test_same_merchant_two_repeated_amounts_never_silently_become_one_subscription():
    days = [date(2026, month, 8) for month in (1, 2, 3)]
    first = observations(days, amounts=[-1000] * 3)
    second = tuple(
        replace(
            value,
            record=replace(
                value.record,
                posting=replace(value.record.posting, id=UUID(int=7300 + index)),
            ),
        )
        for index, value in enumerate(observations(days, amounts=[-2500] * 3))
    )
    result = report(first + second)
    assert len(result.candidates) == 2
    assert {item.typical_amount.amount_minor for item in result.candidates} == {1000, 2500}
    assert all(item.warnings for item in result.candidates)
    assert all(len(item.transaction_ids) == 3 for item in result.candidates)


def test_unknown_history_after_missed_date_never_claims_cancellation_or_definite_inactivity():
    values = observations([date(2026, month, 12) for month in (1, 2, 3)])
    stale = coverage(
        status="unknown",
        comparison_eligible=False,
        missing_requirements=("history_stale",),
    )
    item = only(report(values, evaluated=date(2026, 4, 30), proofs=(stale,)))
    assert item.status not in {"ended", "possibly_inactive", "confirmed"}
    assert item.missing_requirements or item.warnings


def test_same_merchant_across_two_accounts_does_not_combine_evidence():
    days = [date(2026, month, 12) for month in (1, 2, 3)]
    first = observations(days)
    second = tuple(
        replace(
            value,
            record=replace(
                value.record,
                posting=replace(value.record.posting, id=UUID(int=7400 + index)),
            ),
        )
        for index, value in enumerate(observations(days, account=UUID(int=711)))
    )
    result = report(first + second)
    assert len(result.candidates) == 2
    assert {item.account_id for item in result.candidates} == {ACCOUNT, UUID(int=711)}
    assert all(len(item.transaction_ids) == 3 for item in result.candidates)


def test_identical_current_delivery_is_counted_once_in_a_series():
    values = observations([date(2026, month, 12) for month in (1, 2, 3)])
    item = only(report(values + (values[0],)))
    assert len(item.transaction_ids) == 3


def test_conflicting_duplicate_identity_is_rejected_instead_of_selecting_one_version():
    values = observations([date(2026, month, 12) for month in (1, 2, 3)])
    conflict = replace(
        values[0],
        record=replace(
            values[0].record,
            posting=replace(values[0].record.posting, source_revision=2),
            category=replace(values[0].record.category, source_revision=2),
        ),
    )
    with pytest.raises(FinancialValidation):
        report(values + (conflict,))


def test_source_revision_changes_evidence_without_fabricating_a_new_stable_series():
    values = observations([date(2026, month, 12) for month in (1, 2, 3)])
    changed = contribution(
        replace(
            values[0].record,
            posting=replace(values[0].record.posting, source_revision=2),
            category=replace(values[0].record.category, source_revision=2),
        )
    )
    original, corrected = only(report(values)), only(report((changed,) + values[1:]))
    assert original.key == corrected.key
    assert original.evidence_revision != corrected.evidence_revision


def test_unknown_merchant_label_does_not_join_unrelated_repeated_amounts():
    values = observations(
        [date(2026, month, 12) for month in (1, 2, 3)], merchant="Unknown merchant"
    )
    result = report(values)
    assert result.candidates == ()
    assert set(result.ignored_transaction_ids) == {value.record.posting.id for value in values}


def test_pending_and_future_observations_cannot_supply_the_third_posted_occurrence():
    values = observations([date(2026, month, 12) for month in (1, 2, 3)])
    pending = contribution(
        replace(values[2].record, posting=replace(values[2].record.posting, status="pending"))
    )
    actual = only(report(values[:2] + (pending,)))
    assert len(actual.transaction_ids) == 2 and actual.evidence_level == "low"
    future = only(report(values, evaluated=date(2026, 3, 1)))
    assert len(future.transaction_ids) == 2


@pytest.mark.parametrize(
    "kind,expected",
    [
        ("transfer", "transfer"),
        ("credit_card_repayment", "card_repayment"),
        ("financing", "financing"),
    ],
)
def test_repeating_transfers_and_settlements_are_not_expense_subscriptions(kind, expected):
    actual = only(report(observations([date(2026, month, 12) for month in (1, 2, 3)], kind=kind)))
    assert actual.kind == expected
    assert "not_subscription_expense" in actual.warnings


def test_large_monetary_values_remain_integer_minor_units():
    item = only(
        report(
            observations(
                [date(2026, month, 12) for month in (1, 2, 3)],
                amounts=[-MAX_MINOR, -MAX_MINOR + 1, -MAX_MINOR + 2],
            )
        )
    )
    assert item.typical_amount == Money(MAX_MINOR - 1, "USD", 2)
    assert item.min_amount == Money(MAX_MINOR - 2, "USD", 2)
    assert type(item.typical_amount.amount_minor) is int


def test_date_time_is_not_accepted_as_a_transaction_reporting_date_window():
    with pytest.raises(FinancialValidation):
        DetectionRequest(datetime(2026, 1, 1, tzinfo=timezone.utc), END, date(2026, 4, 1))


def test_half_open_window_does_not_borrow_next_period_to_create_a_series():
    values = observations([date(2026, 1, 12), date(2026, 2, 12), date(2026, 3, 1)])
    item = only(report(values, end=date(2026, 3, 1), evaluated=date(2026, 2, 28)))
    assert len(item.transaction_ids) == 2
    assert item.evidence_level == "low"
