"""Independent literal planning-input oracles; no balance/forecast is fabricated."""

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.planning_inputs import (
    AmountRange,
    Coverage,
    DateRange,
    Occurrence,
    PlanningInput,
    Reserve,
    prepare,
)

DAY = date(2026, 11, 1)
WORKSPACE, ACCOUNT = UUID(int=8110), UUID(int=8111)


def money(minor=0, currency="USD"):
    return Money(minor, currency, 2)


def inputs(*, reserves=(), coverage=Coverage(True, True, True), **changes):
    return PlanningInput(
        **{
            "workspace_id": WORKSPACE,
            "account_ids": (ACCOUNT,),
            "currency": "USD",
            "currency_exponent": 2,
            "start": DAY,
            "end_exclusive": DAY + timedelta(days=30),
            "reserves": reserves,
            "coverage": coverage,
            **changes,
        }
    )


def occurrence(identity=8120, *, minor=5000, maximum=None, day=None, **changes):
    return Occurrence(
        **{
            "id": UUID(int=identity),
            "account_id": ACCOUNT,
            "kind": "bill",
            "amount": AmountRange(money(minor), money(maximum or minor)),
            "due": DateRange(day or DAY, day or DAY),
            **changes,
        }
    )


def test_explicit_zero_reserve_is_known_and_unknown_reserve_is_not_zero():
    explicit = prepare(inputs(), (), DAY)
    unknown = prepare(inputs(reserves=None), (), DAY)
    assert explicit.readiness == "ready"
    assert explicit.reserve_floor == explicit.incremental_reserve == money(0)
    assert unknown.readiness == "not_ready"
    assert unknown.reserve_floor is None and unknown.incremental_reserve is None
    assert "reserve_semantics_unknown" in unknown.missing_requirements
    assert explicit.estimate is None and unknown.estimate is None


@pytest.mark.parametrize("key", ["accounts", "obligations", "essential_spending"])
@pytest.mark.parametrize("answer", [None, False])
def test_every_critical_coverage_answer_must_be_explicitly_confirmed(key, answer):
    value = replace(Coverage(True, True, True), **{key: answer})
    result = prepare(inputs(coverage=value), (occurrence(),), DAY)
    assert result.readiness == "not_ready" and result.estimate is None
    assert key + "_coverage_unconfirmed" in result.missing_requirements
    assert len(result.outflows) == 1  # Missing planning answers do not erase observed inputs.


def test_expected_income_remains_separate_even_when_bigger_than_all_outflows():
    bill = occurrence(minor=60000, day=DAY + timedelta(days=1))
    payday = occurrence(8121, kind="expected_income", minor=100000, day=DAY + timedelta(days=3))
    result = prepare(inputs(), (payday, bill), DAY)
    assert tuple(row.id for row in result.outflows) == (bill.id,)
    assert tuple(row.id for row in result.conditional_income) == (payday.id,)
    assert result.estimate is None
    assert [row.occurrence.id for row in result.calendar] == [bill.id, payday.id]


def test_unknown_expected_income_does_not_withhold_a_confirmed_no_income_primary_plan():
    bill = occurrence()
    unknown_payday = occurrence(8121, kind="expected_income", amount=None, due=None)
    result = prepare(inputs(), (bill, unknown_payday), DAY)
    assert result.readiness == "ready" and not result.missing_requirements
    assert tuple(row.id for row in result.outflows) == (bill.id,)
    assert result.conditional_missing
    assert result.estimate is None


def test_incremental_reserve_covering_bill_is_subtracted_once_using_exact_upper_amount():
    bill = occurrence(minor=4000, maximum=5000)
    reserve = Reserve(UUID(int=8130), money(10000), "incremental", (bill.id,))
    result = prepare(inputs(reserves=(reserve,)), (bill,), DAY)
    assert result.readiness == "ready"
    assert result.incremental_reserve == money(5000)
    assert result.outflows == (bill,)
    assert bill.amount.maximum + result.incremental_reserve == money(10000)


def test_bill_larger_than_overlapping_reserve_keeps_whole_bill_and_no_negative_reserve():
    bill = occurrence(minor=12000)
    reserve = Reserve(UUID(int=8130), money(10000), "incremental", (bill.id,))
    result = prepare(inputs(reserves=(reserve,)), (bill,), DAY)
    assert result.incremental_reserve == money(0)
    assert result.outflows[0].amount.maximum == money(12000)
    assert result.readiness == "ready"


def test_same_bill_cannot_cover_two_reserves_and_create_an_optimistic_estimate():
    bill = occurrence()
    reserves = tuple(
        Reserve(UUID(int=identity), money(10000), "incremental", (bill.id,))
        for identity in (8130, 8131)
    )
    result = prepare(inputs(reserves=reserves), (bill,), DAY)
    assert result.readiness == "not_ready" and result.estimate is None
    assert result.reserve_floor is None and result.incremental_reserve is None
    assert "reserve_overlap_unresolved" in result.missing_requirements


