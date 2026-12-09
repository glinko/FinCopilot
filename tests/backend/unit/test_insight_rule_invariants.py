"""Independent exact rule oracles over the actual recurrence/comparison producers."""

import hashlib
import json
from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.insight_rules import (
    CurrencyThreshold,
    ObservationPolicy,
    RulePolicy,
    evaluate,
    render,
)
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.planning_inputs import AmountRange, DateRange, Occurrence
from fincopilot_financial_domain.recurring_series import DetectionRequest, SeriesCoverage, detect
from test_economic_contributions_invariants import contribution
from test_income_cashflow_invariants import income as actual_income
from test_income_cashflow_invariants import ready as income_readiness
from test_income_cashflow_invariants import typed
from test_period_trend_invariants import PERIODS, compared, value

ACCOUNT, WORKSPACE = UUID(int=8410), UUID(int=8420)
SCOPE = "a" * 64
START, END = date(2026, 1, 1), date(2026, 5, 1)


def policy(*, price=1500, absolute=3000, numerator=3, denominator=10, limit=5, **changes):
    threshold = CurrencyThreshold("USD", 2, absolute, numerator, denominator, price)
    return RulePolicy("independent-literal-insight-thresholds", 1, (threshold,), limit, **changes)


def proof(*, account=ACCOUNT, currency="USD", status="ready", **changes):
    readiness = MetricReadiness(
        **{
            "metric_id": "gross_spending",
            "definition_version": "1",
            "basis": "account_activity",
            "currency": currency,
            "exponent": 2,
            "status": status,
            "missing_requirements": () if status == "ready" else ("history_stale",),
            "warnings": (),
            "value": None,
            "observed_subset_available": True,
            "comparison_eligible": status == "ready",
            "profile_id": "independent-price-proof",
            "profile_version": "fixture-v1",
            "profile_revision": "b" * 64,
            **changes,
        }
    )
    return SeriesCoverage(account, START, END, readiness)


def observations(amounts=(6000, 6000, 7500), *, kind="expense", **changes):
    return tuple(
        contribution(
            typed(
                8430 + index,
                -amount if kind != "income" else amount,
                day=date(2026, index + 1, 12),
                account=ACCOUNT,
                workspace=WORKSPACE,
                merchant="Independent utility",
                kind=kind,
                code="income.salary" if kind == "income" else "expenses.utilities",
                **changes,
            )
        )
        for index, amount in enumerate(amounts)
    )


def rules(values=None, *, proofs=True, as_of=date(2026, 4, 1), configured=True, **changes):
    values = observations() if values is None else tuple(values)
    current = detect(values, DetectionRequest(START, END, as_of), (proof(),) if proofs else ())
    config = changes.pop("policy", policy() if configured else None)
    return evaluate(SCOPE, current, values, policy=config, **changes)


def by_rule(batch, rule):
    return tuple(item for item in batch.items if item.rule_id == rule)


def test_relationship_review_binds_both_legs_once_and_withholds_a_missing_counterpart():
    values = observations()
    endpoints = tuple(value.record.posting.id for value in values[:2])
    (first,) = by_rule(rules(values, unresolved_evidence=(endpoints,)), "unresolved_money_movement")
    assert first.evidence_refs == tuple(sorted(endpoints))
    (reordered,) = by_rule(
        rules(values, unresolved_evidence=(endpoints[::-1], endpoints)),
        "unresolved_money_movement",
    )
    assert reordered.key == first.key and reordered.facts_revision == first.facts_revision
    assert not by_rule(
        rules(values[:1], unresolved_evidence=(endpoints,)), "unresolved_money_movement"
    )


@pytest.mark.parametrize("state", ["dismissed", "matched_pending", "settled", "needs_review"])
def test_upcoming_observation_requires_current_confirmed_unsettled_intent(state):
    item = Occurrence(
        UUID(int=8801),
        ACCOUNT,
        "bill",
        AmountRange(Money(5000, "USD", 2), Money(7000, "USD", 2)),
        DateRange(date(2026, 4, 3), date(2026, 4, 5)),
        "confirmed",
    )
    confirmed = rules(occurrences=(item,), reporting_date=date(2026, 4, 1))
    (supported,) = by_rule(confirmed, "upcoming_confirmed_commitment")
    assert dict(supported.facts)["minimum_minor"] == "5000"
    assert dict(supported.facts)["maximum_minor"] == "7000"
    assert supported.evidence_refs == (item.id,)
    assert not by_rule(
        rules(occurrences=(replace(item, state=state),), reporting_date=date(2026, 4, 1)),
        "upcoming_confirmed_commitment",
    )


