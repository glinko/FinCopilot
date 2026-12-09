"""Actual current SQL/Owner refund and financing evidence, not fixture flags."""

import asyncio
from datetime import date
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import economic_contributions as economic
from fincopilot_api.settings import load_migration_settings
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent
from test_transfer_matching import (
    account,
    bank_digest,
    manual_type,
    relationship_count,
    review,
    selection,
    write,
)

pytestmark = pytest.mark.integration
POLICY = economic.RefundPolicy("independent-synthetic-refund-calendar-v1", 90)


@pytest.fixture
async def contribution_ledger(economic_ledger, migration_engine):
    """Remove only this nonce's P1 decisions before the inherited bank teardown."""
    try:
        yield economic_ledger
    finally:
        tenant = economic_ledger[3].tenant_id
        assert tenant == economic_ledger[0].kw["info"]["tenant_id"]
        settings = load_migration_settings()
        with migration_engine.begin() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
            ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
            assert (
                db.scalar(text("SELECT slug FROM app.tenants WHERE id=:tenant"), {"tenant": tenant})
                == "finance-" + tenant.hex
            )
            for table in (
                "projection_revocations",
                "business_projections",
                "transfer_reviews",
                "purpose_reviews",
                "attribution_source_versions",
                "category_decisions",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant}
                )


async def current(ledger, selected, *rows):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await economic.contributions(
            context, selected, tuple(row.id for row in rows) if rows else None
        )


def amounts(value):
    return {
        kind: sum(part.amount.amount_minor for part in value.parts if part.kind == kind)
        for kind in {part.kind for part in value.parts}
    }


async def offers(ledger, selected, refund, **options):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await economic.refund_candidates(context, selected, refund.id, POLICY, **options)


