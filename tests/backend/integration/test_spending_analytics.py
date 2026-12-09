"""Actual scoped spending, protected decisions and trusted history, without UI flags."""

from datetime import date, timedelta
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import (
    analytics_history,
    finance,
    privacy,
    spending_analytics,
    taxonomy,
)
from fincopilot_api.providers.mock import DAY, OBSERVED
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import Allocation, ClassificationInput
from fincopilot_financial_domain.money import Money
from test_analytics_history_proof import complete as acquire_history
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_attribution import decide
from test_balance_sync import sync_source as sync_source
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_contributions import offers, propose
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_enrichment import NOW, complete, prepare, store
from test_enrichment import enriched as enriched
from test_finance import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import source as source
from test_privacy import clear_financial_consent
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source
from test_taxonomy import categorized as categorized
from test_transfer_matching import account, bank_digest, manual_type, review, selection, write

pytestmark = pytest.mark.integration
EVALUATED = OBSERVED + timedelta(minutes=1)
PROFILE = MetricProfile(
    "independent-spending-actual-source",
    "fixture-v1",
    tuple(
        MetricRule(
            metric, history=ClockRule(timedelta(hours=2), frozenset({"mock-bounded-snapshot-v1"}))
        )
        for metric in ("gross_spending", "spending_refunds", "net_spending")
    ),
)


async def category(ledger, row, code):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        value = await taxonomy.snapshot(context, row.id)
        return await taxonomy.confirm(
            context,
            row.id,
            value["source_revision"],
            value["classification_revision"],
            value["category_revision"],
            code,
            uuid4(),
        )


async def report(ledger, selected, **options):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await spending_analytics.owner(
            context, selected, options.pop("evaluated_at", EVALUATED), **options
        )


def group(result, currency="USD"):
    return next(value for value in result.report.groups if value.currency == currency)


def bucket(value, dimension, key):
    return next(row for row in value.buckets if row.dimension == dimension and row.key == key)


async def test_actual_historical_golden_spending_matches_source_and_purpose_axes(
    contribution_ledger,
):
    ledger = contribution_ledger
    business_cash = await account(ledger, "spending-golden-business-cash", workspace=ledger[4])
    business_card = await account(
        ledger, "spending-golden-business-card", workspace=ledger[4], kind="credit_card"
    )
    specs = (
        ("salary", ledger[8], 480000, "income", None),
        ("client", business_cash, 700000, "income", None),
        ("transfer-out", ledger[8], -100000, "transfer", None),
        ("transfer-in", business_cash, 100000, "transfer", None),
        ("laptop", ledger[9], -120000, "expense", "business"),
        ("groceries", business_card, -15000, "expense", "personal"),
        ("card-payment", business_cash, -50000, "credit_card_repayment", None),
        ("card-receipt", business_card, 50000, "credit_card_repayment", None),
        ("refund", ledger[9], 20000, "refund", "business"),
        ("loan", business_cash, 200000, "financing", None),
    )
    for name, target, minor, kind, purpose in specs:
        row = await write(
            ledger,
            "spending-golden-" + name,
            minor,
            target=target,
            transaction_date=date(2026, 11, 26) if kind == "refund" else DAY,
        )
        await manual_type(ledger, row, kind)
        if purpose is not None:
            await category(
                ledger,
                row,
                "expenses.food.groceries" if name == "groceries" else "expenses.equipment",
            )
            workspace = ledger[4] if purpose == "business" else ledger[3]
            await decide(
                ledger,
                row,
                purpose,
                split=(Allocation(workspace.id, Money(minor, "USD", 2), purpose),),
            )
    before = await bank_digest(ledger)
    selected = await selection(ledger, workspaces=(ledger[3], ledger[4]))
    actual = group(await report(ledger, selected))
    assert actual.complete is None and actual.observed is not None
    assert (
        actual.observed.gross.amount_minor,
        actual.observed.refunds.amount_minor,
        actual.observed.net.amount_minor,
    ) == (135000, 20000, 115000)
    assert actual.observed.purchase_count == 2 and actual.observed.refund_count == 1
    assert actual.observed.transaction_count == 3
    assert bucket(actual, "source_workspace", str(ledger[3].id)).amounts.net.amount_minor == 100000
    assert bucket(actual, "source_workspace", str(ledger[4].id)).amounts.net.amount_minor == 15000
    purposes = await selection(ledger, workspaces=(ledger[3], ledger[4]), basis="economic_purpose")
    by_purpose = group(await report(ledger, purposes))
    business = [
        row
        for row in by_purpose.buckets
        if row.dimension == "purpose"
        and row.workspace_id == ledger[4].id
        and row.purpose == "business"
    ]
    personal = [
        row
        for row in by_purpose.buckets
        if row.dimension == "purpose"
        and row.workspace_id == ledger[3].id
        and row.purpose == "personal"
    ]
    assert len(business) == len(personal) == 1
    assert business[0].amounts.net.amount_minor == 100000
    assert personal[0].amounts.net.amount_minor == 15000
    assert await bank_digest(ledger) == before


