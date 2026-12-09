"""Actual current source history, period comparison and revocation fences."""

from datetime import timedelta

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, period_trends, privacy
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.providers.mock import DAY, OBSERVED, MockDataset
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import SourceFacts
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.period_trends import DateWindow, PeriodPair
from sqlalchemy import text
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start
from test_spending_analytics import category
from test_transfer_matching import account, bank_digest, manual_type, selection, write

pytestmark = pytest.mark.integration
EVALUATED = OBSERVED + timedelta(minutes=1)
PAIR = PeriodPair(
    DateWindow(DAY, DAY + timedelta(days=1)),
    DateWindow(DAY - timedelta(days=1), DAY),
)
PROFILE = MetricProfile(
    "independent-period-comparison",
    "fixture-v1",
    tuple(
        MetricRule(
            metric, history=ClockRule(timedelta(hours=2), frozenset({"mock-bounded-snapshot-v1"}))
        )
        for metric in (
            "economic_income",
            "economic_surplus",
            "gross_spending",
            "spending_refunds",
            "net_spending",
            "cash_inflows",
            "cash_outflows",
            "net_cash_movement",
            "financing_inflows",
            "financing_outflows",
            "cross_context_transfers",
        )
    ),
)
DATASET = MockDataset(
    tuple(
        ProviderTransaction(
            "cash",
            reference,
            SourceFacts(
                Money(minor, "USD", 2), "debit_negative", day, merchant_name="Synthetic delivery"
            ),
        )
        for reference, minor, day in (
            ("previous-delivery", -29500, DAY - timedelta(days=1)),
            ("current-delivery", -46000, DAY),
        )
    ),
    DAY - timedelta(days=1),
    DAY + timedelta(days=1),
    OBSERVED,
)


async def query(ledger, **options):
    return await selection(
        ledger, start=PAIR.current.start, end_exclusive=PAIR.current.end_exclusive, **options
    )


async def report(ledger, selected, *, actor=None, evaluated_at=EVALUATED, **options):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await period_trends.owner(context, selected, PAIR, evaluated_at, **options)


def metric(value, name="net_spending"):
    group = next(group for group in value.report.groups if group.currency == "USD")
    return next(row for row in group.metrics if row.metric_id == name)


async def acquire(ledger, source):
    selected, reader, _ = source
    hint = await start(ledger, selected, kind="historical")
    for _ in range(101):
        result = await execute_page(selected[1], hint, selected[2], reader)
        if result == "complete":
            return
        assert result == "more"
    pytest.fail("Finite declared source exceeded bounded acquisition")


async def classify_acquired(ledger, target):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = await finance.list_transactions(
            context, await resolve_scope(context, "workspace", [ledger[3].id])
        )
    rows = [row for row in rows if row.account_id == target.id]
    for row in rows:
        await manual_type(ledger, row, "expense")
        await category(ledger, row, "expenses.food.dining")
    return rows


async def test_actual_observed_periods_keep_date_only_and_partial_absolute_change(economic_ledger):
    ledger = economic_ledger
    for reference, minor, day in (
        ("trend-before", -29500, DAY - timedelta(days=1)),
        ("trend-current", -46000, DAY),
    ):
        row = await write(ledger, reference, minor, transaction_date=day)
        await manual_type(ledger, row, "expense")
        await category(ledger, row, "expenses.food.dining")
    before = await bank_digest(ledger)
    actual = await report(ledger, await query(ledger, accounts=(ledger[8],)))
    change = metric(actual)
    assert change.current_observed == Money(46000, "USD", 2)
    assert change.previous_observed == Money(29500, "USD", 2)
    assert change.observed_change == Money(16500, "USD", 2)
    assert change.absolute_change is None and change.relative_change is None
    assert not change.comparable and change.current_ids != change.previous_ids
    assert actual.report.periods == PAIR
    assert await bank_digest(ledger) == before


