"""Actual Owner collection, per-metric server policy and non-capability revisions."""

from dataclasses import replace
from datetime import timedelta

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_readiness, analytics_scope, finance
from fincopilot_api.providers.mock import DAY, OBSERVED
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import BalanceInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from test_analytics_history_proof import complete
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_finance import imported
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent

pytestmark = pytest.mark.integration


def metric_profile(metric="cash_inflows", *, version="test-v1", age=timedelta(hours=2)):
    clock = ClockRule(
        age,
        frozenset({"mock-bounded-snapshot-v1"})
        if metric == "cash_inflows"
        else frozenset({"mock_balance_observation_v1"}),
    )
    rule = (
        MetricRule(metric, history=clock)
        if metric == "cash_inflows"
        else MetricRule(metric, balance=clock)
    )
    return MetricProfile("independent-internal-synthetic", version, (rule,))


async def select(ledger, accounts, currency="USD"):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await analytics_scope.select_owner(
            context,
            analytics_scope.AnalyticsQuery(
                view="personal",
                workspace_ids=(ledger[3].id,),
                account_ids=tuple(row.id for row in accounts),
                start=DAY,
                end_exclusive=DAY + timedelta(days=1),
                basis="cash_movement",
                currency=currency,
            ),
        )


async def evaluate(ledger, selected, metric="cash_inflows", *, profile=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await analytics_readiness.evaluate_owner(
            context, selected, metric, OBSERVED + timedelta(minutes=1), profile=profile
        )


async def test_missing_metric_profile_recollects_current_owner_and_never_bypasses_revoke(ledger):
    await imported(ledger, "metric-policy-local-fact", -1000)
    selected = await select(ledger, (ledger[8],))
    unconfigured = await evaluate(ledger, selected)
    assert unconfigured.status == "unknown" and unconfigured.value is None
    assert len(unconfigured.groups) == 1
    assert unconfigured.groups[0].profile_id is None
    assert "metric_policy_unconfigured" in unconfigured.groups[0].missing_requirements
    assert unconfigured.groups[0].comparison_eligible is False
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await evaluate(ledger, selected)


async def test_metric_owner_collector_keeps_exact_account_currency_scope_and_current_source_revision(
    ledger, trusted_history_source
):
    _, _, accounts = trusted_history_source
    await complete(ledger, trusted_history_source)
    configured = metric_profile()
    cash = await select(ledger, (accounts["cash"],))
    usd = await evaluate(ledger, cash, profile=configured)
    assert usd.status == "ready" and usd.value is None
    assert len(usd.groups) == 1 and usd.groups[0].currency == "USD"
    assert usd.groups[0].comparison_eligible is True
    euro = await select(ledger, (accounts["euro"],), currency="EUR")
    eur = await evaluate(ledger, euro, profile=configured)
    assert len(eur.groups) == 1 and eur.groups[0].currency == "EUR"
    assert eur.value is None and eur.scope_key != usd.scope_key and eur.revision != usd.revision
    both = await select(ledger, tuple(accounts.values()), currency=None)
    mixed = await evaluate(ledger, both, profile=configured)
    assert {group.currency for group in mixed.groups} == {"USD", "EUR"}
    assert mixed.value is None and all(group.value is None for group in mixed.groups)
    assert (await evaluate(ledger, cash, profile=configured)).revision == usd.revision
    changed_profile = await evaluate(ledger, cash, profile=metric_profile(version="test-v2"))
    changed_content = await evaluate(ledger, cash, profile=metric_profile(age=timedelta(hours=3)))
    assert changed_profile.revision != usd.revision and changed_content.revision != usd.revision
    assert changed_content.groups[0].profile_version == usd.groups[0].profile_version
    assert changed_content.groups[0].profile_revision != usd.groups[0].profile_revision
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        records = await finance.list_transactions(context, scope)
        purchase = next(
            row
            for row in records
            if row.account_id == accounts["cash"].id
            and row.facts.normalized().amount_minor == -120000
        )
        await finance.import_transaction(
            context,
            scope,
            accounts["cash"].id,
            "purchase",
            replace(purchase.facts, source_amount=Money(-121000, "USD", 2)),
            1,
        )
    corrected = await evaluate(ledger, cash, profile=configured)
    assert corrected.status == "unknown" and corrected.value is None
    assert corrected.groups[0].comparison_eligible is False
    assert corrected.revision != usd.revision


async def test_actual_available_null_zero_and_same_clock_new_balance_have_distinct_readiness(
    ledger,
):
    selected = await select(ledger, (ledger[8],))
    configured = metric_profile("safe_to_spend_estimate")

    async def balance(reference, available):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await finance.record_balance(
                context,
                await resolve_scope(context, "workspace", [ledger[3].id]),
                ledger[8].id,
                reference,
                BalanceInput(
                    Money(1000, "USD", 2),
                    None if available is None else Money(available, "USD", 2),
                    observed_at=OBSERVED,
                ),
            )

    await balance("metric-current-only", None)
    missing = await evaluate(ledger, selected, "safe_to_spend_estimate", profile=configured)
    assert missing.status == "not_ready" and missing.value is None
    assert "known_available_cash_required" in missing.groups[0].missing_requirements
    await balance("metric-actual-known-zero", 0)
    zero = await evaluate(ledger, selected, "safe_to_spend_estimate", profile=configured)
    assert zero.status == "unknown" and zero.value is None
    assert "known_available_cash_required" not in zero.groups[0].missing_requirements
    assert "planning_inputs_unavailable" in zero.groups[0].missing_requirements
    assert zero.revision != missing.revision
    await balance("metric-new-observation-same-clock", 1)
    new = await evaluate(ledger, selected, "safe_to_spend_estimate", profile=configured)
    assert (
        new.status == zero.status
        and new.groups[0].missing_requirements == zero.groups[0].missing_requirements
    )
    assert new.value is None and new.revision != zero.revision
    # Equal quality flags and source clock are not an unchanged observation;
    # all three original source values remain stored exactly.
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = (
            await context.session.execute(
                text(
                    "SELECT current_minor,available_minor,observed_at FROM app.balance_snapshots "
                    "WHERE account_id=:id ORDER BY recorded_at,id"
                ),
                {"id": ledger[8].id},
            )
        ).all()
        assert [tuple(row) for row in rows] == [
            (1000, None, OBSERVED),
            (1000, 0, OBSERVED),
            (1000, 1, OBSERVED),
        ]