async def test_actual_refund_in_next_month_produces_negative_net_without_rewriting_purchase(
    contribution_ledger,
):
    ledger = contribution_ledger
    purchase = await write(
        ledger, "spending-prior-purchase", -120000, transaction_date=date(2026, 11, 30)
    )
    await manual_type(ledger, purchase, "expense")
    await category(ledger, purchase, "expenses.equipment")
    refund = await write(
        ledger, "spending-december-refund", 20000, transaction_date=date(2026, 12, 1)
    )
    await category(ledger, refund, "expenses.equipment")
    december = await selection(ledger, start=date(2026, 12, 1), end_exclusive=date(2027, 1, 1))
    offered = (await offers(ledger, december, refund)).items[0]
    await review(
        ledger, await propose(ledger, december, purchase, refund, 20000, offered.evidence_revision)
    )
    before = await bank_digest(ledger)
    later = group(await report(ledger, december))
    assert (
        later.observed.gross.amount_minor,
        later.observed.refunds.amount_minor,
        later.observed.net.amount_minor,
    ) == (0, 20000, -20000)
    assert bucket(later, "category", "expenses.equipment").amounts.net.amount_minor == -20000
    prior = group(await report(ledger, await selection(ledger)))
    assert (
        prior.observed.gross.amount_minor,
        prior.observed.refunds.amount_minor,
        prior.observed.net.amount_minor,
    ) == (120000, 0, 120000)
    assert await bank_digest(ledger) == before


async def test_current_mixed_allocation_is_exact_and_multiple_currency_sources_stay_separate(
    contribution_ledger,
):
    ledger = contribution_ledger
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[4].id, "financial_data", privacy.POLICY_VERSION)
    purchase = await write(ledger, "spending-mixed", -10000)
    await manual_type(ledger, purchase, "expense")
    await category(ledger, purchase, "expenses.food.groceries")
    await decide(
        ledger,
        purchase,
        "mixed",
        split=(
            Allocation(ledger[4].id, Money(-7000, "USD", 2), "business"),
            Allocation(ledger[3].id, Money(-3000, "USD", 2), "personal"),
        ),
    )
    source = group(await report(ledger, await selection(ledger)))
    assert source.observed.gross.amount_minor == 10000
    purpose_scope = await selection(
        ledger, workspaces=(ledger[3], ledger[4]), basis="economic_purpose"
    )
    actual = group(
        await report(
            ledger,
            purpose_scope,
            purposes=frozenset({"business"}),
            purpose_workspaces=(ledger[4].id,),
        )
    )
    assert actual.observed.gross.amount_minor == 7000
    assert actual.observed.transaction_count == actual.observed.allocation_count == 1
    assert bucket(actual, "category", "expenses.food").amounts.gross.amount_minor == 7000
    euro = await account(ledger, "spending-euro", currency="EUR")
    euro_purchase = await write(ledger, "spending-exact-euro", -9007199254740993, target=euro)
    await manual_type(ledger, euro_purchase, "expense")
    await category(ledger, euro_purchase, "expenses.equipment")
    mixed = await report(ledger, await selection(ledger, currency=None))
    assert {row.currency for row in mixed.report.groups} == {"USD", "EUR"}
    assert group(mixed, "USD").observed.gross.amount_minor == 10000
    assert group(mixed, "EUR").observed.gross.to_json()["amount_minor"] == "9007199254740993"


async def test_actual_mock_history_and_current_personal_proof_enable_only_the_verified_period(
    contribution_ledger, trusted_history_source
):
    ledger = contribution_ledger
    _, _, accounts = trusted_history_source
    await acquire_history(ledger, trusted_history_source)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        records = await finance.list_transactions(
            context, await resolve_scope(context, "workspace", [ledger[3].id])
        )
        cash = [row for row in records if row.account_id == accounts["cash"].id]
        assert sorted(row.facts.normalized().amount_minor for row in cash) == [-120000, 1500]
        for row in cash:
            await finance.classify(
                context,
                await resolve_scope(context, "workspace", [ledger[3].id]),
                row.id,
                row.source_revision,
                0,
                ClassificationInput(
                    purpose="personal",
                    economic_type="expense"
                    if row.facts.normalized().amount_minor < 0
                    else "refund",
                ),
            )
    # Genuine second bounded acquisition, not a hand-written complete flag.
    await acquire_history(ledger, trusted_history_source)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (await analytics_history.current(context, accounts["cash"].id)).state == "complete"
    selected = await selection(
        ledger, accounts=(accounts["cash"],), start=DAY, end_exclusive=DAY + timedelta(days=1)
    )
    unconfigured = group(await report(ledger, selected))
    assert unconfigured.complete is None and unconfigured.comparison_eligible is False
    for basis in ("account_activity", "economic_purpose"):
        scope = await selection(
            ledger,
            accounts=(accounts["cash"],),
            start=DAY,
            end_exclusive=DAY + timedelta(days=1),
            basis=basis,
        )
        actual = group(await report(ledger, scope, profile=PROFILE))
        assert actual.complete is not None and actual.comparison_eligible is True
        assert (
            actual.complete.gross.amount_minor,
            actual.complete.refunds.amount_minor,
            actual.complete.net.amount_minor,
        ) == (120000, 1500, 118500)
    wider = await selection(ledger, accounts=(accounts["cash"],))
    partial = group(await report(ledger, wider, profile=PROFILE))
    assert partial.observed.net.amount_minor == 118500
    assert partial.complete is None and partial.comparison_eligible is False