@pytest.mark.parametrize("trusted_history_source", [DATASET], indirect=True)
async def test_actual_finite_mock_acquisition_proves_two_comparable_periods(
    ledger, trusted_history_source
):
    await acquire(ledger, trusted_history_source)
    cash = trusted_history_source[2]["cash"]
    await classify_acquired(ledger, cash)
    selected = await query(ledger, accounts=(cash,))
    before = await bank_digest(ledger)
    actual = await report(ledger, selected, profile=PROFILE)
    change = metric(actual)
    assert change.comparable
    assert change.absolute_change == Money(16500, "USD", 2)
    assert (change.relative_change.numerator, change.relative_change.denominator) == (33, 59)
    assert len(change.current_ids) == len(change.previous_ids) == 1
    assert metric(actual, "economic_income").absolute_change == Money(0, "USD", 2)
    assert metric(actual, "economic_income").relative_change is None
    assert "zero_baseline" in metric(actual, "economic_income").warnings
    merchant = next(
        row for row in actual.report.groups[0].contributors if row.dimension == "merchant"
    )
    assert merchant.change.absolute_change == Money(16500, "USD", 2)
    assert await bank_digest(ledger) == before


@pytest.mark.parametrize("trusted_history_source", [DATASET], indirect=True)
async def test_new_account_without_trusted_history_cannot_prove_a_decline(
    ledger, trusted_history_source
):
    await acquire(ledger, trusted_history_source)
    cash = trusted_history_source[2]["cash"]
    await classify_acquired(ledger, cash)
    baseline = await report(ledger, await query(ledger, accounts=(cash,)), profile=PROFILE)
    assert metric(baseline).comparable
    new_account = await account(ledger, "new-trend-history-unknown")
    actual = await report(
        ledger, await query(ledger, accounts=(cash, new_account)), profile=PROFILE
    )
    assert metric(actual).observed_change == Money(16500, "USD", 2)
    assert not metric(actual).comparable and metric(actual).relative_change is None
    assert actual.scope_key != baseline.scope_key and actual.revision != baseline.revision


@pytest.mark.parametrize("trusted_history_source", [DATASET], indirect=True)
async def test_acquisition_generation_and_source_age_invalidate_saved_comparability(
    ledger, trusted_history_source
):
    await acquire(ledger, trusted_history_source)
    cash = trusted_history_source[2]["cash"]
    await classify_acquired(ledger, cash)
    selected = await query(ledger, accounts=(cash,))
    before = await report(ledger, selected, profile=PROFILE)
    assert metric(before).comparable
    stale = await report(
        ledger, selected, profile=PROFILE, evaluated_at=OBSERVED + timedelta(hours=3)
    )
    assert not metric(stale).comparable and stale.revision != before.revision
    await start(ledger, trusted_history_source[0], kind="historical")
    reset = await report(ledger, selected, profile=PROFILE)
    assert not metric(reset).comparable and reset.revision != before.revision
    assert metric(reset).observed_change == Money(16500, "USD", 2)


@pytest.mark.parametrize("trusted_history_source", [DATASET], indirect=True)
async def test_current_category_correction_rebuilds_both_evidence_sets_without_source_rewrite(
    ledger, trusted_history_source
):
    await acquire(ledger, trusted_history_source)
    cash = trusted_history_source[2]["cash"]
    rows = await classify_acquired(ledger, cash)
    selected = await query(ledger, accounts=(cash,))
    before = await report(ledger, selected, profile=PROFILE)
    digest = await bank_digest(ledger)
    current = next(row for row in rows if row.facts.transaction_date == DAY)
    await category(ledger, current, "expenses.equipment")
    after = await report(ledger, selected, profile=PROFILE)
    assert after.revision != before.revision and after.current_revision != before.current_revision
    assert metric(after).absolute_change == metric(before).absolute_change == Money(16500, "USD", 2)
    old = next(row for row in before.report.groups[0].contributors if row.dimension == "category")
    updated = [row for row in after.report.groups[0].contributors if row.dimension == "category"]
    assert len(updated) == 2 and old.change.absolute_change == Money(16500, "USD", 2)
    assert sum(row.change.absolute_change.amount_minor for row in updated) == 16500
    assert await bank_digest(ledger) == digest


async def test_current_owner_comparison_fences_revoke_and_rejects_other_actor(
    economic_ledger, migration_engine
):
    ledger = economic_ledger
    row = await write(ledger, "trend-fenced", -1000, transaction_date=DAY)
    await manual_type(ledger, row, "expense")
    selected = await query(ledger, accounts=(ledger[8],))
    with pytest.raises(FinancialAccessDenied):
        await report(ledger, selected, actor=ledger[2])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            item.id
            for item in await privacy.list_consents(context, limit=100)
            if item.workspace_id == ledger[3].id
            and item.purpose == "financial_data"
            and item.revoked_at is None
        )

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["result"] = await period_trends.owner(context, selected, PAIR, EVALUATED)
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    await run_fenced_read(reader, revoker, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        await report(ledger, selected)
