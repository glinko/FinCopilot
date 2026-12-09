"""Actual current Owner income/cash producers over synthetic PostgreSQL sources."""

from datetime import date, timedelta

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, income_cashflow, privacy
from fincopilot_api.providers.mock import DAY, OBSERVED
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import Allocation, ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from test_analytics_history_proof import complete as acquire_history
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_attribution import decide
from test_balance_sync import sync_source as sync_source
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import source as source
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source
from test_spending_analytics import category
from test_transfer_matching import account, bank_digest, manual_type, review, selection, write
from test_transfer_matching import candidates as matching_candidates
from test_transfer_matching import propose as matching_propose

pytestmark = pytest.mark.integration
EVALUATED = OBSERVED + timedelta(minutes=1)
METRICS = (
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
PROFILE = MetricProfile(
    "independent-income-current-source",
    "fixture-v1",
    tuple(
        MetricRule(
            metric, history=ClockRule(timedelta(hours=2), frozenset({"mock-bounded-snapshot-v1"}))
        )
        for metric in METRICS
    ),
)


async def report(ledger, selected, *, actor=None, **options):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await income_cashflow.owner(context, selected, EVALUATED, **options)


def group(report, currency="USD"):
    return next(value for value in report.groups if value.currency == currency)


async def test_actual_golden_income_surplus_cash_and_entity_legs_reconcile(contribution_ledger):
    ledger = contribution_ledger
    business_cash = await account(ledger, "income-golden-business-cash", workspace=ledger[4])
    business_card = await account(
        ledger, "income-golden-business-card", workspace=ledger[4], kind="credit_card"
    )
    specs = (
        ("salary", ledger[8], 480000, "income", "income.salary", "personal"),
        ("client", business_cash, 700000, "income", "income.business", "business"),
        ("transfer-out", ledger[8], -100000, "transfer", "transfers.internal", None),
        ("transfer-in", business_cash, 100000, "transfer", "transfers.internal", None),
        ("laptop", ledger[9], -120000, "expense", "expenses.equipment", "business"),
        ("groceries", business_card, -15000, "expense", "expenses.food.groceries", "personal"),
        (
            "card-payment",
            business_cash,
            -50000,
            "credit_card_repayment",
            "transfers.card_payment",
            None,
        ),
        (
            "card-receipt",
            business_card,
            50000,
            "credit_card_repayment",
            "transfers.card_payment",
            None,
        ),
        ("refund", ledger[9], 20000, "refund", "expenses.equipment", "business"),
        ("loan", business_cash, 200000, "financing", "financing.loan_proceeds", None),
    )
    records = {}
    for name, target, minor, kind, code, purpose in specs:
        row = await write(
            ledger,
            "income-golden-" + name,
            minor,
            target=target,
            transaction_date=date(2026, 11, 26) if kind == "refund" else DAY,
        )
        records[name] = row
        await manual_type(ledger, row, kind)
        if purpose:
            await category(ledger, row, code)
            target_workspace = ledger[3] if purpose == "personal" else ledger[4]
            await decide(
                ledger,
                row,
                purpose,
                split=(Allocation(target_workspace.id, Money(minor, "USD", 2), purpose),),
            )
    selected = await selection(ledger, workspaces=(ledger[3], ledger[4]))
    offer = next(
        item
        for item in (await matching_candidates(ledger, selected, records["transfer-out"])).items
        if item.target_id == records["transfer-in"].id
    )
    await review(
        ledger,
        await matching_propose(
            ledger,
            selected,
            records["transfer-out"],
            records["transfer-in"],
            offer.evidence_revision,
        ),
    )
    before = await bank_digest(ledger)
    actual = await report(ledger, selected)
    income, cash = group(actual.income), group(actual.cash)
    assert income.income.observed == Money(1180000, "USD", 2)
    assert income.economic_surplus.observed == Money(1065000, "USD", 2)
    assert cash.inflows.observed == Money(1480000, "USD", 2)
    assert cash.outflows.observed == Money(150000, "USD", 2)
    assert cash.net.observed == Money(1330000, "USD", 2)
    assert cash.financing_inflows.observed == Money(200000, "USD", 2)
    assert cash.cross_context_transfers.observed == Money(0, "USD", 2)
    assert len(cash.cross_context_legs) == 2
    assert {row.workspace_id: row.net.amount_minor for row in cash.workspaces} == {
        ledger[3].id: 380000,
        ledger[4].id: 950000,
    }
    assert income.income.complete is None and cash.net.complete is None
    assert {item.kind for item in income.sources} == {"salary", "business"}
    assert not hasattr(actual, "profit") and not hasattr(actual, "taxable_income")
    assert await bank_digest(ledger) == before
    own = await report(ledger, await selection(ledger, accounts=(ledger[8],)))
    assert group(own.cash).net.observed == Money(380000, "USD", 2)
    assert group(own.cash).cross_context_transfers.observed is None
    assert group(own.cash).cross_context_legs == ()
    assert str(business_cash.id) not in repr(own)


async def test_actual_income_purpose_filter_does_not_rewrite_source_cash(contribution_ledger):
    ledger = contribution_ledger
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[4].id, "financial_data", privacy.POLICY_VERSION)
    row = await write(ledger, "income-mixed-receipt", 10000)
    await manual_type(ledger, row, "income")
    await category(ledger, row, "income.contractor")
    await decide(
        ledger,
        row,
        "mixed",
        split=(
            Allocation(ledger[4].id, Money(6000, "USD", 2), "business"),
            Allocation(ledger[3].id, Money(4000, "USD", 2), "personal"),
        ),
    )
    selected = await selection(ledger, workspaces=(ledger[3], ledger[4]), basis="economic_purpose")
    before = await bank_digest(ledger)
    actual = await report(
        ledger, selected, purposes=frozenset({"business"}), purpose_workspaces=(ledger[4].id,)
    )
    assert group(actual.income).income.observed == Money(6000, "USD", 2)
    assert group(actual.cash).net.observed == Money(10000, "USD", 2)
    assert sum(item.allocation_count for item in group(actual.income).sources) == 1
    assert sum(item.amount.amount_minor for item in group(actual.income).sources) == 6000
    assert await bank_digest(ledger) == before


