"""Literal calendar/evidence examples for the pure recurrence methodology."""

from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.recurring_series import (
    DetectionRequest,
    RecurringHint,
    SeriesCoverage,
    detect,
)
from test_economic_contributions_invariants import contribution
from test_income_cashflow_invariants import typed

ACCOUNT = UUID(int=50)
REQUEST = DetectionRequest(date(2026, 1, 1), date(2026, 3, 11), date(2026, 3, 10))


def source(identity, day, minor=-1500, *, kind="expense", **changes):
    return contribution(
        typed(
            identity,
            minor,
            day=day,
            account=ACCOUNT,
            kind=kind,
            code="income.salary" if kind == "income" else "expenses.utilities",
            **{"merchant": "Synthetic recurring merchant", **changes},
        )
    )


def proof(request=REQUEST, *, kind="expense", **changes):
    metric, basis = (
        ("economic_income", "account_activity")
        if kind == "income"
        else ("gross_spending", "account_activity")
        if kind == "expense"
        else ("net_cash_movement", "cash_movement")
    )
    values = {
        "metric_id": metric,
        "definition_version": "1",
        "basis": basis,
        "currency": "USD",
        "exponent": 2,
        "status": "ready",
        "missing_requirements": (),
        "warnings": (),
        "value": None,
        "observed_subset_available": True,
        "comparison_eligible": True,
        "profile_id": "synthetic-recurring-only",
        "profile_version": "fixture-v1",
        "profile_revision": "a" * 64,
        **changes,
    }
    return SeriesCoverage(ACCOUNT, request.start, request.end_exclusive, MetricReadiness(**values))


def monthly(*, amounts=(-1500, -1500, -1500), **changes):
    return tuple(
        source(index + 1, date(2026, month, 1), minor, **changes)
        for index, (month, minor) in enumerate(zip((1, 2, 3), amounts, strict=True))
    )


def test_three_monthly_observations_have_actual_evidence_exact_amount_and_estimated_range():
    actual = detect(monthly(), REQUEST, (proof(),)).candidates[0]
    assert actual.cadence == "monthly"
    assert actual.status == "inferred"
    assert actual.evidence_level == "moderate"
    assert actual.typical_amount == actual.min_amount == actual.max_amount == Money(1500, "USD", 2)
    assert actual.transaction_ids == (UUID(int=1), UUID(int=2), UUID(int=3))
    assert actual.source_revisions == (1, 1, 1)
    assert actual.next_expected.start == date(2026, 3, 29)
    assert actual.next_expected.end_inclusive == date(2026, 4, 4)
    assert "next_date_is_estimate" in actual.warnings
    assert actual.missing_requirements == ()


@pytest.mark.parametrize(
    "dates,cadence",
    [
        ((date(2026, 1, 2), date(2026, 1, 9), date(2026, 1, 16), date(2026, 1, 23)), "weekly"),
        (
            (
                date(2026, 1, 2),
                date(2026, 1, 16),
                date(2026, 1, 30),
                date(2026, 2, 13),
                date(2026, 2, 27),
                date(2026, 3, 13),
            ),
            "biweekly",
        ),
        (
            (
                date(2026, 1, 15),
                date(2026, 1, 31),
                date(2026, 2, 15),
                date(2026, 2, 28),
                date(2026, 3, 15),
                date(2026, 3, 31),
            ),
            "semimonthly",
        ),
        ((date(2025, 7, 31), date(2025, 10, 31), date(2026, 1, 31)), "quarterly"),
        ((date(2024, 1, 31), date(2025, 1, 31), date(2026, 1, 31)), "annual"),
    ],
)
def test_calendar_cadences_do_not_replace_semimonthly_with_fourteen_days(dates, cadence):
    request = DetectionRequest(date(2024, 1, 1), date(2026, 4, 1), date(2026, 3, 31))
    values = tuple(source(index + 1, day, 250000, kind="income") for index, day in enumerate(dates))
    actual = detect(values, request, (proof(request, kind="income"),)).candidates[0]
    assert actual.cadence == cadence
    if cadence == "annual":
        assert actual.evidence_level == "low"
        assert actual.status == "needs_review"
        assert "annual_recurrence_tentative" in actual.warnings


def test_month_end_and_weekend_shift_are_observed_date_tolerance_not_rewritten_dates():
    request = DetectionRequest(date(2026, 1, 1), date(2026, 4, 1), date(2026, 3, 31))
    values = tuple(
        source(index + 1, day)
        for index, day in enumerate((date(2026, 1, 30), date(2026, 2, 27), date(2026, 3, 31)))
    )
    actual = detect(values, request, (proof(request),)).candidates[0]
    assert actual.cadence == "monthly"
    assert actual.last_observed_date == date(2026, 3, 31)
    assert tuple(item.record.posting.date for item in values) == (
        date(2026, 1, 30),
        date(2026, 2, 27),
        date(2026, 3, 31),
    )


