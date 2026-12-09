"""Real restricted SQL matching and selected-leg financial oracles for P2-05."""

from dataclasses import asdict, replace
from datetime import date
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope, finance, privacy
from fincopilot_api import economic_relationships as economic
from fincopilot_api import transfer_matching as matching
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.models import AccountInput, ClassificationInput
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.transfer_matching import MatchPolicy
from sqlalchemy import text
from test_analytics_races import run_fenced_read
from test_economic_relationship_invariants import bank_digest
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import facts
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent

pytestmark = pytest.mark.integration
POLICY = MatchPolicy("independent-pg-calendar-v1", 3)


async def account(ledger, name, *, workspace=None, actor=None, kind="checking", currency="USD"):
    workspace = workspace or ledger[3]
    actor = actor or ledger[1]
    async with tenant_transaction(ledger[0], actor) as context:
        scope = await resolve_scope(context, "unified", None)
        if workspace.id == ledger[3].id:
            connection = ledger[7]
        else:
            await privacy.grant(context, workspace.id, "financial_data", privacy.POLICY_VERSION)
            connection = await finance.create_connection(
                context,
                scope,
                workspace.id,
                name,
                namespace_id=ledger[0].kw["info"]["namespace_id"],
            )
        return await finance.create_account(
            context,
            scope,
            workspace.id,
            connection.id,
            AccountInput(name, "Synthetic matching account", currency, 2, kind),
        )


async def write(ledger, reference, minor, *, target=None, actor=None, expected=0, **changes):
    target = target or ledger[8]
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            target.id,
            reference,
            replace(facts(minor, currency=target.details.currency), **changes),
            expected,
        )


async def selection(ledger, *, workspaces=None, accounts=None, currency="USD", **changes):
    values = {
        "view": "unified",
        "workspace_ids": tuple(w.id for w in (workspaces or (ledger[3],))),
        "account_ids": tuple(a.id for a in accounts) if accounts is not None else None,
        "start": date(2026, 11, 1),
        "end_exclusive": date(2026, 12, 1),
        "currency": currency,
        **changes,
    }
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await analytics_scope.select_owner(context, analytics_scope.AnalyticsQuery(**values))


async def candidates(ledger, selected, anchor, **options):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await matching.candidates(context, selected, anchor.id, POLICY, **options)


async def effects(ledger, selected, *records):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        result = await matching.effects(context, selected, tuple(record.id for record in records))
    return {item.posting_id: item for item in result.items}


async def propose(ledger, selected, anchor, counterpart, evidence, *, request=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await matching.propose(
            context,
            selected,
            anchor.id,
            counterpart.id,
            POLICY,
            request or uuid4(),
            expected_evidence_revision=evidence,
        )


async def review(ledger, row, state="confirmed"):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await economic.review(
            context,
            await resolve_scope(context, "unified", None),
            row.id,
            economic.RelationshipReview(
                expected_revision=row.revision,
                evidence_revision=row.current_evidence_revision,
                state=state,
                request_id=uuid4(),
            ),
        )


async def manual_type(ledger, row, kind):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            row.id,
            row.source_revision,
            0,
            ClassificationInput(economic_type=kind),
        )


async def test_card_purchase_and_confirmed_repayment_keep_one_expense_and_literal_cash(
    economic_ledger,
):
    """F2-007:125.00 purchase is not another125.00 expense at repayment."""
    ledger = economic_ledger
    purchase = await write(ledger, "matching-card-purchase", -12500, target=ledger[9])
    await manual_type(ledger, purchase, "expense")
    paying = await write(ledger, "matching-card-cash-payment", -12500)
    receipt = await write(ledger, "matching-card-bank-credit", 12500, target=ledger[9])
    selected = await selection(ledger)
    before = await bank_digest(ledger)
    offers = await candidates(ledger, selected, paying)
    assert len(offers.items) == 1 and offers.items[0].kind == "credit_card_payment"
    assert offers.items[0].auto_confirm_eligible is False
    proposed = await propose(ledger, selected, paying, receipt, offers.items[0].evidence_revision)
    assert proposed.state != "confirmed"
    await review(ledger, proposed)
    result = await effects(ledger, selected, purchase, paying, receipt)
    assert result[purchase.id].economic_excluded is False
    assert result[paying.id].economic_excluded is True
    assert result[receipt.id].economic_excluded is True
    assert result[paying.id].cash_movement == Money(-12500, "USD", 2)
    assert result[purchase.id].cash_movement is None and result[receipt.id].cash_movement is None
    assert (
        sum(
            -record.facts.normalized().amount_minor
            for record in (purchase, paying, receipt)
            if record.facts.normalized().amount_minor < 0
            and not result[record.id].economic_excluded
        )
        == 12500
    )
    assert await bank_digest(ledger) == before