async def test_actual_unknown_deposit_and_financing_remain_separate_from_income(
    contribution_ledger,
):
    ledger = contribution_ledger
    unknown = await write(ledger, "income-p2p-unknown", 400)
    loan = await write(ledger, "income-financing", 5000)
    principal = await write(ledger, "income-principal", -2000)
    for row in (loan, principal):
        await manual_type(ledger, row, "financing")
    # A protected category alone is not an income decision.
    await category(ledger, unknown, "income.salary")
    actual = await report(ledger, await selection(ledger))
    economic, cash = group(actual.income), group(actual.cash)
    assert economic.income.observed == Money(0, "USD", 2)
    assert economic.unresolved.inflows == Money(400, "USD", 2)
    assert cash.net.observed == Money(3400, "USD", 2)
    assert cash.financing_inflows.observed == Money(5000, "USD", 2)
    assert cash.financing_outflows.observed == Money(2000, "USD", 2)
    assert economic.income.complete is None and cash.net.complete is None


async def test_actual_income_correction_invalidates_manual_meaning_and_keeps_literal_cash(
    contribution_ledger,
):
    ledger = contribution_ledger
    row = await write(ledger, "income-source-correction", 1000)
    await manual_type(ledger, row, "income")
    selected = await selection(ledger)
    prior = await report(ledger, selected)
    assert group(prior.income).income.observed == Money(1000, "USD", 2)
    changed = await write(ledger, "income-source-correction", 1100, expected=1)
    assert changed.id == row.id and changed.source_revision == 2
    after = await report(ledger, selected)
    assert group(after.income).income.observed == Money(0, "USD", 2)
    assert group(after.income).unresolved.inflows == Money(1100, "USD", 2)
    assert group(after.cash).net.observed == Money(1100, "USD", 2)
    assert after.revision != prior.revision


