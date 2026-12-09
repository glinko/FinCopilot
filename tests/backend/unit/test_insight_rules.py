"""Public rule policy and template examples; no hosted/provider proof."""

from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest
from fincopilot_api.analytics_scope import AnalyticsQuery, OwnerSelection
from fincopilot_api.insight_rules import _identity_scope
from fincopilot_api.tenancy import TenantScope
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
from fincopilot_financial_domain.period_trends import (
    Contributor,
    DateWindow,
    ExactRatio,
    MetricComparison,
    PeriodPair,
    TrendGroup,
    TrendReport,
)
from fincopilot_financial_domain.planning_inputs import AmountRange, DateRange, Occurrence
from fincopilot_financial_domain.recurring_series import DetectionReport

SCOPE = "b" * 64
THRESHOLD = CurrencyThreshold("USD", 2, 200, 1, 5, 1500)
POLICY = RulePolicy("synthetic-insight-examples", 1, (THRESHOLD,), 2)
EMPTY = DetectionReport((), (), ())


def test_confirmed_upcoming_range_is_exact_and_settlement_or_unknowns_withhold():
    occurrence = Occurrence(
        UUID(int=90),
        UUID(int=91),
        "bill",
        AmountRange(Money(5000, "USD", 2), Money(6000, "USD", 2)),
        DateRange(date(2026, 11, 4), date(2026, 11, 6)),
    )
    batch = evaluate(SCOPE, EMPTY, (), occurrences=(occurrence,), reporting_date=date(2026, 11, 1))
    (item,) = batch.items
    assert item.rule_id == "upcoming_confirmed_commitment"
    assert dict(item.facts)["maximum_minor"] == "6000"
    assert item.evidence_refs == (occurrence.id,)
    assert "5000 and 6000" in render(item)[1]
    for change in (
        {"state": "settled"},
        {"state": "matched_pending"},
        {"state": "needs_review"},
        {"amount": None},
        {"due": None},
        {"kind": "expected_income"},
    ):
        assert not evaluate(
            SCOPE,
            EMPTY,
            (),
            occurrences=(replace(occurrence, **change),),
            reporting_date=date(2026, 11, 1),
        ).items
    changed = evaluate(
        SCOPE,
        EMPTY,
        (),
        occurrences=(
            replace(occurrence, amount=AmountRange(Money(7000, "USD", 2), Money(7000, "USD", 2))),
        ),
        reporting_date=date(2026, 11, 2),
    ).items[0]
    assert changed.key == item.key and changed.facts_revision != item.facts_revision


@pytest.mark.parametrize(
    "values",
    [
        (2, 100, 3, 1, 1),
        (3, 0, 3, 1, 1),
        (3, 100, 0, 1, 1),
        (3, 100, 3, 0, 1),
        (3, 100, 3, 1, -1),
        (True, 100, 3, 1, 1),
    ],
)
def test_robust_observation_policy_requires_explicit_valid_bounded_values(values):
    with pytest.raises(FinancialValidation):
        ObservationPolicy(*values)


def test_observation_settings_bind_versioned_policy_without_becoming_money_facts():
    first = replace(POLICY, observation=ObservationPolicy(3, 100, 3, 1, 1))
    second = replace(first, observation=ObservationPolicy(3, 100, 4, 1, 1))
    assert first.revision != second.revision


def test_anomaly_absolute_minor_threshold_never_falls_back_to_unconfigured_currency():
    from test_economic_contributions_invariants import contribution
    from test_income_cashflow_invariants import ready, typed

    values = tuple(
        contribution(
            typed(
                900 + index,
                -amount,
                kind="expense",
                code="expenses.utilities",
                currency="EUR",
                account=UUID(int=99),
                day=date(2026, 1, index + 1),
            )
        )
        for index, amount in enumerate((100, 100, 100, 1000))
    )
    configured = replace(POLICY, observation=ObservationPolicy(3, 100, 3, 1, 1))
    proof = ready(metrics=("gross_spending",), currency="EUR")
    assert not evaluate(SCOPE, EMPTY, values, policy=configured, readiness=proof).items
    configured = replace(configured, thresholds=(replace(THRESHOLD, currency="EUR"),))
    assert [
        item.rule_id
        for item in evaluate(SCOPE, EMPTY, values, policy=configured, readiness=proof).items
    ] == ["unusual_transaction"]


def test_relationship_review_is_one_item_with_both_current_endpoints_and_no_partial_fallback():
    from test_economic_contributions_invariants import contribution
    from test_income_cashflow_invariants import typed

    debit = contribution(typed(950, -20000, kind="expense", code="expenses.utilities"))
    credit = contribution(typed(951, 20000))
    endpoints = (debit.record.posting.id, credit.record.posting.id)
    result = evaluate(
        SCOPE,
        EMPTY,
        (debit, credit),
        unresolved_evidence=(endpoints, tuple(reversed(endpoints))),
        unresolved_refs=endpoints,
    )
    (item,) = result.items
    assert item.rule_id == "unresolved_money_movement"
    assert item.evidence_refs == tuple(sorted(endpoints))
    assert dict(item.facts) == {"reason": "unresolved_relationship"}
    assert not evaluate(SCOPE, EMPTY, (debit,), unresolved_evidence=(endpoints,)).items