@pytest.mark.parametrize("covered", ["missing", "income", "dismissed", "outside"])
def test_unverified_reserve_coverage_withholds_instead_of_assuming_the_reserve_is_spent(covered):
    item = occurrence()
    identity = item.id
    if covered == "missing":
        identity = UUID(int=8199)
    elif covered == "income":
        item = replace(item, kind="expected_income")
    elif covered == "dismissed":
        item = replace(item, state="dismissed")
    elif covered == "outside":
        item = replace(item, due=DateRange(DAY + timedelta(days=30), DAY + timedelta(days=30)))
    reserve = Reserve(UUID(int=8130), money(10000), "incremental", (identity,))
    result = prepare(inputs(reserves=(reserve,)), (item,), DAY)
    assert result.readiness == "not_ready"
    assert result.incremental_reserve is None and result.estimate is None


def test_minimum_floor_and_already_excluded_cash_do_not_become_duplicate_incremental_reserves():
    floor = Reserve(UUID(int=8130), money(2000), "minimum_floor")
    excluded = Reserve(UUID(int=8131), money(9000), "already_excluded")
    result = prepare(inputs(reserves=(floor, excluded)), (), DAY)
    assert result.reserve_floor == money(2000)
    assert result.incremental_reserve == money(0)


@pytest.mark.parametrize("mode", ["minimum_floor", "already_excluded"])
def test_nonincremental_reserve_cannot_also_claim_to_cover_a_bill(mode):
    with pytest.raises(FinancialValidation):
        Reserve(UUID(int=8130), money(2000), mode, (UUID(int=8120),))


def test_conflicting_floor_and_duplicate_reserve_identity_are_rejected_atomically():
    floor = Reserve(UUID(int=8130), money(2000), "minimum_floor")
    with pytest.raises(FinancialValidation):
        inputs(reserves=(floor, replace(floor, id=UUID(int=8131))))
    with pytest.raises(FinancialValidation):
        inputs(reserves=(floor, floor))


@pytest.mark.parametrize("state", ["matched_pending", "settled"])
def test_bank_match_is_not_scheduled_twice_or_treated_as_proven_available_cash_reflection(state):
    item = occurrence(state=state)
    result = prepare(inputs(), (item,), DAY)
    assert not result.outflows
    assert result.calendar[0].presentation == state
    assert result.readiness == "not_ready" and result.estimate is None
    assert "cash_reflection_unverified" in result.missing_requirements


def test_unknown_bill_date_or_amount_is_visible_for_review_and_never_synthetic_zero():
    first = occurrence(amount=None)
    second = occurrence(8121, due=None)
    result = prepare(inputs(), (first, second), DAY)
    assert not result.outflows and len(result.calendar) == 2
    assert all(row.presentation == "needs_review" for row in result.calendar)
    assert {"occurrence_amount_unknown", "occurrence_date_unknown"} <= set(
        result.missing_requirements
    )
    assert result.estimate is None


def test_calendar_keeps_overdue_unknown_date_ranges_and_excludes_only_future_horizon_start():
    overdue = occurrence(day=DAY - timedelta(days=1))
    ranged = occurrence(8121, due=DateRange(DAY + timedelta(days=29), DAY + timedelta(days=35)))
    after = occurrence(8122, day=DAY + timedelta(days=30))
    result = prepare(inputs(), (after, ranged, overdue), DAY)
    assert tuple(row.id for row in result.outflows) == (ranged.id, overdue.id)
    assert [row.presentation for row in result.calendar] == [
        "overdue_unmatched",
        "confirmed_upcoming",
    ]
    assert result.calendar[1].occurrence.due == ranged.due  # No invented/clipped exact due date.


@pytest.mark.parametrize("days", [0, -1, 31])
def test_horizon_is_one_to_thirty_actual_date_only_days(days):
    with pytest.raises(FinancialValidation):
        inputs(end_exclusive=DAY + timedelta(days=days))


def test_foreign_account_currency_duplicates_and_timestamp_dates_are_not_coerced():
    with pytest.raises(FinancialValidation):
        prepare(inputs(), (occurrence(account_id=UUID(int=8190)),), DAY)
    with pytest.raises(FinancialValidation):
        prepare(
            inputs(), (occurrence(amount=AmountRange(money(100, "EUR"), money(100, "EUR"))),), DAY
        )
    with pytest.raises(FinancialValidation):
        prepare(inputs(), (occurrence(), occurrence()), DAY)
    with pytest.raises(FinancialValidation):
        inputs(account_ids=(ACCOUNT, ACCOUNT))
    with pytest.raises(FinancialValidation):
        inputs(start=datetime(2026, 11, 1, tzinfo=timezone.utc))


def test_large_minor_units_stay_exact_and_overflow_is_not_silently_clipped():
    huge = 2**53 + 7
    reserve = Reserve(UUID(int=8130), money(huge + 99), "incremental", (UUID(int=8120),))
    result = prepare(inputs(reserves=(reserve,)), (occurrence(minor=huge),), DAY)
    assert result.incremental_reserve == money(99)
    with pytest.raises(FinancialValidation):
        prepare(
            inputs(
                reserves=(
                    Reserve(UUID(int=8131), money(MAX_MINOR), "incremental"),
                    Reserve(UUID(int=8132), money(1), "incremental"),
                )
            ),
            (),
            DAY,
        )


def test_moving_reporting_day_requires_plan_review_and_does_not_rewrite_inputs():
    plan = inputs()
    result = prepare(plan, (occurrence(),), DAY + timedelta(days=1))
    assert result.readiness == "not_ready"
    assert "planning_date_requires_review" in result.missing_requirements
    assert plan.start == DAY and result.estimate is None