@pytest.mark.parametrize("latest,triggered", [(18000, False), (19000, True)])
def test_unusual_purchase_uses_exact_median_mad_and_independent_absolute_boundary(
    latest, triggered
):
    values = observations((10000, 12000, 14000, latest))
    config = policy(observation=ObservationPolicy(3, 7000, 3, 1, 2))
    batch = rules(values, policy=config, readiness=(proof().readiness,))
    found = by_rule(batch, "unusual_transaction")
    assert bool(found) is triggered
    if found:
        facts = dict(found[0].facts)
        assert facts["baseline_numerator"] == "12000" and facts["baseline_denominator"] == "1"
        assert facts["mad_numerator"] == "2000" and facts["mad_denominator"] == "1"
        assert set(found[0].evidence_refs) == {value.record.posting.id for value in values}


def test_unusual_purchase_cannot_borrow_complete_history_from_another_currency():
    values = observations((10000, 12000, 14000, 19000), currency="EUR")
    current = detect(values, DetectionRequest(START, END, date(2026, 4, 20)), ())
    config = replace(
        policy(observation=ObservationPolicy(3, 7000, 3, 1, 2)),
        thresholds=(CurrencyThreshold("EUR", 2, 3000, 3, 10, 1500),),
    )
    assert not by_rule(
        evaluate(SCOPE, current, values, policy=config, readiness=(proof().readiness,)),
        "unusual_transaction",
    )
    (actual,) = by_rule(
        evaluate(
            SCOPE,
            current,
            values,
            policy=config,
            readiness=(proof(currency="EUR").readiness,),
        ),
        "unusual_transaction",
    )
    assert dict(actual.facts)["currency"] == "EUR"


@pytest.mark.parametrize("reporting_day,triggered", [(23, False), (24, True)])
def test_income_pattern_requires_covered_regular_stream_and_explicit_delay(
    reporting_day, triggered
):
    values = tuple(
        contribution(typed(8900 + index, 100000, account=ACCOUNT, day=date(2026, 11, day)))
        for index, day in enumerate((1, 8, 15))
    )
    income = actual_income(values, readiness=income_readiness())
    assert income.groups[0].income.complete is not None
    assert income.groups[0].sources[0].interval_days == (7, 7)
    config = policy(observation=ObservationPolicy(3, 7000, 3, 1, 2))
    current = detect((), DetectionRequest(START, END, date(2026, 4, 1)), ())
    found = by_rule(
        evaluate(
            SCOPE,
            current,
            values,
            policy=config,
            income=income,
            reporting_date=date(2026, 11, reporting_day),
        ),
        "income_pattern_changed",
    )
    assert bool(found) is triggered
    if found:
        facts = dict(found[0].facts)
        assert facts["last_date"] == "2026-11-15" and facts["expected_date"] == "2026-11-22"
        assert facts["interval_days"] == "7"
        assert set(found[0].evidence_refs) == {value.record.posting.id for value in values}
        (later,) = by_rule(
            evaluate(
                SCOPE,
                current,
                values,
                policy=config,
                income=income,
                reporting_date=date(2026, 11, 25),
            ),
            "income_pattern_changed",
        )
        assert later.key == found[0].key and later.facts_revision == found[0].facts_revision
    missing = actual_income(values)
    assert not by_rule(
        evaluate(
            SCOPE,
            current,
            values,
            policy=config,
            income=missing,
            reporting_date=date(2026, 11, reporting_day),
        ),
        "income_pattern_changed",
    )


def test_three_current_monthly_payments_support_exact_observed_increase_not_a_contract_claim():
    values = observations()
    (item,) = by_rule(rules(values), "recurring_price_increase")
    facts = dict(item.facts)
    assert facts["old_amount_minor"] == "6000"
    assert facts["new_amount_minor"] == "7500"
    assert facts["change_minor"] == "1500"
    assert facts["currency"] == "USD" and facts["currency_exponent"] == "2"
    assert facts["previous_date"] == "2026-02-12" and facts["observed_date"] == "2026-03-12"
    assert item.evidence_refs == tuple(sorted(row.record.posting.id for row in values))
    title, body = render(item)
    assert title == "Observed payment increased"
    assert "1500" in body and "does not establish a permanent price change" in body
    assert "guaranteed" not in body.lower()


@pytest.mark.parametrize("threshold,triggered", [(1499, True), (1500, True), (1501, False)])
def test_price_threshold_is_an_exact_inclusive_minor_unit_boundary(threshold, triggered):
    values = observations()
    current = detect(values, DetectionRequest(START, END, date(2026, 4, 1)), (proof(),))
    batch = evaluate(SCOPE, current, values, policy=policy(price=threshold))
    assert bool(by_rule(batch, "recurring_price_increase")) is triggered