def trend(*, comparable=True, ratio=ExactRatio(1, 5), previous=1000, current=1200):
    change = MetricComparison(
        "net_spending",
        Money(current, "USD", 2),
        Money(previous, "USD", 2),
        Money(current - previous, "USD", 2),
        Money(current - previous, "USD", 2) if comparable else None,
        ratio if comparable else None,
        comparable,
        (),
        (UUID(int=1),),
        (UUID(int=2),),
    )
    periods = PeriodPair(
        DateWindow(date(2026, 9, 1), date(2026, 10, 1)),
        DateWindow(date(2026, 8, 2), date(2026, 9, 1)),
    )
    return TrendReport(
        periods,
        (TrendGroup("USD", 2, (), (Contributor("category", "expenses.food", change),), ()),),
        (),
    )


def test_exact_threshold_boundary_requires_both_configured_conditions():
    items = evaluate(SCOPE, EMPTY, (), trends=trend(), policy=POLICY).items
    assert len(items) == 1
    item = items[0]
    assert item.rule_id == "category_spend_increase"
    assert dict(item.facts)["change_minor"] == "200"
    assert item.evidence_refs == (UUID(int=1), UUID(int=2))
    assert "200 minor units of USD" in render(item)[1]
    strict = replace(POLICY, thresholds=(replace(THRESHOLD, category_absolute_minor=201),))
    assert evaluate(SCOPE, EMPTY, (), trends=trend(), policy=strict).items == ()
    strict = replace(POLICY, thresholds=(replace(THRESHOLD, category_relative_numerator=2),))
    assert evaluate(SCOPE, EMPTY, (), trends=trend(), policy=strict).items == ()


def test_observed_partial_delta_and_undefined_ratio_never_fire_a_comparable_claim():
    assert evaluate(SCOPE, EMPTY, (), trends=trend(comparable=False), policy=POLICY).items == ()
    assert evaluate(SCOPE, EMPTY, (), trends=trend(ratio=None), policy=POLICY).items == ()
    assert evaluate(SCOPE, EMPTY, (), trends=trend()).items == ()


def test_policy_has_no_hidden_currency_fallback_and_versioned_content_is_exact():
    eur = replace(POLICY, thresholds=(replace(THRESHOLD, currency="EUR"),))
    assert evaluate(SCOPE, EMPTY, (), trends=trend(), policy=eur).items == ()
    assert eur.revision != POLICY.revision
    assert replace(POLICY, version=2).revision != POLICY.revision
    assert replace(POLICY, dashboard_limit=1).revision != POLICY.revision


@pytest.mark.parametrize(
    "change",
    [
        {"category_absolute_minor": 0},
        {"price_absolute_minor": True},
        {"category_relative_denominator": 0},
        {"category_relative_numerator": 0.2},
        {"currency": "CAD"},
        {"currency_exponent": 1},
    ],
)
def test_invalid_policy_configuration_does_not_become_a_product_default(change):
    with pytest.raises(FinancialValidation):
        replace(THRESHOLD, **change)


def test_quality_rule_requires_real_named_missing_evidence_and_has_priority():
    proof = MetricReadiness(
        "gross_spending",
        "1",
        "account_activity",
        "USD",
        2,
        "unknown",
        ("metric_policy_unconfigured",),
        (),
        None,
        True,
        False,
        None,
        None,
        None,
    )
    result = evaluate(SCOPE, EMPTY, (), trends=trend(), policy=POLICY, readiness=(proof,))
    assert len(result.items) == 2
    assert result.items[0].rule_id == "data_quality_issue"
    assert result.items[0].evidence_refs == ()
    assert result.dashboard == result.items
    assert "No missing amount is treated as zero" in render(result.items[0])[1]
    assert (
        evaluate(SCOPE, EMPTY, (), readiness=(replace(proof, missing_requirements=()),)).items == ()
    )


def test_threshold_only_change_never_changes_meaningful_observed_facts_revision():
    first = evaluate(SCOPE, EMPTY, (), trends=trend(), policy=POLICY).items[0]
    other = replace(
        POLICY, version=2, thresholds=(replace(THRESHOLD, category_absolute_minor=100),)
    )
    second = evaluate(SCOPE, EMPTY, (), trends=trend(), policy=other).items[0]
    assert first.key == second.key and first.facts_revision == second.facts_revision
    changed = evaluate(SCOPE, EMPTY, (), trends=trend(current=1250), policy=POLICY).items[0]
    assert first.key == changed.key and first.facts_revision != changed.facts_revision


def test_unrecognized_quality_reason_or_state_cannot_enter_a_verified_template():
    proof = MetricReadiness(
        "gross_spending",
        "1",
        "account_activity",
        "USD",
        2,
        "unknown",
        ("injected content",),
        (),
        None,
        True,
        False,
        None,
        None,
        None,
    )
    with pytest.raises(FinancialValidation):
        evaluate(SCOPE, EMPTY, (), readiness=(proof,))


def test_dismissal_identity_does_not_bind_rotating_authority_or_report_clock():
    tenant = TenantScope(UUID(int=1), UUID(int=2), 1, 1, "tenant_user")
    query = AnalyticsQuery(
        view="personal",
        workspace_ids=(UUID(int=3),),
        account_ids=(UUID(int=4),),
        start=date(2026, 1, 1),
        end_exclusive=date(2026, 2, 1),
    )
    first = OwnerSelection(query, tenant, (UUID(int=4),), "a" * 64, "b" * 64)
    changed = replace(
        first,
        tenant=replace(tenant, membership_version=2),
        scope_key="c" * 64,
        authority_revision="d" * 64,
    )
    assert _identity_scope(first) == _identity_scope(changed)
    changed = replace(
        changed,
        query=query.model_copy(
            update={"start": date(2026, 2, 1), "end_exclusive": date(2026, 3, 1)}
        ),
    )
    assert _identity_scope(first) == _identity_scope(changed)
    assert _identity_scope(first) != _identity_scope(replace(first, account_ids=(UUID(int=5),)))