async def test_actual_cash_and_income_keep_currency_and_large_minor_units_exact(
    contribution_ledger,
):
    ledger = contribution_ledger
    usd = await write(ledger, "income-precision-usd", 9007199254740993)
    await manual_type(ledger, usd, "income")
    euro = await account(ledger, "income-euro", currency="EUR")
    eur = await write(ledger, "income-precision-euro", 10000, target=euro)
    await manual_type(ledger, eur, "income")
    actual = await report(ledger, await selection(ledger, currency=None))
    for result, metric in ((actual.income, "income"), (actual.cash, "net")):
        assert {value.currency for value in result.groups} == {"USD", "EUR"}
        assert (
            getattr(group(result), metric).observed.to_json()["amount_minor"] == "9007199254740993"
        )
        assert getattr(group(result, "EUR"), metric).observed == Money(10000, "EUR", 2)


async def test_real_mock_history_enables_only_its_actual_current_income_cash_period(
    contribution_ledger, trusted_history_source
):
    ledger = contribution_ledger
    _, _, accounts = trusted_history_source
    await acquire_history(ledger, trusted_history_source)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        rows = await finance.list_transactions(context, scope)
        cash = [row for row in rows if row.account_id == accounts["cash"].id]
        assert sorted(row.facts.normalized().amount_minor for row in cash) == [-120000, 1500]
        for row in cash:
            await finance.classify(
                context,
                scope,
                row.id,
                row.source_revision,
                0,
                ClassificationInput(
                    purpose="personal",
                    economic_type="income"
                    if row.facts.normalized().amount_minor > 0
                    else "expense",
                ),
            )
    await acquire_history(ledger, trusted_history_source)
    for basis in ("account_activity", "economic_purpose"):
        selected = await selection(
            ledger,
            accounts=(accounts["cash"],),
            start=DAY,
            end_exclusive=DAY + timedelta(days=1),
            basis=basis,
        )
        absent = await report(ledger, selected)
        assert (
            group(absent.income).income.complete is None and group(absent.cash).net.complete is None
        )
        actual = await report(ledger, selected, profile=PROFILE)
        assert group(actual.income).income.complete == Money(1500, "USD", 2)
        assert group(actual.income).economic_surplus.complete == Money(-118500, "USD", 2)
        assert group(actual.cash).net.complete == Money(-118500, "USD", 2)
    wider = await report(
        ledger, await selection(ledger, accounts=(accounts["cash"],)), profile=PROFILE
    )
    assert group(wider.income).income.observed == Money(1500, "USD", 2)
    assert group(wider.income).income.complete is None and group(wider.cash).net.complete is None


async def test_current_owner_income_read_fences_revoke_and_no_other_actor_bypass(
    contribution_ledger, migration_engine
):
    ledger = contribution_ledger
    row = await write(ledger, "income-fenced-read", 1000)
    await manual_type(ledger, row, "income")
    selected = await selection(ledger)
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
            captured["value"] = await income_cashflow.owner(context, selected, EVALUATED)
            assert group(captured["value"].income).income.observed == Money(1000, "USD", 2)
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


async def test_actual_pending_income_is_separate_and_removed_source_is_not_counted(
    contribution_ledger,
):
    ledger = contribution_ledger
    waiting = await write(ledger, "income-pending", 500, status="pending")
    await manual_type(ledger, waiting, "income")
    removed = await write(ledger, "income-removed", 900, status="removed")
    selected = await selection(ledger, include_pending=True)
    actual = await report(ledger, selected)
    assert group(actual.income).income.observed is None
    assert group(actual.cash).net.observed is None
    assert group(actual.income).pending.inflows == Money(500, "USD", 2)
    assert group(actual.cash).pending.inflows == Money(500, "USD", 2)
    assert removed.id not in group(actual.cash).pending.transaction_ids