@pytest.mark.parametrize("amounts", [(6000, 6100, 7500), (7500, 7500, 6000), (6000, 6000, 6000)])
def test_variable_previous_amounts_decreases_and_equal_amounts_do_not_claim_fixed_price_increase(
    amounts,
):
    assert not by_rule(rules(observations(amounts)), "recurring_price_increase")


@pytest.mark.parametrize("kind", ["credit_card_repayment", "transfer", "financing", "income"])
def test_settlement_financing_and_income_streams_are_not_subscription_price_increases(kind):
    values = observations(kind=kind)
    metric = "economic_income" if kind == "income" else "net_cash_movement"
    basis = "account_activity" if kind == "income" else "cash_movement"
    current = detect(
        values,
        DetectionRequest(START, END, date(2026, 4, 1)),
        (proof(metric_id=metric, basis=basis),),
    )
    assert len(current.candidates) == 1 and current.candidates[0].evidence_level == "moderate"
    assert not by_rule(
        evaluate(SCOPE, current, values, policy=policy()), "recurring_price_increase"
    )


def test_low_or_unconfigured_history_is_not_promoted_to_comparable_recurring_price_evidence():
    assert not by_rule(rules(proofs=False), "recurring_price_increase")
    values = observations()[:2]
    assert not by_rule(rules(values), "recurring_price_increase")
    assert not by_rule(rules(configured=False), "recurring_price_increase")


def test_money_above_binary_float_precision_keeps_literal_one_minor_unit_change():
    base = 2**53 + 7
    values = observations((base, base, base + 1))
    current = detect(values, DetectionRequest(START, END, date(2026, 4, 1)), (proof(),))
    (item,) = by_rule(
        evaluate(SCOPE, current, values, policy=policy(price=1)), "recurring_price_increase"
    )
    assert dict(item.facts)["old_amount_minor"] == str(base)
    assert dict(item.facts)["new_amount_minor"] == str(base + 1)
    assert dict(item.facts)["change_minor"] == "1"


def test_changed_evaluation_or_source_receipt_does_not_create_meaningfully_new_dismissed_facts():
    values = observations()
    (first,) = by_rule(rules(values), "recurring_price_increase")
    (later,) = by_rule(rules(values, as_of=date(2026, 4, 2)), "recurring_price_increase")
    bumped = tuple(
        contribution(
            replace(
                row.record,
                posting=replace(row.record.posting, source_revision=2),
                category=replace(row.record.category, source_revision=2),
            )
        )
        for row in values
    )
    (refreshed,) = by_rule(rules(bumped), "recurring_price_increase")
    assert first.key == later.key == refreshed.key
    assert first.facts_revision == later.facts_revision == refreshed.facts_revision
    assert first.facts == refreshed.facts


def test_meaningfully_changed_price_updates_facts_revision_and_scope_stays_part_of_dedup_identity():
    values = observations()
    (first,) = by_rule(rules(values), "recurring_price_increase")
    (changed,) = by_rule(rules(observations((6000, 6000, 8000))), "recurring_price_increase")
    current = detect(values, DetectionRequest(START, END, date(2026, 4, 1)), (proof(),))
    (foreign,) = by_rule(
        evaluate("c" * 64, current, values, policy=policy()), "recurring_price_increase"
    )
    assert dict(changed.facts)["change_minor"] == "2000"
    assert changed.facts_revision != first.facts_revision
    assert foreign.key != first.key


def test_missing_or_wrong_account_current_observation_cannot_be_substituted_for_candidate_evidence():
    values = observations()
    current = detect(values, DetectionRequest(START, END, date(2026, 4, 1)), (proof(),))
    assert not by_rule(
        evaluate(SCOPE, current, values[:-1], policy=policy()), "recurring_price_increase"
    )
    wrong = tuple(
        replace(
            row,
            record=replace(
                row.record, posting=replace(row.record.posting, account_id=UUID(int=8499))
            ),
        )
        for row in values
    )
    assert not by_rule(evaluate(SCOPE, current, wrong, policy=policy()), "recurring_price_increase")


@pytest.mark.parametrize(
    "absolute,numerator,denominator,expected",
    [
        (3000, 3, 10, True),
        (3001, 3, 10, False),
        (3000, 31, 100, False),
    ],
)
def test_category_increase_requires_both_exact_absolute_and_relative_thresholds(
    absolute, numerator, denominator, expected
):
    before = value(8501, -10000, PERIODS.previous.start)
    after = value(8502, -13000, PERIODS.current.start)
    current = detect((), DetectionRequest(START, END, date(2026, 4, 1)), ())
    batch = evaluate(
        SCOPE,
        current,
        (),
        trends=compared((before, after)),
        policy=policy(absolute=absolute, numerator=numerator, denominator=denominator),
    )
    found = by_rule(batch, "category_spend_increase")
    assert bool(found) is expected
    if found:
        assert dict(found[0].facts)["change_minor"] == "3000"
        assert set(found[0].evidence_refs) == {before.record.posting.id, after.record.posting.id}


