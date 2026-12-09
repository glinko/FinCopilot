"""Independent readiness oracles; explicit synthetic policies are not product SLAs."""

from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime, timedelta, timezone

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import (
    ClockRule,
    MetricAccount,
    MetricProfile,
    MetricRequest,
    MetricRule,
    MetricWindow,
    assess_metric,
)
from fincopilot_financial_domain.quality import AccountEvidence, RecordEvidence

NOW = datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
DAY = date(2026, 11, 25)
HISTORY_ORIGIN = "mock-bounded-snapshot-v1"
BALANCE_ORIGIN = "mock_balance_observation_v1"


def request(metric="cash_inflows", basis="cash_movement", **updates):
    return MetricRequest(metric, basis, DAY, DAY + timedelta(days=1), NOW, **updates)


def rule(metric="cash_inflows", *, age=timedelta(hours=2)):
    if metric.startswith("observed_"):
        return MetricRule(metric, balance=ClockRule(age, frozenset({BALANCE_ORIGIN})))
    if metric in {"safe_to_spend_estimate", "business_unallocated_cash"}:
        return MetricRule(
            metric,
            balance=ClockRule(age, frozenset({BALANCE_ORIGIN})),
        )
    return MetricRule(metric, history=ClockRule(age, frozenset({HISTORY_ORIGIN})))


def profile(metric="cash_inflows", *, version="test-v1", age=timedelta(hours=2)):
    return MetricProfile("independent-synthetic-only", version, (rule(metric, age=age),))


def account(**updates):
    evidence = AccountEvidence(
        currency="USD",
        exponent=2,
        balance_present=True,
        balance_as_of=NOW,
        balance_time_trusted=True,
        source_synced_at=NOW,
        local_ingestion_at=NOW,
        last_transaction_date=DAY,
        history_status="complete",
        history_start=DAY,
        history_end=DAY,
        history_generation_verified=True,
        connection_state="active",
        balance_kind="cash",
        available_cash_present=True,
    )
    return MetricAccount(replace(evidence, **updates), BALANCE_ORIGIN, HISTORY_ORIGIN)


def window(value=None, **updates):
    return MetricWindow(
        (value or account(),), (RecordEvidence(True, False, True, True, True, True),), **updates
    )


def test_unconfigured_policy_never_borrows_ages_or_origins_from_another_metric():
    selected = request()
    for configured in (None, profile("observed_cash_current")):
        result = assess_metric(window(), selected, configured)
        assert result.status == "unknown" and result.value is None
        assert result.comparison_eligible is False
        assert "metric_policy_unconfigured" in result.missing_requirements
        assert result.observed_subset_available is True
    assert assess_metric(window(), selected, profile()).status == "ready"


def test_metric_rule_without_an_explicit_age_does_not_inherit_a_freshness_default():
    configured = MetricProfile(
        "explicit-unconfigured-test",
        "test-v1",
        (MetricRule("cash_inflows", history=ClockRule(None, frozenset({HISTORY_ORIGIN}))),),
    )
    result = assess_metric(window(), request(), configured)
    assert result.status == "unknown" and result.value is None
    assert "history_age_unconfigured" in result.missing_requirements
    assert result.comparison_eligible is False


@pytest.mark.parametrize(
    "age,status,missing",
    [
        pytest.param(timedelta(0), "ready", None, id="fresh-complete"),
        pytest.param(timedelta(hours=2), "ready", None, id="explicit-boundary"),
        pytest.param(
            timedelta(hours=2, microseconds=1),
            "not_ready",
            "fresh_history_required",
            id="stale-complete",
        ),
        pytest.param(
            -timedelta(seconds=1), "unknown", "trusted_history_clock", id="future-source-clock"
        ),
    ],
)
def test_raw_complete_history_requires_the_metric_specific_source_clock(age, status, missing):
    value = account(source_synced_at=NOW - age)
    result = assess_metric(window(value), request(), profile())
    assert value.evidence.history_status == "complete"
    assert result.status == status and result.value is None
    assert result.observed_subset_available is True
    assert result.comparison_eligible is (status == "ready")
    if missing is not None:
        assert missing in result.missing_requirements


@pytest.mark.parametrize("change", ["missing-clock", "missing-origin", "unverified-generation"])
def test_recent_local_write_or_asserted_origin_cannot_supply_trusted_history(change):
    value = account(source_synced_at=None) if change == "missing-clock" else account()
    if change == "missing-origin":
        value = replace(value, history_origin=None)
    elif change == "unverified-generation":
        value = account(history_generation_verified=False)
    result = assess_metric(window(value), request(), profile())
    assert result.status == "unknown" and result.value is None
    assert result.comparison_eligible is False
    assert value.evidence.local_ingestion_at == NOW and value.evidence.last_transaction_date == DAY


