"""Real restricted SQL matching and selected-leg financial oracles for P2-05."""

from dataclasses import asdict, replace
from datetime import date
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope, finance, privacy
from fincopilot_api import economic_relationships as economic
from fincopilot_api import transfer_matching as matching
from fincopilot_api.migrate import migration_head
from fincopilot_api.migrations.versions import (
    p205_0036_transfer_matching as matching_migration,
)
from fincopilot_api.migrations.versions import (
    p221_0049_analytics_collectors as current_collectors,
)
from fincopilot_api.settings import load_migration_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.models import AccountInput, ClassificationInput
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.transfer_matching import MatchPolicy
from index_plan_fixture import plan_property
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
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


async def relationship_count(ledger, migration_engine):
    """Private rows stay denied to the app; a guarded observer counts this nonce."""
    tenant = ledger[3].tenant_id
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    statement = text("SELECT count(*) FROM app.economic_relationships WHERE tenant_id=:tenant")
    with pytest.raises(DBAPIError) as denied:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.scalar(statement, {"tenant": tenant})
    assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    settings = load_migration_settings()
    with migration_engine.connect() as db:
        assert tuple(
            db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
        ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
        assert tuple(
            db.execute(
                text(
                    "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
                    "FROM pg_roles WHERE rolname=current_user"
                )
            ).one()
        ) == ("fincopilot_migrator", False, False, False, False, False)
        assert (
            db.scalar(
                text("SELECT slug FROM app.tenants WHERE id=:tenant"),
                {"tenant": tenant},
            )
            == "finance-" + tenant.hex
        )
        return db.scalar(statement, {"tenant": tenant})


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
        assert (found.items[0].source_id, found.items[0].target_id) == (
            debit.id,
            credit.id,
        )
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


async def test_equal_merchant_purchases_are_preserved_as_two_genuine_bank_records(
    economic_ledger,
):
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
        ledger,
        "matching-window-included",
        20000,
        target=peer,
        transaction_date=date(2026, 11, 26),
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
        ledger,
        "matching-private-counterpart",
        20000,
        target=private_account,
        actor=ledger[2],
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
    economic_ledger, migration_engine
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
    assert await relationship_count(ledger, migration_engine) == 1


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
        ledger,
        await propose(ledger, selected, debit, credit, offered.evidence_revision),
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
    economic_ledger, migration_engine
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
    assert await relationship_count(ledger, migration_engine) == 0
    assert await bank_digest(ledger) == before


async def test_source_minimum_has_no_overflow_or_impossible_positive_counterpart(
    economic_ledger,
):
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


async def test_saved_owner_selection_is_denied_to_another_tenant_member(
    economic_ledger,
):
    ledger = economic_ledger
    debit = await write(ledger, "matching-no-owner-bypass", -1200)
    selected = await selection(ledger)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(FinancialAccessDenied):
            await matching.candidates(context, selected, debit.id, POLICY)
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await candidates(ledger, selected, debit)


async def test_legacy_reverse_confirmed_header_is_reused_without_double_consumption(
    economic_ledger, migration_engine
):
    ledger = economic_ledger
    peer = await account(ledger, "matching-reverse-confirmed-peer")
    debit = await write(ledger, "matching-reverse-confirmed-debit", -1200)
    credit = await write(ledger, "matching-reverse-confirmed-credit", 1200, target=peer)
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
    confirmed = await review(ledger, legacy)
    selected = await selection(ledger)
    for anchor, other in ((debit, credit), (credit, debit)):
        assert (await candidates(ledger, selected, anchor)).items == ()
        current = await propose(
            ledger, selected, anchor, other, confirmed.current_evidence_revision
        )
        assert current.id == confirmed.id and current.state == "confirmed"
        assert current.revision == confirmed.revision
    result = await effects(ledger, selected, debit, credit)
    assert result[debit.id].economic_excluded and result[credit.id].economic_excluded
    assert result[debit.id].cash_movement == Money(-1200, "USD", 2)
    assert result[credit.id].cash_movement == Money(1200, "USD", 2)
    assert await relationship_count(ledger, migration_engine) == 1


async def test_matching_index_private_guard_and_owned_ddl_roundtrip_preserve_existing_data(
    economic_ledger, migration_engine, monkeypatch
):
    """Exercise only0036 index/functions, retaining ledger, source and P204 history."""
    ledger = economic_ledger
    settings = load_migration_settings()
    head = migration_head()

    # 0041/0042 own no transfer index/function. Preserve every unrelated definition,
    # including staff/privacy wrappers, through the same exact fingerprints.
    assert head in {
        "p205_0036",
        "p206_0037",
        "p210_0038",
        "p211_0039",
        "p214_0040",
        "p226_pref1",
        "p214_0041",
        "p215_0042",
        "p216_merge1",  # Empty merge owns no domain DDL; exact fingerprints remain.
        "p216_0043",  # Plan picker owns neither matching function; preserve its ACL too.
        "p219_0044",  # Bounded contribution read helper owns neither matching function.
        "p221_0045",  # Additive invalidation metadata retains exact matching DDL/ACL.
        "p221_0046",  # Owner guard consolidation owns no matching function/index.
        "p221_0047",  # Private contribution source owns no matching function/index.
        "p221_0048",  # Job metadata does not replace the matching guard.
        "p221_0049",  # Scoped guard/ACL is forward restored after sealed DDL.
        "p222_0050",  # Staff withdrawal owns no matching function/index.
        "p222_0051",  # Staff proof erasure owns no matching function/index.
        "p231_0052",
        "p238_0053",  # Management-only functions preserve the owned analytics DDL.
        "p225_0054",  # Origin wrappers own none of these analytics/transfer bodies.
        "p225_0055",  # Only the private demo reset leaf changes.
        "p240_0056",  # Additive public-brand DDL owns no matching function or ACL.
        "p241_0057",  # Additive enrollment DDL owns no matching function or ACL.
        "p241_0058",  # Private enrollment restore hook preserves financial bodies/ACLs.
        "p225_0059",  # Owner status cardinality helper preserves financial bodies/ACLs.
        "p248_0060",  # Platform lifecycle preserves financial functions and ACLs.
        "p235_0062",  # Isolated statistics preserve financial contracts.
        "p235_0063",
        "p236_0064",
        "p249_0065",
        "p250_0066",
        "p234_0067",
        "p232_0068",
        "p233_0069",  # Admin metadata leaves financial ACLs intact.
        "p229_0070",  # Quiltt pin metadata preserves financial ACLs.
    }, "Review owned rollback scope at a later schema head"
    peer = await account(ledger, "matching-ddl-peer")
    debit = await write(ledger, "matching-ddl-debit", -1200)
    credit = await write(ledger, "matching-ddl-credit", 1200, target=peer)
    purchase = await write(ledger, "matching-ddl-preserved-manual-expense", -99)
    await manual_type(ledger, purchase, "expense")
    selected = await selection(ledger)
    offered = (await candidates(ledger, selected, debit)).items[0]
    confirmed = await review(
        ledger,
        await propose(ledger, selected, debit, credit, offered.evidence_revision),
    )
    before_bank = await bank_digest(ledger)
    owned = {
        "app.transfer_guard(uuid[],uuid[],date,date,text)",
        "app.transfer_posting(uuid[],uuid[],uuid,date,date,text)",
        "app.transfer_pair(uuid[],uuid[],uuid,uuid,date,date,text,integer)",
        "app.transfer_candidates(uuid[],uuid[],uuid,date,date,text,integer,uuid,integer)",
        "app.transfer_effect_inputs(uuid[],uuid[],uuid[],date,date,text)",
    }

    def guard(db):
        assert tuple(
            db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
        ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
        assert tuple(
            db.execute(
                text(
                    "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
                    "FROM pg_roles WHERE rolname=current_user"
                )
            ).one()
        ) == ("fincopilot_migrator", False, False, False, False, False)
        db.execute(text("SELECT pg_advisory_xact_lock(7093002)"))

    def functions(db):
        return {
            name.replace(", ", ","): (
                definition,
                security,
                tuple(config or ()),
                acl,
                owner,
            )
            for name, definition, security, config, acl, owner in db.execute(
                text(
                    "SELECT n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')',"
                    "md5(pg_get_functiondef(p.oid)),p.prosecdef,p.proconfig,p.proacl::text,r.rolname "
                    "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                    "JOIN pg_roles r ON r.oid=p.proowner WHERE n.nspname='app' AND p.prokind IN ('f','p')"
                )
            ).all()
        }

    def preserved(db):
        state = [db.scalar(text("SELECT version_num FROM app.alembic_version"))]
        # Hashes establish exact row preservation without putting private row
        # payloads in assertion diagnostics. These are the nonempty source,
        # decision, history and receipt tables touched by the assigned seam.
        for table in (
            "transactions",
            "transaction_versions",
            "classifications",
            "economic_relationships",
            "economic_relationship_history",
            "economic_relationship_requests",
        ):
            state.append(
                tuple(
                    db.execute(
                        text(
                            "SELECT count(*),md5(COALESCE(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text)::text,'[]')) "
                            f"FROM app.{table} x WHERE tenant_id=:tenant"
                        ),
                        {"tenant": ledger[3].tenant_id},
                    ).one()
                )
            )
        state.append(
            tuple(
                db.execute(
                    text(
                        "SELECT c.relname,r.rolname,c.relrowsecurity,c.relforcerowsecurity "
                        "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                        "JOIN pg_roles r ON r.oid=c.relowner WHERE n.nspname='app' "
                        "AND c.relkind IN ('r','p') ORDER BY c.relname"
                    )
                ).all()
            )
        )
        return tuple(state)

    def index(db):
        return db.scalar(
            text("SELECT pg_get_indexdef(to_regclass('app.transfer_posted_amount_date'))")
        )

    with migration_engine.begin() as db:
        guard(db)
        before_functions, before_data, before_index = (
            functions(db),
            preserved(db),
            index(db),
        )
        assert before_data[0] == head and owned <= set(before_functions)
        assert (
            "(tenant_id, source_workspace_id, currency, currency_exponent, amount_minor, transaction_date, transaction_id, revision)"
            in before_index
        )
        assert "WHERE" in before_index and "'posted'" in before_index
        for signature in sorted(owned):
            row = db.execute(
                text(
                    "SELECT p.prosecdef,p.proconfig,r.rolname,"
                    "has_function_privilege('fincopilot_app',p.oid,'EXECUTE'),"
                    "has_function_privilege('fincopilot_worker',p.oid,'EXECUTE'),"
                    "EXISTS(SELECT 1 FROM aclexplode(p.proacl) a WHERE a.grantee=0) "
                    "FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner WHERE p.oid=to_regprocedure(:signature)"
                ),
                {"signature": signature},
            ).one()
            assert row[0] is True and row[1] == ["search_path=pg_catalog, pg_temp"]
            assert row[2] == "fincopilot_migrator" and row[4] is False and row[5] is False
            assert row[3] is (not signature.startswith("app.transfer_guard("))
        # Probe the real composite index's predicate+ordering capability, not
        # production keyset order/default planner cost or representative load.
        # Tiny ledgers can correctly prefer the legacy FK index for an unordered
        # query. Require an index-ordered path here without changing app settings.
        db.execute(text("SET LOCAL enable_seqscan=off"))
        db.execute(text("SET LOCAL enable_sort=off"))
        db.execute(text("SET LOCAL enable_incremental_sort=off"))
        plan = db.scalar(
            text(
                "EXPLAIN (FORMAT JSON) SELECT transaction_id FROM app.transaction_versions "
                "WHERE tenant_id=:tenant AND source_workspace_id=:workspace "
                "AND currency='USD' AND currency_exponent=2 "
                "AND amount_minor=1200 AND status='posted' "
                "AND transaction_date BETWEEN DATE '2026-11-22' AND DATE '2026-11-28' "
                "ORDER BY transaction_date,transaction_id,revision"
            ),
            {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
        )

        assert "transfer_posted_amount_date" in plan_property(plan, "Index Name")
        assert not {"Sort", "Incremental Sort"} & plan_property(plan, "Node Type")
    with pytest.raises(DBAPIError) as denied:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.execute(
                text(
                    "SELECT app.transfer_guard(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),"
                    "DATE '2026-11-01',DATE '2026-12-01','USD')"
                ),
                {"workspaces": [ledger[3].id], "accounts": [ledger[8].id, peer.id]},
            )
    assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    dropped = False
    try:
        with migration_engine.begin() as db:
            guard(db)
            with monkeypatch.context() as patch:
                patch.setattr(matching_migration, "op", Operations(MigrationContext.configure(db)))
                matching_migration.downgrade()
        dropped = True
        with migration_engine.begin() as db:
            guard(db)
            downgraded = functions(db)
            assert set(before_functions) - set(downgraded) == owned
            assert downgraded == {k: v for k, v in before_functions.items() if k not in owned}
            assert index(db) is None and preserved(db) == before_data
    finally:
        if dropped:
            with migration_engine.begin() as db:
                guard(db)
                with monkeypatch.context() as patch:
                    patch.setattr(
                        matching_migration,
                        "op",
                        Operations(MigrationContext.configure(db)),
                    )
                    matching_migration.upgrade()
                if head in {
                    "p221_0049",
                    "p222_0050",
                    "p222_0051",
                    "p231_0052",
                    "p238_0053",
                    "p225_0054",
                    "p225_0055",
                    "p240_0056",
                    "p241_0057",
                    "p241_0058",  # Private enrollment restore hook preserves financial bodies/ACLs.
                    "p225_0059",  # Owner status cardinality helper preserves financial bodies/ACLs.
                    "p248_0060",  # Platform lifecycle preserves financial functions and ACLs.
                    "p235_0062",  # Isolated statistics preserve financial contracts.
                    "p235_0063",
                    "p236_0064",
                    "p249_0065",
                    "p250_0066",
                    "p234_0067",
                    "p232_0068",
                    "p233_0069",  # Admin metadata leaves financial ACLs intact.
                    "p229_0070",  # Quiltt pin metadata preserves financial ACLs.
                }:
                    db.execute(text(current_collectors.RESTORE_TRANSFER_SQL))
                    db.execute(text(current_collectors.RESTORE_ACL_SQL))
    with migration_engine.begin() as db:
        guard(db)
        assert functions(db) == before_functions and preserved(db) == before_data
        assert index(db) == before_index
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await economic.get(
            context, await resolve_scope(context, "unified", None), confirmed.id
        )
        assert current.state == "confirmed" and current.revision == confirmed.revision
    assert all(
        item.economic_excluded for item in (await effects(ledger, selected, debit, credit)).values()
    )
    assert await bank_digest(ledger) == before_bank