async def test_internal_transfer_reverse_anchor_reuses_one_confirmation_and_net_zero_cash(
    economic_ledger,
):
    """F2-008/REL-01: bank identities remain distinct; only economics is linked."""
    ledger = economic_ledger
    peer = await account(ledger, "matching-internal-savings", kind="savings")
    debit = await write(ledger, "matching-internal-debit", -20000)
    credit = await write(ledger, "matching-internal-credit", 20000, target=peer)
    selected = await selection(ledger)
    before = await bank_digest(ledger)
    forward = await candidates(ledger, selected, debit)
    reverse = await candidates(ledger, selected, credit)
    for found in (forward, reverse):
        assert len(found.items) == 1
        assert (found.items[0].source_id, found.items[0].target_id) == (debit.id, credit.id)
        assert found.items[0].auto_confirm_eligible is False
    proposed = await propose(ledger, selected, credit, debit, reverse.items[0].evidence_revision)
    confirmed = await review(ledger, proposed)
    repeated = await propose(ledger, selected, debit, credit, confirmed.current_evidence_revision)
    assert repeated.id == confirmed.id and repeated.state == "confirmed"
    result = await effects(ledger, selected, debit, credit)
    assert all(item.economic_excluded for item in result.values())
    assert result[debit.id].cash_movement == Money(-20000, "USD", 2)
    assert result[credit.id].cash_movement == Money(20000, "USD", 2)
    assert sum(item.cash_movement.amount_minor for item in result.values()) == 0
    assert await bank_digest(ledger) == before


async def test_cross_entity_transfer_keeps_selected_entity_cash_without_hidden_leg_cancellation(
    economic_ledger,
):
    ledger = economic_ledger
    business = await account(ledger, "matching-business-cash", workspace=ledger[4])
    debit = await write(ledger, "matching-personal-transfer", -20000)
    credit = await write(ledger, "matching-business-transfer", 20000, target=business)
    unified = await selection(ledger, workspaces=(ledger[3], ledger[4]))
    offered = (await candidates(ledger, unified, debit)).items[0]
    await review(ledger, await propose(ledger, unified, debit, credit, offered.evidence_revision))
    result = await effects(ledger, unified, debit, credit)
    assert result[debit.id].cash_movement == Money(-20000, "USD", 2)
    assert result[credit.id].cash_movement == Money(20000, "USD", 2)
    assert result[debit.id].economic_excluded and result[credit.id].economic_excluded
    personal = await selection(ledger, accounts=(ledger[8],))
    only_personal = await effects(ledger, personal, debit)
    assert set(only_personal) == {debit.id}
    assert only_personal[debit.id].cash_movement == Money(-20000, "USD", 2)
    assert only_personal[debit.id].counterparty_selected is False
    assert only_personal[debit.id].economic_excluded is False
    assert str(credit.id) not in repr(asdict(only_personal[debit.id]))


async def test_equal_merchant_purchases_are_preserved_as_two_genuine_bank_records(economic_ledger):
    ledger = economic_ledger
    first = await write(ledger, "matching-genuine-one", -777)
    second = await write(ledger, "matching-genuine-two", -777)
    await manual_type(ledger, first, "expense")
    await manual_type(ledger, second, "expense")
    selected = await selection(ledger)
    before = await bank_digest(ledger)
    assert first.id != second.id
    assert (await candidates(ledger, selected, first)).items == ()
    assert (await candidates(ledger, selected, second)).items == ()
    result = await effects(ledger, selected, first, second)
    assert set(result) == {first.id, second.id}
    assert all(not item.economic_excluded for item in result.values())
    assert sum(item.cash_movement.amount_minor for item in result.values()) == -1554
    assert await bank_digest(ledger) == before


