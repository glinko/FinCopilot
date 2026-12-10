"""Planning policy is metric-specific and requires an actual planning producer."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone

from fincopilot_financial_domain.metric_readiness import (
    ClockRule,
    MetricAccount,
    MetricProfile,
    MetricRequest,
    MetricRule,
    MetricWindow,
    assess_metric,
)
from fincopilot_financial_domain.quality import AccountEvidence
from test_liquidity import DAY, inputs, occurrence, run

NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
ORIGIN = "mock_balance_observation_v1"


def window(report=None):
    return MetricWindow(
        (
            MetricAccount(
                AccountEvidence(
                    "USD",
                    2,
                    balance_present=True,
                    balance_as_of=NOW,
                    balance_time_trusted=True,
                    balance_kind="cash",
                    available_cash_present=True,
                ),
                balance_origin=ORIGIN,
            ),
        ),
        planning_report=report,
    )


def request():
    return MetricRequest(
        "safe_to_spend_estimate",
        "cash_movement",
        DAY,
        inputs().end_exclusive,
        NOW + timedelta(minutes=1),
    )


def policy(metric="safe_to_spend_estimate", age=timedelta(hours=2)):
    return MetricProfile(
        "explicit-planning-example",
        "v1",
        (MetricRule(metric, balance=ClockRule(age, frozenset({ORIGIN}))),),
    )


def test_no_other_metric_age_can_qualify_even_a_calculated_plan():
    result = assess_metric(window(run()), request(), policy("observed_cash_available"))
    assert (
        result.status == "unknown" and "metric_policy_unconfigured" in result.missing_requirements
    )


def test_actual_plan_and_own_age_are_both_required_without_history_inference():
    absent = assess_metric(window(), request(), policy())
    assert (
        absent.status == "unknown" and "planning_inputs_unavailable" in absent.missing_requirements
    )
    ready = assess_metric(window(run()), request(), policy())
    assert ready.status in {"ready", "ready_with_warnings"} and ready.missing_requirements == ()
    stale = assess_metric(window(run()), request(), policy(age=timedelta(seconds=10)))
    assert stale.status == "not_ready" and "fresh_balance_required" in stale.missing_requirements


def test_wrong_horizon_or_unknown_actual_plan_remains_withheld():
    wrong_date = assess_metric(
        window(run()), replace(request(), start=DAY + timedelta(days=1)), policy()
    )
    assert "current_matching_planning_inputs_required" in wrong_date.missing_requirements
    unknown = assess_metric(window(run(events=(occurrence(amount=None),))), request(), policy())
    assert (
        unknown.status == "not_ready"
        and "occurrence_amount_unknown" in unknown.missing_requirements
    )