def test_variable_utility_keeps_observed_range_and_lower_median_without_prediction_probability():
    actual = detect(monthly(amounts=(-7001, -14001, -9001)), REQUEST, (proof(),)).candidates[0]
    assert actual.cadence == "monthly" and actual.variable
    assert actual.typical_amount == Money(9001, "USD", 2)
    assert actual.min_amount == Money(7001, "USD", 2)
    assert actual.max_amount == Money(14001, "USD", 2)
    assert "variable_observed_amount" in actual.warnings
    assert not hasattr(actual, "confidence") and not hasattr(actual, "guaranteed_amount")


def test_even_observation_median_is_an_observed_integer_not_rounded_half_minor():
    values = monthly()[:2]
    values = (values[0], source(2, date(2026, 2, 1), -1501))
    actual = detect(values, REQUEST, (proof(),)).candidates[0]
    assert actual.typical_amount == Money(1500, "USD", 2)
    assert actual.status == "needs_review" and actual.evidence_level == "low"


def test_alternating_monthly_utility_amounts_do_not_disappear_as_unsupported_bimonthly_lanes():
    request = DetectionRequest(date(2026, 1, 1), date(2026, 7, 1), date(2026, 6, 30))
    values = tuple(
        source(index, date(2026, index, 1), -10000 if index % 2 else -15000)
        for index in range(1, 7)
    )
    actual = detect(values, request, (proof(request),))
    assert len(actual.candidates) == 1
    item = actual.candidates[0]
    assert item.cadence == "monthly" and item.variable
    assert item.min_amount == Money(10000, "USD", 2)
    assert item.max_amount == Money(15000, "USD", 2)
    assert len(item.transaction_ids) == 6 and actual.ignored_transaction_ids == ()


def test_same_merchant_overlapping_amount_lanes_are_separate_reviewable_streams():
    values = tuple(
        source(identity, date(2026, month, day), amount)
        for identity, (month, day, amount) in enumerate(
            (
                (1, 2, -1500),
                (1, 20, -2500),
                (2, 2, -1500),
                (2, 20, -2500),
                (3, 2, -1500),
                (3, 20, -2500),
            ),
            1,
        )
    )
    request = DetectionRequest(date(2026, 1, 1), date(2026, 4, 1), date(2026, 3, 31))
    result = detect(values, request, (proof(request),))
    assert len(result.candidates) == 2
    assert {c.typical_amount.amount_minor for c in result.candidates} == {1500, 2500}
    assert all(c.cadence == "monthly" and len(c.transaction_ids) == 3 for c in result.candidates)
    assert all("same_merchant_multiple_streams" in c.warnings for c in result.candidates)
    assert len({c.key for c in result.candidates}) == 2


def test_semimonthly_same_amount_expense_may_be_two_subscriptions_and_stays_ambiguous():
    request = DetectionRequest(date(2026, 1, 1), date(2026, 4, 1), date(2026, 3, 31))
    dates = (
        date(2026, 1, 15),
        date(2026, 1, 31),
        date(2026, 2, 15),
        date(2026, 2, 28),
        date(2026, 3, 15),
        date(2026, 3, 31),
    )
    values = tuple(source(index + 1, day) for index, day in enumerate(dates))
    actual = detect(values, request, (proof(request),)).candidates[0]
    assert actual.cadence == "ambiguous"
    assert actual.status == "needs_review" and actual.next_expected is None
    assert "possible_multiple_subscriptions" in actual.warnings


@pytest.mark.parametrize(
    "changes",
    [
        {"status": "unknown"},
        {"status": "not_ready", "missing_requirements": ("fresh_source_history",)},
        {"comparison_eligible": False},
        {"profile_revision": None},
        {"basis": "economic_purpose"},
        {"currency": "EUR"},
    ],
)
def test_incomplete_stale_or_incompatible_history_never_proves_missing_payment_cancellation(
    changes,
):
    request = DetectionRequest(date(2026, 1, 1), date(2026, 6, 1), date(2026, 5, 31))
    actual = detect(monthly(), request, (proof(request, **changes),)).candidates[0]
    assert actual.status == "needs_review" and actual.evidence_level == "low"
    assert "missing_observation_not_cancellation" in actual.warnings
    assert actual.missing_requirements


def test_actual_coverage_through_evaluation_can_only_mark_possibly_inactive_not_ended():
    request = DetectionRequest(date(2026, 1, 1), date(2026, 6, 1), date(2026, 5, 31))
    actual = detect(monthly(), request, (proof(request),)).candidates[0]
    assert actual.status == "possibly_inactive"
    assert actual.status != "ended"
    assert "expected_observation_missing" in actual.warnings


def test_same_canonical_delivery_deduplicates_and_conflicting_payload_is_rejected():
    values = monthly()
    assert detect(values + values, REQUEST) == detect(values, REQUEST)
    changed = replace(values[0], reasons=("changed_current_input",))
    with pytest.raises(FinancialValidation):
        detect(values + (changed,), REQUEST)


def test_current_evidence_changes_invalidate_revision_without_reassigning_stable_candidate_key():
    values = monthly()
    original = detect(values, REQUEST).candidates[0]
    changed = replace(values[1], record=replace(values[1].record, classification_revision=2))
    current = detect((values[0], changed, values[2]), REQUEST).candidates[0]
    assert current.key == original.key
    assert current.evidence_revision != original.evidence_revision