async def propose(ledger, selected, purchase, refund, matched, proof, *, request_id=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await economic.propose_refund(
            context,
            selected,
            purchase.id,
            refund.id,
            Money(matched, refund.facts.normalized().currency, 2),
            POLICY,
            request_id or uuid4(),
            proof,
        )


async def test_confirmed_financing_principal_and_explicit_interest_stay_separate(
    contribution_ledger,
):
    ledger = contribution_ledger
    loan = await write(ledger, "contribution-loan", 500000)
    principal = await write(ledger, "contribution-principal", -10000)
    interest = await write(ledger, "contribution-explicit-interest", -1250)
    for row, kind in ((loan, "financing"), (principal, "financing"), (interest, "expense")):
        await manual_type(ledger, row, kind)
    selected = await selection(ledger)
    before = await bank_digest(ledger)
    result = await current(ledger, selected, loan, principal, interest)
    by_id = {item.record.posting.id: amounts(item) for item in result.items}
    assert by_id == {
        loan.id: {"financing": 500000},
        principal.id: {"financing": -10000},
        interest.id: {"expense": -1250},
    }
    assert sum(part.amount.amount_minor for item in result.items for part in item.parts) == 488750
    assert await bank_digest(ledger) == before


async def test_current_refund_uses_its_own_month_and_authorized_out_of_period_reference(
    contribution_ledger,
):
    ledger = contribution_ledger
    purchase = await write(
        ledger, "contribution-november-purchase", -10000, transaction_date=date(2026, 11, 30)
    )
    await manual_type(ledger, purchase, "expense")
    refund = await write(
        ledger, "contribution-december-refund", 3000, transaction_date=date(2026, 12, 1)
    )
    december = await selection(ledger, start=date(2026, 12, 1), end_exclusive=date(2027, 1, 1))
    found = await offers(ledger, december, refund)
    assert len(found.items) == 1 and found.items[0].purchase.id == purchase.id
    assert found.items[0].auto_confirm_eligible is False
    confirmed = await review(
        ledger,
        await propose(ledger, december, purchase, refund, 3000, found.items[0].evidence_revision),
    )
    assert confirmed.state == "confirmed"
    before = await bank_digest(ledger)
    actual = await current(ledger, december)
    assert [item.record.posting.id for item in actual.items] == [refund.id]
    assert amounts(actual.items[0]) == {"refund": 3000}
    assert actual.items[0].record.posting.date == date(2026, 12, 1)
    november = await selection(ledger)
    prior = await current(ledger, november, purchase)
    assert amounts(prior.items[0]) == {"expense": -10000}
    assert prior.items[0].record.posting.date == date(2026, 11, 30)
    with pytest.raises(FinancialAccessDenied):
        await current(ledger, december, purchase)
    assert await bank_digest(ledger) == before


async def test_partial_and_multiple_refunds_conserve_source_and_reject_actual_overmatch(
    contribution_ledger,
):
    ledger = contribution_ledger
    purchase = await write(ledger, "contribution-cap-purchase", -10000)
    first = await write(ledger, "contribution-cap-refund-one", 3500)
    second = await write(ledger, "contribution-cap-refund-two", 2000)
    third = await write(ledger, "contribution-cap-refund-over", 6000)
    selected = await selection(ledger)
    first_offer = next(
        item
        for item in (await offers(ledger, selected, first)).items
        if item.purchase.id == purchase.id
    )
    second_offer = next(
        item
        for item in (await offers(ledger, selected, second)).items
        if item.purchase.id == purchase.id
    )
    await review(
        ledger,
        await propose(ledger, selected, purchase, first, 3000, first_offer.evidence_revision),
    )
    await review(
        ledger,
        await propose(ledger, selected, purchase, second, 2000, second_offer.evidence_revision),
    )
    result = await current(ledger, selected, purchase, first, second)
    by_id = {item.record.posting.id: amounts(item) for item in result.items}
    assert by_id == {
        purchase.id: {"expense": -5000, "unresolved": -5000},
        first.id: {"refund": 3000, "unresolved": 500},
        second.id: {"refund": 2000},
    }
    before = await bank_digest(ledger)
    offered = next(
        item
        for item in (await offers(ledger, selected, third)).items
        if item.purchase.id == purchase.id
    )
    candidate = await propose(ledger, selected, purchase, third, 6000, offered.evidence_revision)
    with pytest.raises(FinancialValidation):
        await review(ledger, candidate)
    assert await bank_digest(ledger) == before
    assert {
        item.record.posting.id: amounts(item)
        for item in (await current(ledger, selected, purchase, first, second)).items
    } == by_id


async def test_concurrent_refund_confirmation_cannot_double_consume_a_purchase(contribution_ledger):
    ledger = contribution_ledger
    purchase = await write(ledger, "contribution-race-purchase", -10000)
    refunds = [await write(ledger, f"contribution-race-refund-{i}", 6000) for i in range(2)]
    selected = await selection(ledger)
    proposals = []
    for refund in refunds:
        offered = next(
            item
            for item in (await offers(ledger, selected, refund)).items
            if item.purchase.id == purchase.id
        )
        proposals.append(
            await propose(ledger, selected, purchase, refund, 6000, offered.evidence_revision)
        )

    async def confirm(candidate):
        try:
            await review(ledger, candidate)
            return "confirmed"
        except FinancialValidation:
            return "overmatched"

    assert sorted(await asyncio.gather(*(confirm(row) for row in proposals))) == [
        "confirmed",
        "overmatched",
    ]
    result = await current(ledger, selected, purchase, *refunds)
    purchase_part = next(value for value in result.items if value.record.posting.id == purchase.id)
    assert amounts(purchase_part) == {"expense": -6000, "unresolved": -4000}
    assert (
        sum(
            part.amount.amount_minor
            for value in result.items
            if value.record.posting.id in {r.id for r in refunds}
            for part in value.parts
            if part.kind == "refund"
        )
        == 6000
    )


async def test_refund_rejection_idempotency_and_source_change_keep_current_evidence_truthful(
    contribution_ledger, migration_engine
):
    ledger = contribution_ledger
    purchase = await write(ledger, "contribution-reject-purchase", -10000)
    refund = await write(ledger, "contribution-reject-refund", 3000)
    selected = await selection(ledger)
    offered = (await offers(ledger, selected, refund)).items[0]
    key = uuid4()
    proposed = await propose(
        ledger, selected, purchase, refund, 3000, offered.evidence_revision, request_id=key
    )
    assert (
        await propose(
            ledger, selected, purchase, refund, 3000, offered.evidence_revision, request_id=key
        )
    ).id == proposed.id
    with pytest.raises(FinancialConflict):
        await propose(
            ledger, selected, purchase, refund, 2000, offered.evidence_revision, request_id=key
        )
    rejected = await review(ledger, proposed, "rejected")
    assert (await offers(ledger, selected, refund)).items == ()
    repeated = await propose(
        ledger, selected, purchase, refund, 3000, rejected.current_evidence_revision
    )
    assert repeated.id == rejected.id and repeated.state == "rejected"
    assert amounts((await current(ledger, selected, refund)).items[0]) == {"unresolved": 3000}
    assert await relationship_count(ledger, migration_engine) == 1
    changed = await write(ledger, "contribution-reject-purchase", -11000, expected=1)
    assert changed.id == purchase.id and changed.source_revision == 2
    fresh = (await offers(ledger, selected, refund)).items[0]
    assert fresh.purchase.id == purchase.id and fresh.evidence_revision != offered.evidence_revision
    with pytest.raises(FinancialConflict):
        await propose(ledger, selected, changed, refund, 3000, offered.evidence_revision)


async def test_confirmed_refund_becomes_unresolved_after_original_source_correction(
    contribution_ledger,
):
    ledger = contribution_ledger
    purchase = await write(ledger, "contribution-change-purchase", -10000)
    refund = await write(ledger, "contribution-change-refund", 3000)
    selected = await selection(ledger)
    offered = (await offers(ledger, selected, refund)).items[0]
    confirmed = await review(
        ledger, await propose(ledger, selected, purchase, refund, 3000, offered.evidence_revision)
    )
    assert amounts((await current(ledger, selected, refund)).items[0]) == {"refund": 3000}
    await write(ledger, "contribution-change-purchase", -9000, expected=1)
    result = await current(ledger, selected, refund)
    assert amounts(result.items[0]) == {"unresolved": 3000}
    with pytest.raises(FinancialConflict):
        await review(ledger, confirmed)


async def test_unknown_owner_related_and_unselected_original_do_not_create_supported_income(
    contribution_ledger,
):
    ledger = contribution_ledger
    peer = await account(ledger, "contribution-unselected-origin")
    purchase = await write(ledger, "contribution-hidden-origin", -10000, target=peer)
    refund = await write(ledger, "contribution-visible-refund", 3000)
    unknown = await write(ledger, "contribution-visible-unknown", -800)
    owner = await write(ledger, "contribution-visible-owner", 400)
    await manual_type(ledger, owner, "owner_related")
    selected = await selection(ledger, accounts=(ledger[8],))
    before = await bank_digest(ledger)
    assert (await offers(ledger, selected, refund)).items == ()
    result = await current(ledger, selected, refund, unknown, owner)
    assert {value.record.posting.id: amounts(value) for value in result.items} == {
        refund.id: {"unresolved": 3000},
        unknown.id: {"unresolved": -800},
        owner.id: {"unresolved": 400},
    }
    assert str(purchase.id) not in repr(result)
    with pytest.raises(FinancialAccessDenied):
        await propose(ledger, selected, purchase, refund, 3000, "a" * 64)
    assert await bank_digest(ledger) == before


async def test_current_contribution_scope_and_refund_search_deny_revoked_or_other_owner(
    contribution_ledger,
):
    ledger = contribution_ledger
    refund = await write(ledger, "contribution-no-role-bypass", 3000)
    selected = await selection(ledger)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(FinancialAccessDenied):
            await economic.contributions(context, selected, (refund.id,))
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    for operation in (current, offers):
        with pytest.raises(FinancialAccessDenied):
            await operation(ledger, selected, refund)