def test_client_asserted_or_unsupported_clock_origins_cannot_enter_metric_evidence():
    with pytest.raises(FinancialValidation):
        replace(account(), history_origin="client-verified-source")
    with pytest.raises(FinancialValidation):
        ClockRule(timedelta(hours=2), frozenset({"client-verified-source"}))
    with pytest.raises(FinancialValidation):
        ClockRule(timedelta(hours=2), frozenset())


def test_different_metrics_can_use_different_explicit_age_rules_without_global_fallback():
    value = account(source_synced_at=NOW - timedelta(hours=3))
    configured = MetricProfile(
        "different-metric-ages",
        "test-v1",
        (
            rule("cash_inflows", age=timedelta(hours=2)),
            rule("cash_outflows", age=timedelta(hours=4)),
        ),
    )
    assert assess_metric(window(value), request("cash_inflows"), configured).status == "not_ready"
    assert assess_metric(window(value), request("cash_outflows"), configured).status == "ready"


def test_fresh_complete_history_and_category_flags_do_not_prove_economic_interpretation():
    result = assess_metric(
        window(), request("gross_spending", "account_activity"), profile("gross_spending")
    )
    assert result.status == "unknown" and result.value is None
    assert result.observed_subset_available is True and result.comparison_eligible is False
    assert "economic_interpretation_unavailable" in result.missing_requirements


def test_partial_history_retains_observed_subset_but_never_establishes_comparison():
    result = assess_metric(window(account(history_status="partial")), request(), profile())
    assert result.status == "not_ready" and result.value is None
    assert result.observed_subset_available is True and result.comparison_eligible is False
    assert "qualified_period_history" in result.missing_requirements
    assert "partial_history" in result.warnings


def test_interval_gap_or_truncated_selected_scope_cannot_become_a_comparable_total():
    selected = request()
    outside = replace(selected, start=DAY - timedelta(days=1))
    result = assess_metric(window(), outside, profile())
    assert result.status == "not_ready" and result.comparison_eligible is False
    assert "qualified_period_history" in result.missing_requirements
    for incomplete in (window(accounts_truncated=True), window(records_truncated=True)):
        result = assess_metric(incomplete, selected, profile())
        assert result.status in {"unknown", "not_ready"}
        assert result.value is None and result.comparison_eligible is False
        assert "complete_selected_scope" in result.missing_requirements


def test_provider_outage_does_not_delete_valid_observed_subset_or_imply_cancellation():
    result = assess_metric(window(account(connection_state="disconnected")), request(), profile())
    assert result.observed_subset_available is True and result.value is None
    assert "provider_unavailable_stored_facts_retained" in result.warnings
    recurring = assess_metric(
        window(account(connection_state="disconnected")),
        request("recurring_commitments", "cash_movement"),
        profile("recurring_commitments"),
    )
    assert recurring.status in {"unknown", "not_ready"} and recurring.value is None
    assert "recurrence_inputs_unavailable" in recurring.missing_requirements
    assert recurring.comparison_eligible is False


@pytest.mark.parametrize("metric", ["safe_to_spend_estimate", "business_unallocated_cash"])
def test_missing_available_cash_is_not_zero_or_a_current_balance_fallback(metric):
    configured = profile(metric)
    missing = assess_metric(
        window(account(available_cash_present=False)), request(metric, "cash_movement"), configured
    )
    assert missing.status == "not_ready" and missing.value is None
    assert "known_available_cash_required" in missing.missing_requirements
    # This presence flag comes from the collector's actual known available
    # observation, including a reliable numerical zero. It is not an estimate.
    known_zero = assess_metric(
        window(account(available_cash_present=True)), request(metric, "cash_movement"), configured
    )
    assert known_zero.status == "unknown" and known_zero.value is None
    assert "known_available_cash_required" not in known_zero.missing_requirements
    assert "planning_inputs_unavailable" in known_zero.missing_requirements
    assert known_zero.comparison_eligible is False


def test_available_observation_can_be_known_without_a_current_balance_substitute():
    configured = profile("observed_cash_available")
    selected = request("observed_cash_available", "account_activity")
    available_only = assess_metric(
        window(account(balance_present=False, available_cash_present=True)), selected, configured
    )
    assert available_only.status == "ready" and available_only.value is None
    current_only = assess_metric(
        window(account(balance_present=True, available_cash_present=False)), selected, configured
    )
    assert current_only.status == "not_ready" and current_only.value is None
    assert "known_available_cash_required" in current_only.missing_requirements