@pytest.mark.parametrize("kind", ["transfer", "credit_card_repayment", "financing"])
def test_repayment_and_financing_streams_are_never_expense_subscriptions(kind):
    values = monthly(kind=kind)
    actual = detect(values, REQUEST, (proof(kind=kind),)).candidates[0]
    assert actual.kind == ("card_repayment" if kind == "credit_card_repayment" else kind)
    assert "not_subscription_expense" in actual.warnings


def test_refunds_unknowns_missing_merchant_and_out_of_window_dates_do_not_form_subscriptions():
    values = monthly(kind="refund", amounts=(1500, 1500, 1500))
    assert detect(values, REQUEST).candidates == ()
    values = monthly(merchant=None)
    assert detect(values, REQUEST).candidates == ()
    future = tuple(source(index + 1, date(2026, month, 1)) for index, month in enumerate((4, 5, 6)))
    assert detect(future, REQUEST).candidates == ()


def test_large_integer_magnitude_and_currency_separation_remain_exact():
    values = monthly(amounts=(-MAX_MINOR, -MAX_MINOR, -MAX_MINOR))
    eur = tuple(
        replace(
            v,
            record=replace(
                v.record,
                posting=replace(
                    v.record.posting, id=UUID(int=10 + index), amount=Money(-MAX_MINOR, "EUR", 2)
                ),
            ),
            parts=tuple(replace(p, amount=Money(-MAX_MINOR, "EUR", 2)) for p in v.parts),
            cash_movement=Money(-MAX_MINOR, "EUR", 2),
        )
        for index, v in enumerate(values)
    )
    actual = detect(values + eur, REQUEST)
    assert len(actual.candidates) == 2
    assert {c.typical_amount.currency for c in actual.candidates} == {"USD", "EUR"}
    assert all(c.typical_amount.amount_minor == MAX_MINOR for c in actual.candidates)


def test_minimum_signed_value_is_not_clipped_when_positive_magnitude_cannot_fit_money():
    values = monthly(amounts=(-(2**63),) * 3)
    with pytest.raises(FinancialValidation):
        detect(values, REQUEST)


def hint(value, **changes):
    return RecurringHint(
        **{
            "transaction_id": value.record.posting.id,
            "source_revision": value.record.posting.source_revision,
            "provider": "fingoal",
            "rule_version": "stored-enrichment-v1",
            "reference_revision": "b" * 64,
            **changes,
        }
    )


def test_one_current_stored_hint_creates_only_low_review_evidence_without_guessed_date_or_cadence():
    value = monthly()[0]
    assert detect((value,), REQUEST, (proof(),)).candidates == ()
    actual = detect((value,), REQUEST, (proof(),), hints=(hint(value),)).candidates[0]
    assert actual.cadence == "ambiguous" and actual.next_expected is None
    assert actual.status == "needs_review" and actual.evidence_level == "low"
    assert actual.transaction_ids == (value.record.posting.id,)
    assert "provider_recurring_hint_not_verified_series" in actual.warnings


def test_stale_or_unselected_hint_cannot_create_a_candidate_or_widen_the_observation_set():
    value = monthly()[0]
    stale = hint(value, source_revision=2)
    foreign = hint(value, transaction_id=UUID(int=900))
    assert detect((value,), REQUEST, hints=(stale, foreign)).candidates == ()


def test_current_hint_provenance_changes_evidence_revision_without_changing_candidate_identity():
    value = monthly()[0]
    first = detect((value,), REQUEST, hints=(hint(value),)).candidates[0]
    changed = detect(
        (value,), REQUEST, hints=(hint(value, reference_revision="c" * 64),)
    ).candidates[0]
    assert first.key == changed.key
    assert first.evidence_revision != changed.evidence_revision


def test_identical_hint_delivery_is_idempotent_but_conflicting_current_hints_are_rejected():
    value = monthly()[0]
    current = hint(value)
    assert detect((value,), REQUEST, hints=(current, current)) == detect(
        (value,), REQUEST, hints=(current,)
    )
    with pytest.raises(FinancialValidation):
        detect((value,), REQUEST, hints=(current, hint(value, reference_revision="c" * 64)))


@pytest.mark.parametrize("kind,minor", [("refund", 1500), ("unknown", -1500)])
def test_positive_recurring_hint_cannot_override_unresolved_or_refund_economic_meaning(kind, minor):
    value = source(1, date(2026, 1, 1), minor, kind=kind)
    assert detect((value,), REQUEST, hints=(hint(value),)).candidates == ()


@pytest.mark.parametrize(
    "start,end,evaluated",
    [
        (date(2026, 1, 1), date(2026, 1, 1), date(2026, 1, 1)),
        (date(2000, 1, 1), date(2026, 1, 1), date(2026, 1, 1)),
    ],
)
def test_detection_period_is_explicit_date_only_and_bounded(start, end, evaluated):
    with pytest.raises(FinancialValidation):
        DetectionRequest(start, end, evaluated)
