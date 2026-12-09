"""Independent exact snapshot oracles; pure carriers are not source grants."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone, tzinfo
from uuid import UUID

import pytest
from fincopilot_financial_domain.balance_analytics import (
    AccountBalances,
    BalanceObservation,
    BalanceRequest,
    aggregate,
)
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import MAX_MINOR, Money

NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
PERSONAL, BUSINESS = UUID(int=1000), UUID(int=2000)
METRICS = (
    "observed_cash_current",
    "observed_cash_available",
    "observed_liabilities",
    "observed_net_position",
)


def money(value, currency="USD"):
    return None if value is None else Money(value, currency, 2)


def point(identity, current, available=None, *, at=NOW, recorded=None, currency="USD", **changes):
    return BalanceObservation(
        UUID(int=identity),
        money(current, currency),
        money(available, currency),
        at,
        recorded or NOW,
        **{"origin": "mock_balance_observation_v1", **changes},
    )


def account(
    identity, *observations, workspace=PERSONAL, kind="checking", currency="USD", **changes
):
    return AccountBalances(
        UUID(int=identity), workspace, kind, currency, 2, tuple(observations), **changes
    )


def ready(*, currency="USD", status="ready", **changes):
    """Synthetic pure-consumer evidence; PG must obtain actual current proofs."""
    return tuple(
        MetricReadiness(
            **{
                "metric_id": metric,
                "definition_version": "1",
                "basis": "account_activity",
                "currency": currency,
                "exponent": 2,
                "status": status,
                "missing_requirements": (),
                "warnings": (),
                "value": None,
                "observed_subset_available": True,
                "comparison_eligible": False,
                "profile_id": "independent-balance-only",
                "profile_version": "fixture-v1",
                "profile_revision": "b" * 64,
                **changes,
            }
        )
        for metric in METRICS
    )


def request(**changes):
    return BalanceRequest(**{"evaluated_at": NOW + timedelta(minutes=1), **changes})


def usd(report):
    assert len(report.groups) == 1
    assert report.groups[0].currency == "USD"
    return report.groups[0]


def test_literal_current_cash_available_liabilities_and_owner_groups_do_not_form_one_spendable_pool():
    records = (
        account(1, point(1, 285000, 280000)),
        account(2, point(2, 1200000, 1190000), workspace=BUSINESS),
        account(3, point(3, 75000, rule_version="balance-v1"), kind="credit_card"),
    )
    result = aggregate(records, request())
    combined = usd(result)
    assert combined.cash_current.observed == Money(1485000, "USD", 2)
    assert combined.cash_available.observed == Money(1470000, "USD", 2)
    assert combined.liabilities.observed == Money(75000, "USD", 2)
    assert combined.net_position.observed == Money(1410000, "USD", 2)
    owners = {value.workspace_id: value for value in result.workspace_groups}
    assert owners[PERSONAL].cash_available.observed == Money(280000, "USD", 2)
    assert owners[PERSONAL].net_position.observed == Money(210000, "USD", 2)
    assert owners[BUSINESS].cash_available.observed == Money(1190000, "USD", 2)
    assert not hasattr(result, "spendable") and not hasattr(result, "net_worth")
    assert combined.cash_current.complete is None and combined.cash_available.complete is None


def test_latest_unknown_field_is_not_filled_from_an_older_known_balance():
    old = point(1, 1000, 900, at=NOW - timedelta(days=1), recorded=NOW - timedelta(days=1))
    new = point(2, None, None)
    report = aggregate((account(1, old, new),), request())
    actual = usd(report)
    assert actual.cash_current.observed is None and actual.cash_available.observed is None
    assert actual.cash_current.complete is None
    assert report.accounts[0].latest.id == new.id
    assert actual.cash_current.missing_account_ids == (UUID(int=1),)


def test_untimed_arrival_does_not_replace_the_accepted_newest_timed_observation():
    timed = point(1, 1000, 900, at=NOW - timedelta(hours=1), recorded=NOW - timedelta(hours=1))
    untimed = point(2, 2000, 1900, at=None, recorded=NOW)
    report = aggregate((account(1, untimed, timed),), request())
    assert report.accounts[0].latest.id == timed.id
    assert usd(report).cash_current.observed == Money(1000, "USD", 2)


def test_equal_observation_times_follow_actual_recorded_at_then_stable_id():
    rows = (
        point(3, 300, at=NOW, recorded=NOW),
        point(1, 100, at=NOW, recorded=NOW - timedelta(seconds=1)),
        point(2, 200, at=NOW, recorded=NOW),
    )
    report = aggregate((account(1, *rows),), request())
    assert report.accounts[0].latest.id == UUID(int=3)
    assert usd(report).cash_current.observed == Money(300, "USD", 2)


def test_reliable_zero_available_does_not_use_current_balance_as_a_substitute():
    actual = usd(aggregate((account(1, point(1, 1000, 0)),), request(), ready()))
    assert actual.cash_current.observed == Money(1000, "USD", 2)
    assert actual.cash_available.observed == Money(0, "USD", 2)
    assert actual.cash_available.complete == Money(0, "USD", 2)
    unknown = usd(aggregate((account(1, point(2, 1000, None)),), request(), ready()))
    assert unknown.cash_available.observed is None and unknown.cash_available.complete is None


def test_known_subset_is_qualified_when_another_selected_cash_account_has_no_observation():
    actual = usd(aggregate((account(1, point(1, 1000, 900)), account(2)), request(), ready()))
    assert actual.cash_current.observed == Money(1000, "USD", 2)
    assert actual.cash_current.complete is None
    assert actual.cash_current.known_accounts == 1 and actual.cash_current.eligible_accounts == 2
    assert actual.cash_current.missing_account_ids == (UUID(int=2),)


def test_legacy_debt_has_no_verified_sign_and_never_becomes_absolute_liability():
    for raw in (75000, -75000):
        actual = usd(
            aggregate((account(1, point(1, raw), kind="credit_card"),), request(), ready())
        )
        assert actual.liabilities.observed is None and actual.liabilities.complete is None
        assert actual.net_position.complete is None


def test_verified_debt_overpayment_is_not_abs_debt_or_an_invented_cash_asset():
    rows = (
        account(1, point(1, 1000, 900)),
        account(2, point(2, -750, rule_version="balance-v1"), kind="credit_card"),
    )
    actual = usd(aggregate(rows, request(), ready()))
    assert actual.liabilities.observed == Money(0, "USD", 2)
    assert actual.debt_overpayment == Money(750, "USD", 2)
    assert actual.cash_current.observed == Money(1000, "USD", 2)
    assert actual.net_position.observed == Money(1000, "USD", 2)
    assert actual.net_position.complete is None


def test_credit_account_available_field_never_enters_cash_availability():
    # Available credit has a separate source field. It cannot masquerade as the
    # available-cash field even inside an allegedly canonical pure carrier.
    with pytest.raises(FinancialValidation):
        account(1, point(1, 75000, 900000, rule_version="balance-v1"), kind="credit_card")
    actual = usd(
        aggregate(
            (account(1, point(1, 75000, rule_version="balance-v1"), kind="credit_card"),),
            request(),
            ready(),
        )
    )
    assert actual.cash_available.observed is None
    assert actual.liabilities.observed == Money(75000, "USD", 2)


def test_same_canonical_account_is_counted_once_but_conflicting_inventory_is_rejected():
    first = account(1, point(1, 1000, 900))
    actual = usd(aggregate((first, first), request()))
    assert actual.cash_current.observed == Money(1000, "USD", 2)
    assert actual.cash_current.known_accounts == 1
    with pytest.raises(FinancialValidation):
        aggregate((first, account(1, point(2, 1001, 901))), request())


def test_identical_amounts_on_two_distinct_accounts_are_two_real_observations():
    actual = usd(
        aggregate((account(1, point(1, 1000, 900)), account(2, point(2, 1000, 900))), request())
    )
    assert actual.cash_current.observed == Money(2000, "USD", 2)
    assert actual.cash_current.known_accounts == 2


def test_snapshot_metric_readiness_does_not_require_history_comparison_eligibility():
    # P213 snapshot readiness has comparison_eligible=False because no history
    # clock applies. That must not permanently disable a valid snapshot total.
    actual = usd(aggregate((account(1, point(1, 1000, 900)),), request(), ready()))
    assert actual.cash_current.complete == Money(1000, "USD", 2)
    assert actual.cash_available.complete == Money(900, "USD", 2)


@pytest.mark.parametrize("change", ["currency", "basis", "status", "profile"])
def test_inapplicable_or_incomplete_readiness_keeps_snapshot_observed_but_not_complete(change):
    proofs = ready()
    if change == "currency":
        proofs = ready(currency="EUR")
    elif change == "basis":
        proofs = ready(basis="economic_purpose")
    elif change == "status":
        proofs = ready(status="unknown", missing_requirements=("trusted_balance_clock",))
    else:
        proofs = tuple(replace(p, profile_revision=None) for p in proofs)
    report = aggregate((account(1, point(1, 1000, 900)),), request(), proofs)
    actual = next(group for group in report.groups if group.currency == "USD")
    assert actual.cash_current.observed == Money(1000, "USD", 2)
    assert actual.cash_current.complete is None


def test_unknown_and_future_clocks_do_not_prove_snapshot_completeness():
    for at in (None, NOW + timedelta(days=1)):
        actual = usd(aggregate((account(1, point(1, 1000, 900, at=at)),), request(), ready()))
        assert actual.cash_current.complete is None and actual.cash_available.complete is None


def test_actual_history_points_keep_gaps_without_reconstructed_daily_balances():
    opening = point(
        1,
        1000,
        900,
        at=NOW - timedelta(days=3),
        recorded=NOW - timedelta(days=3),
        source_key="a" * 64,
    )
    closing = point(
        2,
        1300,
        1200,
        at=NOW - timedelta(days=1),
        recorded=NOW - timedelta(days=1),
        source_key="a" * 64,
    )
    result = aggregate(
        (account(1, opening, closing),),
        request(
            history_start=NOW - timedelta(days=3), history_end_exclusive=NOW - timedelta(days=1)
        ),
    )
    row = result.accounts[0]
    assert row.opening.id == opening.id and row.closing.id == closing.id
    assert row.observed_delta == Money(300, "USD", 2)
    assert len(row.history) <= 2
    assert all(point.id in {opening.id, closing.id} for point in row.history)


@pytest.mark.parametrize("change", ["source", "origin", "untimed", "missing", "truncated"])
def test_historical_delta_requires_comparable_actual_anchors(change):
    a = point(
        1,
        1000,
        900,
        at=NOW - timedelta(days=3),
        recorded=NOW - timedelta(days=3),
        source_key="a" * 64,
    )
    b = point(
        2,
        1300,
        1200,
        at=NOW - timedelta(days=1),
        recorded=NOW - timedelta(days=1),
        source_key="a" * 64,
    )
    opts = {}
    if change == "source":
        b = replace(b, source_key="b" * 64)
    elif change == "origin":
        b = replace(b, origin=None)
    elif change == "untimed":
        b = replace(b, observed_at=None)
    elif change == "missing":
        b = replace(b, current=None)
    else:
        opts["history_truncated"] = True
    result = aggregate(
        (account(1, a, b, **opts),),
        request(
            history_start=NOW - timedelta(days=3), history_end_exclusive=NOW - timedelta(days=1)
        ),
    )
    row = result.accounts[0]
    if change == "truncated":
        # The separately retained exact anchors still establish their difference;
        # no omitted intermediate observation or fabricated daily path is needed.
        assert row.observed_delta == Money(300, "USD", 2)
        assert row.history_truncated and "balance_history_truncated" in row.warnings
        assert {item.id for item in row.history} <= {a.id, b.id}
    else:
        assert row.observed_delta is None


def test_observed_currency_groups_and_large_minor_values_remain_exact():
    result = aggregate(
        (
            account(1, point(1, 9007199254740993, 9007199254740992)),
            account(2, point(2, 10000, 9000, currency="EUR"), currency="EUR"),
        ),
        request(),
    )
    groups = {group.currency: group for group in result.groups}
    assert set(groups) == {"USD", "EUR"}
    assert groups["USD"].cash_current.observed.to_json()["amount_minor"] == "9007199254740993"
    assert groups["EUR"].cash_current.observed == Money(10000, "EUR", 2)


def test_balance_sum_overflow_is_rejected_and_unknown_is_not_silently_zeroed():
    with pytest.raises(FinancialValidation):
        aggregate((account(1, point(1, MAX_MINOR)), account(2, point(2, 1))), request())
    assert aggregate((), request()).groups == ()


def test_aware_dst_fold_is_sorted_by_actual_instant_not_repeated_local_wall_time():
    class RepeatedClock(tzinfo):
        def utcoffset(self, value):
            return timedelta(hours=-4 - value.fold)

        def dst(self, value):
            return timedelta(0)

    zone = RepeatedClock()
    first = datetime(2026, 11, 1, 1, 30, tzinfo=zone, fold=0)
    second = datetime(2026, 11, 1, 1, 30, tzinfo=zone, fold=1)
    earlier = point(99, 100, 90, at=first, recorded=NOW)
    later = point(1, 200, 190, at=second, recorded=NOW)
    actual = aggregate((account(1, earlier, later),), request())
    assert actual.accounts[0].latest.id == later.id
    assert usd(actual).cash_current.observed == Money(200, "USD", 2)
    assert actual.accounts[0].latest.observed_at is second