async def test_unassigned_economic_purpose_remains_visible_under_default_targets_and_revocation(
    contribution_ledger,
):
    ledger = contribution_ledger
    purchase = await write(ledger, "spending-unassigned-purpose", -1000)
    await manual_type(ledger, purchase, "expense")
    selected = await selection(ledger, basis="economic_purpose")
    actual = group(await report(ledger, selected))
    assert actual.observed.gross.amount_minor == 0
    assert actual.unresolved.outflows.amount_minor == 1000
    assert actual.unresolved.transaction_ids == (purchase.id,)
    assert actual.complete is None
    assert any(row.dimension == "purpose" and row.workspace_id is None for row in actual.buckets)
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await report(ledger, selected)


async def test_actual_later_enrichment_cannot_replace_the_current_manual_spending_category(
    categorized, ledger
):
    row = categorized[1]
    await manual_type(ledger, row, "expense")
    await category(ledger, row, "expenses.equipment")
    selected = await selection(ledger, accounts=(ledger[8],))
    before_bank = await bank_digest(ledger)
    before = group(await report(ledger, selected, evaluated_at=NOW + timedelta(minutes=1)))
    assert bucket(before, "category", "expenses.equipment").amounts.gross.amount_minor == 1000
    scope = await prepare(ledger, categorized)
    await store(ledger, scope, complete())
    after = group(await report(ledger, selected, evaluated_at=NOW + timedelta(minutes=1)))
    assert bucket(after, "category", "expenses.equipment").amounts.gross.amount_minor == 1000
    assert after.observed.gross.amount_minor == 1000
    assert await bank_digest(ledger) == before_bank


async def test_actual_current_personal_pending_survives_purpose_filters_without_posted_spending(
    contribution_ledger,
):
    ledger = contribution_ledger
    waiting = await write(ledger, "spending-personal-pending", -500, status="pending")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            waiting.id,
            1,
            0,
            ClassificationInput(purpose="personal", economic_type="expense"),
        )
    selected = await selection(ledger, basis="economic_purpose", include_pending=True)
    actual = group(await report(ledger, selected, purposes=frozenset({"personal"})))
    assert actual.pending.outflows.amount_minor == 500
    assert actual.pending.transaction_ids == (waiting.id,)
    assert actual.pending.transaction_count == 1 and actual.pending.allocation_count == 0
    assert actual.observed is None and actual.complete is None


@pytest.mark.parametrize("invalid_target_kind", [False, True])
async def test_actual_legacy_personal_classification_and_business_allocation_stay_unresolved(
    contribution_ledger,
    invalid_target_kind,
):
    ledger = contribution_ledger
    purchase = await write(ledger, "spending-legacy-purpose-conflict", -1000)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[4].id, "financial_data", privacy.POLICY_VERSION)
        scope = await resolve_scope(context, "unified", None)
        await finance.classify(
            context,
            scope,
            purchase.id,
            1,
            0,
            ClassificationInput(
                purpose="business" if invalid_target_kind else "personal", economic_type="expense"
            ),
        )
        await finance.finalize_allocations(
            context,
            scope,
            purchase.id,
            1,
            0,
            (
                Allocation(
                    ledger[3].id if invalid_target_kind else ledger[4].id,
                    Money(-1000, "USD", 2),
                    "business",
                ),
            ),
        )
    before = await bank_digest(ledger)
    ordinary = group(await report(ledger, await selection(ledger)))
    assert ordinary.observed.gross.amount_minor == 1000
    selected = await selection(ledger, workspaces=(ledger[3], ledger[4]), basis="economic_purpose")
    actual = group(await report(ledger, selected, purpose_workspaces=(ledger[4].id,)))
    assert actual.observed.gross.amount_minor == 0
    assert actual.unresolved.outflows.amount_minor == 1000
    assert actual.unresolved.transaction_ids == (purchase.id,)
    assert actual.complete is None and not actual.comparison_eligible
    assert any(row.dimension == "purpose" and row.workspace_id is None for row in actual.buckets)
    assert await bank_digest(ledger) == before