async def test_ambiguous_candidates_page_by_visible_counterpart_without_auto_confirmation(
    economic_ledger,
):
    ledger = economic_ledger
    peer = await account(ledger, "matching-many-peer")
    anchor = await write(ledger, "matching-many-debit", -6000)
    peers = [await write(ledger, f"matching-many-{i}", 6000, target=peer) for i in range(5)]
    selected = await selection(ledger)
    before = await bank_digest(ledger)
    seen, cursor = [], None
    for _ in range(3):
        page = await candidates(ledger, selected, anchor, limit=2, cursor=cursor)
        assert page.coverage == "bounded_local_window" and len(page.items) <= 2
        assert all(offer.auto_confirm_eligible is False for offer in page.items)
        seen.extend(offer.counterpart.id for offer in page.items)
        cursor = page.next_cursor
        if cursor is None:
            break
    assert cursor is None and len(seen) == len(set(seen)) == 5
    assert set(seen) == {row.id for row in peers}
    assert await bank_digest(ledger) == before


async def test_candidate_sql_obeys_exact_selected_accounts_currency_period_and_posted_state(
    economic_ledger,
):
    ledger = economic_ledger
    peer = await account(ledger, "matching-window-visible")
    outside_account = await account(ledger, "matching-window-unselected")
    euro_account = await account(ledger, "matching-window-euro", currency="EUR")
    anchor = await write(ledger, "matching-window-anchor", -20000)
    visible = await write(
        ledger, "matching-window-included", 20000, target=peer, transaction_date=date(2026, 11, 26)
    )
    await write(ledger, "matching-window-unselected-record", 20000, target=outside_account)
    await write(ledger, "matching-window-euro-record", 20000, target=euro_account)
    await write(
        ledger,
        "matching-window-exclusive-boundary",
        20000,
        target=peer,
        transaction_date=date(2026, 11, 27),
    )
    await write(ledger, "matching-window-pending", 20000, target=peer, status="pending")
    selected = await selection(
        ledger,
        accounts=(ledger[8], peer),
        start=date(2026, 11, 25),
        end_exclusive=date(2026, 11, 27),
    )
    page = await candidates(ledger, selected, anchor)
    assert [item.counterpart.id for item in page.items] == [visible.id]
    assert page.next_cursor is None


async def test_missing_and_private_counterparts_have_the_same_nonrevealing_search_result(
    economic_ledger,
):
    ledger = economic_ledger
    anchor = await write(ledger, "matching-private-anchor", -20000)
    selected = await selection(ledger)
    absent = await candidates(ledger, selected, anchor)
    private_account = await account(
        ledger, "matching-private-peer", workspace=ledger[6], actor=ledger[2]
    )
    private = await write(
        ledger, "matching-private-counterpart", 20000, target=private_account, actor=ledger[2]
    )
    hidden = await candidates(ledger, selected, anchor)
    assert absent.items == hidden.items == () and absent.next_cursor == hidden.next_cursor is None
    assert absent.revision == hidden.revision
    assert str(private.id) not in repr(asdict(hidden))
    messages = []
    for target in (private, replace(private, id=uuid4())):
        with pytest.raises(FinancialAccessDenied) as denied:
            await propose(ledger, selected, anchor, target, "a" * 64)
        messages.append(str(denied.value))
    assert messages[0] == messages[1]


