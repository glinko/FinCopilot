from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.quality import (
    AccountEvidence,
    Metric,
    Policy,
    RecordEvidence,
    Request,
    assess,
    freshness,
)

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
POLICY = Policy("synthetic-quality-1", timedelta(hours=24), timedelta(hours=48))
REQUEST = Request(date(2026, 11, 1), date(2026, 12, 7), NOW, "spending_breakdown")


def complete_account():
    return AccountEvidence(
        "USD",
        2,
        True,
        NOW,
        True,
        NOW,
        history_status="complete",
        history_start=REQUEST.start,
        history_end=REQUEST.end,
        history_generation_verified=True,
        balance_kind="cash",
        available_cash_present=True,
    )


def record():
    return RecordEvidence(True, False, True, True, True, True)


@pytest.mark.parametrize(
    "age,state", [(0, "recent"), (24, "recent"), (25, "stale"), (-1, "unknown")]
)
def test_source_freshness_uses_explicit_boundary_and_future_is_unknown(age, state):
    assert freshness(NOW - timedelta(hours=age), NOW, POLICY.balance_max_age) == state
    assert freshness(None, NOW, POLICY.balance_max_age) == "unknown"


def test_recent_local_write_and_transaction_date_cannot_fabricate_source_freshness():
    a = replace(
        complete_account(),
        source_synced_at=None,
        local_ingestion_at=NOW,
        last_transaction_date=NOW.date(),
    )
    result = assess((a,), (record(),), REQUEST, POLICY)
    assert result.status == "unknown" and "qualified_period_history" in result.missing_requirements


@pytest.mark.parametrize(
    "changes,state",
    [
        ({"history_generation_verified": False}, "unknown"),
        ({"history_status": "unknown"}, "unknown"),
        ({"history_status": "partial"}, "not_ready"),
        ({"history_start": date(2026, 11, 2)}, "not_ready"),
        ({"source_synced_at": NOW - timedelta(hours=49)}, "not_ready"),
        ({"source_synced_at": NOW + timedelta(seconds=1)}, "unknown"),
    ],
)
def test_unbound_partial_and_stale_history_never_becomes_complete(changes, state):
    assert (
        assess((replace(complete_account(), **changes),), (record(),), REQUEST, POLICY).status
        == state
    )


def test_each_capability_has_its_own_prerequisites_and_no_fake_obligations():
    a = complete_account()
    assert assess((a,), (record(),), REQUEST, POLICY).status == "ready"
    for capability in (
        "safe_to_spend",
        "cashflow_forecast",
        "subscription_detection",
        "tax_readiness",
        "financial_health_score",
    ):
        result = assess((a,), (record(),), replace(REQUEST, capability=capability), POLICY)
        assert result.status == "unknown" and result.missing_requirements
    stale = replace(a, balance_as_of=NOW - timedelta(days=3))
    result = assess((stale,), (record(),), replace(REQUEST, capability="safe_to_spend"), POLICY)
    assert result.status == "not_ready" and "fresh_known_balances" in result.missing_requirements
    assert assess((stale,), (record(),), REQUEST, POLICY).status == "ready"


def test_overview_does_not_require_future_history_algorithm_or_enrichment():
    a = AccountEvidence("USD", 2, True, NOW, True)
    result = assess((a,), (), replace(REQUEST, capability="account_overview"), POLICY)
    assert result.status == "ready"
    assert all(
        m.ratio is None
        for name, m in result.metrics
        if name in {"categorized", "canonical_records", "enrichment_aligned"}
    )
    stale = assess(
        (replace(a, balance_as_of=NOW - timedelta(days=2)),),
        (),
        replace(REQUEST, capability="account_overview"),
        POLICY,
    )
    assert stale.status == "ready_with_warnings" and "balance_missing" in stale.warnings


def test_metrics_are_exact_eligible_sample_ratios_and_unknown_is_not_zero():
    rows = (
        record(),
        RecordEvidence(False, True, None, None, False, False),
        RecordEvidence(None, None, True, None, True, True),
    )
    result = assess((complete_account(),), rows, REQUEST, POLICY)
    m = dict(result.metrics)
    assert m["canonical_records"].numerator == m["canonical_records"].denominator == 3
    assert (
        m["categorized"].numerator == 1
        and m["categorized"].denominator is None
        and m["categorized"].ratio is None
    )
    assert m["attributed"].ratio == Decimal("0.666667")
    assert m["enrichment_aligned"].ratio is None
    assert Metric(0, 0, "empty_eligible_sample").ratio is None


def test_unknown_and_partial_dimensions_are_independent_and_truncation_is_honest():
    result = assess((complete_account(),), (record(),), REQUEST, POLICY, truncated=True)
    assert result.status == "unknown" and "complete_selected_scope" in result.missing_requirements
    r = assess(
        (complete_account(),),
        (replace(record(), attributed=False),),
        replace(REQUEST, capability="business_expense_review"),
        POLICY,
    )
    assert r.status == "not_ready"
    d = {x.name: x.status for x in r.dimensions}
    assert d["authorization"] == "satisfied" and d["attribution"] == "warning"
    assert d["uniqueness"] == d["reconciliation"] == "unknown"


def test_provider_outage_retains_qualified_stored_evidence():
    result = assess(
        (replace(complete_account(), connection_state="disconnected"),),
        (record(),),
        REQUEST,
        POLICY,
    )
    assert result.status == "ready_with_warnings"
    assert "provider_unavailable_stored_facts_retained" in result.warnings


def test_current_balance_does_not_fabricate_missing_available_cash():
    result = assess(
        (replace(complete_account(), available_cash_present=False),),
        (record(),),
        replace(REQUEST, capability="safe_to_spend"),
        POLICY,
    )
    assert (
        result.status == "not_ready"
        and "known_available_cash_not_credit" in result.missing_requirements
    )


def test_credit_and_unknown_account_semantics_do_not_supply_spending_cash():
    debt = replace(complete_account(), balance_kind="debt", available_cash_present=False)
    result = assess((debt,), (record(),), replace(REQUEST, capability="safe_to_spend"), POLICY)
    assert (
        result.status == "not_ready" and dict(result.metrics)["known_available_cash"].ratio is None
    )
    with pytest.raises(FinancialValidation):
        replace(debt, available_cash_present=True)


@pytest.mark.parametrize(
    "kind",
    ["purpose", "capability", "period", "timezone", "policy", "currency", "denominator", "bound"],
)
def test_invalid_inputs_fail_closed(kind):
    with pytest.raises(FinancialValidation):
        if kind == "purpose":
            replace(REQUEST, purpose="synthetic_demo")
        elif kind == "capability":
            replace(REQUEST, capability="money_transfer")
        elif kind == "period":
            replace(REQUEST, end=REQUEST.start - timedelta(days=1))
        elif kind == "timezone":
            replace(REQUEST, evaluated_at=NOW.replace(tzinfo=None))
        elif kind == "policy":
            replace(POLICY, balance_max_age=timedelta(0))
        elif kind == "currency":
            assess(
                (complete_account(), replace(complete_account(), currency="EUR")),
                (),
                REQUEST,
                POLICY,
            )
        elif kind == "denominator":
            Metric(2, 1, "bad")
        else:
            assess((complete_account(),), (record(),) * 251, REQUEST, POLICY)