def test_partial_comparison_and_zero_baseline_cannot_generate_definitive_category_growth():
    before = value(8501, -10000, PERIODS.previous.start)
    after = value(8502, -13000, PERIODS.current.start)
    current = detect((), DetectionRequest(START, END, date(2026, 4, 1)), ())
    for trends in (
        compared((before, after), current_options={"proofs": False}),
        compared((after,)),
    ):
        assert not by_rule(
            evaluate(SCOPE, current, (), trends=trends, policy=policy()), "category_spend_increase"
        )


def test_data_integrity_is_prioritized_and_dashboard_cap_does_not_destroy_full_evidence_list():
    values = observations()
    current = detect(values, DetectionRequest(START, END, date(2026, 4, 1)), (proof(),))
    not_ready = proof(status="not_ready").readiness
    batch = evaluate(SCOPE, current, values, policy=policy(limit=1), readiness=(not_ready,))
    assert len(batch.items) >= 3 and len(batch.dashboard) == 1
    assert batch.dashboard[0].rule_id == "data_quality_issue"
    assert not batch.dashboard[0].evidence_refs
    assert dict(batch.dashboard[0].facts)["reasons"] == "history_stale"


@pytest.mark.parametrize(
    "field,bad",
    [
        ("category_absolute_minor", 0),
        ("category_absolute_minor", True),
        ("category_relative_numerator", -1),
        ("category_relative_denominator", 0),
        ("price_absolute_minor", 1.5),
        ("currency_exponent", True),
    ],
)
def test_rule_configuration_rejects_coercion_and_undefined_thresholds(field, bad):
    values = {
        "currency": "USD",
        "currency_exponent": 2,
        "category_absolute_minor": 3000,
        "category_relative_numerator": 3,
        "category_relative_denominator": 10,
        "price_absolute_minor": 1500,
        field: bad,
    }
    with pytest.raises(FinancialValidation):
        CurrencyThreshold(**values)


def test_policy_currency_identity_scope_and_duplicate_source_inputs_are_not_inferred():
    threshold = policy().thresholds[0]
    with pytest.raises(FinancialValidation):
        RulePolicy("independent-policy", 1, (threshold, threshold))
    assert policy().threshold("EUR", 2) is None
    values = observations()
    current = detect(values, DetectionRequest(START, END, date(2026, 4, 1)), (proof(),))
    with pytest.raises(FinancialValidation):
        evaluate("unverified-scope", current, values, policy=policy())
    with pytest.raises(FinancialValidation):
        evaluate(SCOPE, current, values + values[:1], policy=policy())


def test_template_keys_and_exact_money_facts_are_bound_to_the_selected_rule():
    (item,) = by_rule(rules(), "recurring_price_increase")
    assert item.title_key == "recurring_price_increase.title"
    assert item.body_key == "recurring_price_increase.body"
    assert Money(int(dict(item.facts)["new_amount_minor"]), "USD", 2) - Money(
        int(dict(item.facts)["old_amount_minor"]), "USD", 2
    ) == Money(1500, "USD", 2)
    with pytest.raises(FinancialValidation):
        replace(item, title_key="unverified.freeform.title")


@pytest.mark.parametrize("fault", ["missing", "extra", "fraction", "wrong_delta", "wrong_currency"])
def test_a_consistent_fingerprint_does_not_authorize_unverified_template_parameters(fault):
    (item,) = by_rule(rules(), "recurring_price_increase")
    facts = dict(item.facts)
    if fault == "missing":
        facts.pop("currency")
    elif fault == "extra":
        facts["unverified_claim"] = "a guaranteed future saving"
    elif fault == "fraction":
        facts["new_amount_minor"] = "7500.5"
    elif fault == "wrong_delta":
        facts["change_minor"] = "1499"
    else:
        facts["currency"] = "unreviewed"
    pairs = tuple(sorted(facts.items()))
    # Rebind the public content digest, so rejection proves fact validation,
    # rather than merely detecting an accidentally stale digest.
    revision = hashlib.sha256(
        json.dumps(
            (item.rule_id, item.rule_version, pairs, item.evidence_refs),
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        ).encode()
    ).hexdigest()
    with pytest.raises(FinancialValidation):
        replace(item, facts=pairs, facts_revision=revision)
