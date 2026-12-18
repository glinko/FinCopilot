"""Actual current SQL/Owner refund and financing evidence, not fixture flags."""

import asyncio
from datetime import date
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from financial_fixture import tenant_transaction
from fincopilot_api import economic_contributions as economic
from fincopilot_api import economic_relationships
from fincopilot_api.migrate import migration_head
from fincopilot_api.migrations.versions import (
    p206_0037_contributions as contribution_migration,
)
from fincopilot_api.migrations.versions import (
    p221_0047_contribution_source as current_source,
)
from fincopilot_api.migrations.versions import (
    p221_0049_analytics_collectors as current_collectors,
)
from fincopilot_api.settings import load_migration_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.money import Money
from index_plan_fixture import plan_property
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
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
                db.scalar(
                    text("SELECT slug FROM app.tenants WHERE id=:tenant"),
                    {"tenant": tenant},
                )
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
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": tenant},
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
    for row, kind in (
        (loan, "financing"),
        (principal, "financing"),
        (interest, "expense"),
    ):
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
        ledger,
        "contribution-november-purchase",
        -10000,
        transaction_date=date(2026, 11, 30),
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


async def test_concurrent_refund_confirmation_cannot_double_consume_a_purchase(
    contribution_ledger,
):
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
        ledger,
        selected,
        purchase,
        refund,
        3000,
        offered.evidence_revision,
        request_id=key,
    )
    assert (
        await propose(
            ledger,
            selected,
            purchase,
            refund,
            3000,
            offered.evidence_revision,
            request_id=key,
        )
    ).id == proposed.id
    with pytest.raises(FinancialConflict):
        await propose(
            ledger,
            selected,
            purchase,
            refund,
            2000,
            offered.evidence_revision,
            request_id=key,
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
        ledger,
        await propose(ledger, selected, purchase, refund, 3000, offered.evidence_revision),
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
    offered = await offers(ledger, selected, refund)
    # A larger credit may be partially matched to this visible debit after an
    # explicit review; the unselected original supplies no candidate or proof.
    assert offered.anchor.id == refund.id
    assert tuple(item.purchase.id for item in offered.items) == (unknown.id,)
    candidate = offered.items[0]
    assert candidate.source_id == unknown.id and candidate.target_id == refund.id
    assert candidate.purchase.account_id == ledger[8].id
    assert candidate.purchase.amount == Money(-800, "USD", 2)
    assert candidate.auto_confirm_eligible is False
    assert candidate.relationship_id is None and candidate.state is None
    assert offered.next_cursor is None
    assert str(purchase.id) not in repr(offered) and str(peer.id) not in repr(offered)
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


async def test_explicit_partial_credit_larger_than_original_retains_unresolved_remainder(
    contribution_ledger,
):
    ledger = contribution_ledger
    purchase = await write(ledger, "contribution-small-original", -3000)
    refund = await write(ledger, "contribution-larger-credit", 3500)
    selected = await selection(ledger)
    offered = next(
        row
        for row in (await offers(ledger, selected, refund)).items
        if row.purchase.id == purchase.id
    )
    confirmed = await review(
        ledger,
        await propose(ledger, selected, purchase, refund, 3000, offered.evidence_revision),
    )
    result = await current(ledger, selected, purchase, refund)
    assert {row.record.posting.id: amounts(row) for row in result.items} == {
        purchase.id: {"expense": -3000},
        refund.id: {"refund": 3000, "unresolved": 500},
    }
    before = await bank_digest(ledger)
    with pytest.raises(FinancialValidation):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await economic_relationships.review(
                context,
                await resolve_scope(context, "unified", None),
                confirmed.id,
                economic_relationships.RelationshipReview(
                    expected_revision=confirmed.revision,
                    evidence_revision=confirmed.current_evidence_revision,
                    state="confirmed",
                    request_id=uuid4(),
                    matched_amount_minor="3001",
                ),
            )
    assert await bank_digest(ledger) == before


async def test_refund_index_private_source_and_owned_ddl_roundtrip_preserve_current_evidence(
    contribution_ledger, migration_engine, monkeypatch
):
    ledger = contribution_ledger
    # 0041 owns only insight DDL; the exact all-function fingerprint below must
    # retain its wrapper/ACL while0037's four functions and index round-trip.
    # 0042 adds staff authority and privacy wrappers, not the0037 owned index or
    # contribution functions. Preserve all unrelated fingerprints below.
    # The empty integration merge owns no functions or data; all fingerprints stay exact.
    # 0043 adds only a plan read function; the exact fingerprint includes it too.
    # 0044 adds a separate bounded read helper; the four original functions/index
    # round-trip unchanged and its own definition/ACL remains in the full fingerprint.
    # 0045 adds metadata triggers and closed helpers, not the owned contribution
    # functions/index. Retain every new function and ACL in the exact fingerprint.
    # 0046 changes only the Owner authority function, preserved by this roundtrip.
    # 0047 replaces only the owned private source primitive; restore its current
    # forward definition after exercising the sealed0037 DDL below.
    # 0050/0051 replace staff agreement/erasure functions only; the exact
    # unrelated-function/ACL fingerprints below include those new definitions.
    # 0054 owns the sync origin wrapper; restore only this test's owned functions.
    # 0055 changes only the unrelated private demo reset leaf.
    # 0056/0057 add brand/enrollment functions and ACLs only in their own namespaces.
    assert migration_head() in {
        "p225_0054",
        "p225_0055",
        "p240_0056",
        "p241_0057",
        "p241_0058",
        "p225_0059",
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
    }, "Review owned DDL scope at a later head"
    purchase = await write(ledger, "contribution-ddl-purchase", -10000)
    refund = await write(ledger, "contribution-ddl-refund", 3000)
    selected = await selection(ledger)
    offered = (await offers(ledger, selected, refund)).items[0]
    confirmed = await review(
        ledger,
        await propose(ledger, selected, purchase, refund, 3000, offered.evidence_revision),
    )
    before_bank = await bank_digest(ledger)
    before_window = await current(ledger, selected, purchase, refund)
    settings = load_migration_settings()
    owned = {
        "app.contribution_source(uuid[],uuid[],uuid,text)",
        "app.contribution_inputs(uuid[],uuid[],uuid[],date,date,text)",
        "app.refund_pair(uuid[],uuid[],uuid,uuid,date,date,text,integer)",
        "app.refund_candidates(uuid[],uuid[],uuid,date,date,text,integer,uuid,integer)",
    }

    def guarded(db):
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
                    "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            ).one()
        ) == ("fincopilot_migrator", False, False, False, False, False)
        assert (
            db.scalar(
                text("SELECT slug FROM app.tenants WHERE id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == "finance-" + ledger[3].tenant_id.hex
        )
        db.execute(text("SELECT pg_advisory_xact_lock(7093003)"))

    def functions(db):
        return {
            name.replace(", ", ","): (body, security, tuple(config or ()), acl, owner)
            for name, body, security, config, acl, owner in db.execute(
                text(
                    "SELECT n.nspname||'.'||p.proname||'('||oidvectortypes(p.proargtypes)||')',"
                    "md5(pg_get_functiondef(p.oid)),p.prosecdef,p.proconfig,p.proacl::text,r.rolname "
                    "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace JOIN pg_roles r ON r.oid=p.proowner "
                    "WHERE n.nspname='app' AND p.prokind IN ('f','p')"
                )
            ).all()
        }

    def state(db):
        result = [db.scalar(text("SELECT version_num FROM app.alembic_version"))]
        for table in (
            "transactions",
            "transaction_versions",
            "economic_relationships",
            "economic_relationship_history",
            "economic_relationship_requests",
        ):
            result.append(
                tuple(
                    db.execute(
                        text(
                            "SELECT count(*),md5(COALESCE(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text)::text,'[]')) "
                            + f"FROM app.{table} x WHERE tenant_id=:tenant"
                        ),
                        {"tenant": ledger[3].tenant_id},
                    ).one()
                )
            )
        return tuple(result)

    def index(db):
        return db.scalar(
            text("SELECT pg_get_indexdef(to_regclass('app.refund_posted_date_amount'))")
        )

    with migration_engine.begin() as db:
        guarded(db)
        before_functions, before_state, before_index = (
            functions(db),
            state(db),
            index(db),
        )
        assert before_state[0] == migration_head() and owned <= set(before_functions)
        before_functions, before_state, before_index = functions(db), state(db), index(db)
        assert before_state[0] in {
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
        } and owned <= set(before_functions)
        assert (
            "(tenant_id, source_workspace_id, currency, currency_exponent, transaction_date, amount_minor, transaction_id, revision)"
            in before_index
        )
        assert "'posted'" in before_index and "amount_minor < 0" in before_index
        for signature in sorted(owned):
            properties = db.execute(
                text(
                    "SELECT p.prosecdef,p.proconfig,r.rolname,has_function_privilege('fincopilot_app',p.oid,'EXECUTE'),"
                    "has_function_privilege('fincopilot_worker',p.oid,'EXECUTE'),EXISTS(SELECT 1 FROM aclexplode(p.proacl) a WHERE a.grantee=0) "
                    "FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner WHERE p.oid=to_regprocedure(:signature)"
                ),
                {"signature": signature},
            ).one()
            assert tuple(properties[:3]) == (
                True,
                ["search_path=pg_catalog, pg_temp"],
                "fincopilot_migrator",
            )
            assert properties[3] is (not signature.startswith("app.contribution_source("))
            assert properties[4] is False and properties[5] is False
        db.execute(text("SET LOCAL enable_seqscan=off"))
        # Actual ordered-index capability only. Production candidates keyset by
        # t.id; this does not assert their default plan/cost on a tiny fixture.
        db.execute(text("SET LOCAL enable_sort=off"))
        db.execute(text("SET LOCAL enable_incremental_sort=off"))
        plan = db.scalar(
            text(
                "EXPLAIN (FORMAT JSON) SELECT transaction_id FROM app.transaction_versions "
                "WHERE tenant_id=:tenant AND source_workspace_id=:workspace AND currency='USD' AND currency_exponent=2 "
                "AND transaction_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-30' AND status='posted' AND amount_minor<0 "
                "ORDER BY transaction_date,amount_minor,transaction_id,revision"
            ),
            {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
        )
        assert "refund_posted_date_amount" in plan_property(plan, "Index Name")
        assert not {"Sort", "Incremental Sort"} & plan_property(plan, "Node Type")
    with pytest.raises(DBAPIError) as denied:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.scalar(
                text(
                    "SELECT app.contribution_source(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:id,'USD')"
                ),
                {
                    "workspaces": [ledger[3].id],
                    "accounts": [ledger[8].id],
                    "id": purchase.id,
                },
            )
    assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    dropped = False
    try:
        with migration_engine.begin() as db:
            guarded(db)
            with monkeypatch.context() as patch:
                patch.setattr(
                    contribution_migration,
                    "op",
                    Operations(MigrationContext.configure(db)),
                )
                contribution_migration.downgrade()
        dropped = True
        with migration_engine.begin() as db:
            guarded(db)
            after = functions(db)
            assert set(before_functions) - set(after) == owned
            assert after == {
                name: value for name, value in before_functions.items() if name not in owned
            }
            assert index(db) is None and state(db) == before_state
    finally:
        if dropped:
            with migration_engine.begin() as db:
                guarded(db)
                with monkeypatch.context() as patch:
                    patch.setattr(
                        contribution_migration,
                        "op",
                        Operations(MigrationContext.configure(db)),
                    )
                    contribution_migration.upgrade()
                with monkeypatch.context() as patch:
                    patch.setattr(current_source, "op", Operations(MigrationContext.configure(db)))
                    current_source.upgrade()
                # Replay the current scoped bodies/ACL only, never the additive
                # history schema. Original all-function/data assertions remain.
                owned_restore = tuple(
                    definition.group(0)
                    for definition in current_collectors.FUNCTION_PATTERN.finditer(
                        current_collectors.CANONICAL_FUNCTION_SQL
                    )
                    if definition[1] in {"contribution_source", "contribution_inputs"}
                )
                # The other two owned functions retain the sealed0037 bodies
                # restored above; only these two were adapted by0049.
                assert len(owned_restore) == 2
                db.execute(text("\n".join(owned_restore)))
                db.execute(text(current_collectors.RESTORE_ACL_SQL))
    with migration_engine.begin() as db:
        guarded(db)
        assert (
            functions(db) == before_functions
            and state(db) == before_state
            and index(db) == before_index
        )
    actual = await current(ledger, selected, purchase, refund)
    assert actual.revision == before_window.revision and actual.items == before_window.items
    assert await bank_digest(ledger) == before_bank
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        restored = await economic_relationships.get(
            context, await resolve_scope(context, "unified", None), confirmed.id
        )
        assert restored.state == "confirmed" and restored.revision == confirmed.revision