def test_profile_revision_binds_full_content_even_when_an_operator_reuses_the_version_label():
    initial = profile()
    same = profile()
    changed_age = profile(age=timedelta(hours=3))
    changed_version = profile(version="test-v2")
    assert initial.revision == same.revision
    assert len(initial.revision) == 64
    assert initial.revision != changed_age.revision
    assert initial.revision != changed_version.revision
    for configured in (initial, changed_age, changed_version):
        result = assess_metric(window(), request(), configured)
        assert result.profile_id == configured.profile_id
        assert result.profile_version == configured.version
        assert result.profile_revision == configured.revision
        assert result.value is None  # Readiness never fabricates calculator output.
    with pytest.raises((FrozenInstanceError, AttributeError, TypeError)):
        initial.version = "mutated"


@pytest.mark.parametrize("age", [timedelta(0), -timedelta(seconds=1), timedelta(days=367)])
def test_explicit_clock_age_preserves_existing_policy_bounds(age):
    with pytest.raises(FinancialValidation):
        profile(age=age)


def test_profile_duplicate_metric_and_invalid_request_or_currency_are_rejected():
    with pytest.raises(FinancialValidation):
        MetricProfile("duplicate-test", "test-v1", (rule(), rule()))
    for selected in (
        lambda: request("invented_metric"),
        lambda: request("gross_spending", "recipient_contribution"),
        lambda: MetricRequest("gross_spending", "account_activity", DAY, DAY, NOW),
        lambda: MetricRequest(
            "gross_spending",
            "account_activity",
            DAY,
            DAY + timedelta(days=1),
            NOW.replace(tzinfo=None),
        ),
    ):
        with pytest.raises(FinancialValidation):
            assess_metric(window(), selected(), profile())
    with pytest.raises(FinancialValidation):
        mixed = MetricWindow((account(), account(currency="EUR")))
        assess_metric(mixed, request(), profile())


@pytest.mark.parametrize(
    "pending",
    [
        pytest.param((), id="actually-collected-empty"),
        pytest.param(
            (RecordEvidence(True, False, True, True, True, True),), id="actually-collected-pending"
        ),
    ],
)
def test_bounded_pending_evidence_is_distinct_from_uncollected_pending(pending):
    selected = request("pending_activity", "account_activity")
    configured = profile("pending_activity")
    uncollected = assess_metric(window(), selected, configured)
    assert uncollected.status == "unknown" and uncollected.value is None
    assert "pending_evidence_unavailable" in uncollected.missing_requirements
    observed = assess_metric(replace(window(), pending_records=pending), selected, configured)
    assert observed.status == "ready" and observed.value is None
    assert "pending_evidence_unavailable" not in observed.missing_requirements
    assert observed.comparison_eligible is True


def test_pending_collection_does_not_repair_partial_or_stale_history():
    selected = request("pending_activity", "account_activity")
    configured = profile("pending_activity")
    for source in (
        account(history_status="partial"),
        account(source_synced_at=NOW - timedelta(hours=3)),
    ):
        observed = assess_metric(replace(window(source), pending_records=()), selected, configured)
        assert observed.status == "not_ready" and observed.value is None
        assert observed.comparison_eligible is False
        assert "pending_evidence_unavailable" not in observed.missing_requirements


def test_pending_collection_input_retains_typed_bounded_window_contract():
    with pytest.raises(FinancialValidation):
        replace(window(), pending_records=[RecordEvidence(True, False, True, True, True, True)])
    with pytest.raises(FinancialValidation):
        replace(
            window(),
            pending_records=tuple(
                RecordEvidence(True, False, True, True, True, True) for _ in range(251)
            ),
        )


def test_recipient_metric_policy_has_no_inapplicable_or_dummy_clock_age():
    entry = MetricRule("granted_business_expenses")
    configured = MetricProfile("recipient-no-clock-test", "test-v1", (entry,))
    assert configured.rule("granted_business_expenses") == entry
    assert entry.balance is entry.history is None
    with pytest.raises(FinancialValidation):
        MetricRule(
            "granted_business_expenses",
            balance=ClockRule(timedelta(hours=2), frozenset({BALANCE_ORIGIN})),
        )
    with pytest.raises(FinancialValidation):
        MetricRule(
            "granted_business_expenses",
            history=ClockRule(timedelta(hours=2), frozenset({HISTORY_ORIGIN})),
        )