async def test_legacy_reverse_rejection_cannot_be_reoffered_or_bypassed_with_a_second_header(
    economic_ledger,
):
    ledger = economic_ledger
    peer = await account(ledger, "matching-reverse-peer")
    debit = await write(ledger, "matching-reverse-debit", -1200)
    credit = await write(ledger, "matching-reverse-credit", 1200, target=peer)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        proof = await economic.snapshot(context, scope, credit.id, debit.id)
        legacy = await economic.propose(
            context,
            scope,
            economic.RelationshipDraft(
                kind="internal_transfer",
                source_id=credit.id,
                target_id=debit.id,
                matched_amount_minor="1200",
                currency="USD",
                evidence_revision=proof.evidence_revision,
            ),
            uuid4(),
        )
    rejected = await review(ledger, legacy, "rejected")
    selected = await selection(ledger)
    assert (await candidates(ledger, selected, debit)).items == ()
    assert (await candidates(ledger, selected, credit)).items == ()
    for anchor, counterpart in ((debit, credit), (credit, debit)):
        repeated = await propose(
            ledger, selected, anchor, counterpart, rejected.current_evidence_revision
        )
        assert repeated.id == rejected.id and repeated.state == "rejected"
        assert repeated.revision == rejected.revision
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (
            await context.session.scalar(
                text("SELECT count(*) FROM app.economic_relationships WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == 1
        )


async def test_source_correction_invalidates_transfer_exclusion_and_preserves_literal_bank_history(
    economic_ledger,
):
    ledger = economic_ledger
    peer = await account(ledger, "matching-change-peer")
    debit = await write(ledger, "matching-change-debit", -1200)
    credit = await write(ledger, "matching-change-credit", 1200, target=peer)
    selected = await selection(ledger)
    offered = (await candidates(ledger, selected, debit)).items[0]
    confirmed = await review(
        ledger, await propose(ledger, selected, debit, credit, offered.evidence_revision)
    )
    assert all(
        item.economic_excluded for item in (await effects(ledger, selected, debit, credit)).values()
    )
    changed = await write(ledger, "matching-change-debit", -1199, expected=1)
    result = await effects(ledger, selected, changed, credit)
    assert changed.id == debit.id and changed.source_revision == 2
    assert all(not item.economic_excluded for item in result.values())
    assert result[changed.id].cash_movement == Money(-1199, "USD", 2)
    assert result[credit.id].cash_movement == Money(1200, "USD", 2)
    with pytest.raises(FinancialConflict):
        await review(ledger, confirmed)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        amounts = (
            (
                await context.session.execute(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id ORDER BY revision"
                    ),
                    {"id": debit.id},
                )
            )
            .scalars()
            .all()
        )
    assert amounts == [-1200, -1199]


async def test_one_sided_current_manual_settlement_uses_existing_confirmation_and_no_fake_counterpart(
    economic_ledger,
):
    ledger = economic_ledger
    paying = await write(ledger, "matching-one-sided-payment", -12500)
    await manual_type(ledger, paying, "credit_card_repayment")
    selected = await selection(ledger)
    before = await bank_digest(ledger)
    assert (await candidates(ledger, selected, paying)).items == ()
    result = (await effects(ledger, selected, paying))[paying.id]
    assert result.economic_excluded is True and result.treatment == "excluded"
    assert result.cash_movement == Money(-12500, "USD", 2)
    assert result.counterparty_selected is False
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (
            await context.session.scalar(
                text("SELECT count(*) FROM app.economic_relationships WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == 0
        )
    assert await bank_digest(ledger) == before


async def test_source_minimum_has_no_overflow_or_impossible_positive_counterpart(economic_ledger):
    ledger = economic_ledger
    peer = await account(ledger, "matching-minimum-peer")
    minimum = await write(ledger, "matching-minimum", -9223372036854775808)
    await write(ledger, "matching-positive-maximum", 9223372036854775807, target=peer)
    selected = await selection(ledger)
    assert (await candidates(ledger, selected, minimum)).items == ()
    result = (await effects(ledger, selected, minimum))[minimum.id]
    assert result.cash_movement == Money(-9223372036854775808, "USD", 2)
    assert result.economic_excluded is False


async def test_matching_read_holds_real_consent_fence_then_saved_selection_is_denied(
    economic_ledger, migration_engine
):
    ledger = economic_ledger
    peer = await account(ledger, "matching-consent-peer")
    debit = await write(ledger, "matching-consent-debit", -1200)
    await write(ledger, "matching-consent-credit", 1200, target=peer)
    selected = await selection(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row.id
            for row in await privacy.list_consents(context, limit=100)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["page"] = await matching.candidates(context, selected, debit.id, POLICY)
            assert len(captured["page"].items) == 1
            entered.set()
            await release.wait()

    async def revoke(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    await run_fenced_read(reader, revoke, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        await candidates(ledger, selected, debit)
    with pytest.raises(FinancialAccessDenied):
        await effects(ledger, selected, debit)


async def test_saved_owner_selection_is_denied_to_another_tenant_member(economic_ledger):
    ledger = economic_ledger
    debit = await write(ledger, "matching-no-owner-bypass", -1200)
    selected = await selection(ledger)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(FinancialAccessDenied):
            await matching.candidates(context, selected, debit.id, POLICY)
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await candidates(ledger, selected, debit)
