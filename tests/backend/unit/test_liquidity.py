"""Independent contract vectors and adversarial cash-planning boundaries."""

from dataclasses import replace
from datetime import date, timedelta
from uuid import uuid4

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.liquidity import CashAccount, estimate
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.planning_inputs import (
    AmountRange,
    Coverage,
    DateRange,
    Occurrence,
    PlanningInput,
    Reserve,
)

DAY = date(2026, 12, 1)
WORKSPACE, ACCOUNT = uuid4(), uuid4()


def money(value):
    return Money(value, "USD", 2)


def inputs(days=11, reserve=50000):
    return PlanningInput(
        WORKSPACE,
        (ACCOUNT,),
        "USD",
        2,
        DAY,
        DAY + timedelta(days=days),
        (Reserve(uuid4(), money(reserve), "minimum_floor"),),
        Coverage(True, True, True),
    )


def occurrence(minor=160800, day=1, kind="bill", **changes):
    return Occurrence(
        **{
            "id": uuid4(),
            "account_id": ACCOUNT,
            "kind": kind,
            "amount": AmountRange(money(minor), money(minor)),
            "due": DateRange(DAY + timedelta(days=day), DAY + timedelta(days=day)),
            **changes,
        }
    )


def run(amount=285000, events=None, plan=None, **options):
    return estimate(
        plan or inputs(),
        (occurrence(),) if events is None else events,
        (CashAccount(ACCOUNT, WORKSPACE, money(amount), uuid4()),),
        DAY,
        context_kind="personal",
        **options,
    )


def test_f2_036_example_a_exact_daily_floor():
    result = run()
    assert result.readiness == "ready"
    assert result.primary.estimate == money(74200)
    assert result.primary.daily_allowance == money(6745)
    assert result.primary.daily_allowance.amount_minor * 11 <= 74200


def test_f2_037_early_shortfall_is_not_covered_by_later_paycheck():
    bill, income = occurrence(60000), occurrence(100000, 3, "expected_income")
    result = run(50000, (bill, income), inputs(reserve=10000), include_confirmed_income=True)
    assert result.primary.estimate == result.conditional.estimate == money(0)
    assert result.primary.reserve_shortfall == result.conditional.reserve_shortfall == money(20000)
    assert result.primary.nominal_cash_shortfall == money(10000)
    assert result.primary.ending_cash == money(-10000)
    assert result.conditional.ending_cash == money(90000)
    assert result.primary.minimum_headroom_date == DAY + timedelta(days=1)


def test_liq01_primary_never_uses_future_income_even_when_confirmed():
    result = run(
        50000,
        (occurrence(100000, 1, "expected_income"), occurrence(60000, 3)),
        inputs(reserve=10000),
        include_confirmed_income=True,
    )
    assert result.primary.estimate == money(0)
    assert result.primary.reserve_shortfall == money(20000)
    assert result.conditional.estimate == money(40000)
    assert result.conditional.ending_cash == money(90000)
    assert result.primary.income_assumptions == ()
    assert result.conditional.income_assumptions[0][1:] == (DAY + timedelta(days=1), money(100000))


def test_f2_042_same_day_outflows_precede_conditional_income():
    result = run(
        50000,
        (occurrence(60000, 1), occurrence(100000, 1, "expected_income")),
        inputs(reserve=10000),
        include_confirmed_income=True,
    )
    assert result.conditional.reserve_shortfall == money(20000)


def test_ranges_use_maximum_earliest_outflow_minimum_latest_income():
    bill = occurrence(
        100, amount=AmountRange(money(100), money(200)), due=DateRange(DAY, DAY + timedelta(days=3))
    )
    income = occurrence(
        300,
        kind="expected_income",
        amount=AmountRange(money(300), money(500)),
        due=DateRange(DAY, DAY + timedelta(days=2)),
    )
    result = run(150, (income, bill), inputs(reserve=0), include_confirmed_income=True)
    assert result.conditional.minimum_cash == money(-50)
    assert result.conditional.ending_cash == money(250)
    assert result.conditional.minimum_headroom_date == DAY


def test_f2_039_available_already_includes_pending_hold():
    assert run(90000, (), inputs(reserve=0)).primary.estimate == money(90000)


def test_f2_040_named_reserve_overlap_is_subtracted_once():
    bill = occurrence(60000)
    plan = replace(
        inputs(reserve=0), reserves=(Reserve(uuid4(), money(80000), "incremental", (bill.id,)),)
    )
    result = run(100000, (bill,), plan)
    assert result.reserve == money(20000)
    assert result.primary.estimate == money(20000)


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"reserves": None}, "reserve_semantics_unknown"),
        ({"coverage": Coverage(True, None, True)}, "obligations_coverage_unconfirmed"),
        ({"coverage": Coverage(None, True, True)}, "accounts_coverage_unconfirmed"),
        ({"coverage": Coverage(True, True, None)}, "essential_spending_coverage_unconfirmed"),
    ],
)
def test_liq03_unknown_critical_input_withholds_value(change, reason):
    result = run(plan=replace(inputs(), **change))
    assert result.primary is result.starting_cash is None
    assert reason in result.missing_requirements


@pytest.mark.parametrize("state", ["matched_pending", "settled", "needs_review"])
def test_unproven_payment_reflection_never_deducts_again_or_claims_ready(state):
    result = run(events=(occurrence(state=state),))
    assert result.readiness == "not_ready" and result.primary is None


def test_unknown_conditional_income_does_not_block_primary():
    result = run(
        events=(occurrence(kind="expected_income", amount=None),), include_confirmed_income=True
    )
    assert result.primary is not None and result.conditional is None
    assert result.conditional_missing == ("occurrence_amount_unknown",)


def test_liq02_zero_is_known_missing_is_null():
    assert run(0, (), inputs(reserve=0)).primary.estimate == money(0)
    result = estimate(
        inputs(),
        (),
        (CashAccount(ACCOUNT, WORKSPACE, None, uuid4()),),
        DAY,
        context_kind="personal",
    )
    assert result.primary is None and "known_available_cash_required" in result.missing_requirements


def test_business_cannot_fund_personal_and_unknown_balance_cannot_be_omitted():
    with pytest.raises(FinancialValidation):
        estimate(
            inputs(),
            (),
            (CashAccount(ACCOUNT, uuid4(), money(1200000), uuid4()),),
            DAY,
            context_kind="personal",
        )
    with pytest.raises(FinancialValidation):
        estimate(inputs(), (), (), DAY, context_kind="personal")


def test_unproven_already_excluded_reserve_withholds():
    plan = replace(inputs(), reserves=(Reserve(uuid4(), money(500), "already_excluded"),))
    assert run(plan=plan).missing_requirements == ("excluded_reserve_reflection_unverified",)


def test_no_outside_horizon_and_dismissed_commitment_deductions():
    assert run(
        500, (occurrence(600, 11), occurrence(900, state="dismissed")), inputs(reserve=0)
    ).primary.estimate == money(500)


def test_cash_result_overflow_fails_closed():
    with pytest.raises(FinancialValidation):
        run(
            MAX_MINOR,
            (occurrence(MAX_MINOR, kind="expected_income"),),
            inputs(reserve=0),
            include_confirmed_income=True,
        )


@pytest.mark.parametrize("cash", [-500, 0, 1, 100, 100000])
def test_primary_income_invariance_and_event_permutation(cash):
    bills = (occurrence(100, 2), occurrence(200, 1))
    income = occurrence(100000, 0, "expected_income")
    plain = run(cash, bills, inputs(reserve=50)).primary
    with_income = run(cash, (income, *reversed(bills)), inputs(reserve=50)).primary
    assert plain == with_income
    assert plain.estimate.amount_minor == max(0, cash - 350)
    assert plain.reserve_shortfall.amount_minor == max(0, 350 - cash)


def test_known_two_account_cash_requires_both_observations_and_no_duplicate():
    second, observation = uuid4(), uuid4()
    plan = replace(inputs(reserve=0), account_ids=(ACCOUNT, second))
    with pytest.raises(FinancialValidation):
        estimate(
            plan,
            (),
            (
                CashAccount(ACCOUNT, WORKSPACE, money(500), observation),
                CashAccount(second, WORKSPACE, money(500), observation),
            ),
            DAY,
            context_kind="personal",
        )


def test_business_result_is_separately_named_and_bounded_to_its_context():
    result = estimate(
        inputs(reserve=0),
        (),
        (CashAccount(ACCOUNT, WORKSPACE, money(1200000), uuid4()),),
        DAY,
        context_kind="business",
    )
    assert result.metric_id == "business_unallocated_cash"
    assert result.primary.estimate == money(1200000)


def test_overdue_bill_is_an_immediate_obligation_and_unknown_date_withholds():
    result = run(500, (occurrence(600, -1),), inputs(reserve=0))
    assert result.primary.minimum_headroom_date == DAY
    assert result.primary.nominal_cash_shortfall == money(100)
    unknown = run(events=(occurrence(due=None),))
    assert unknown.primary is None and "occurrence_date_unknown" in unknown.missing_requirements
