"""Independent P2-04 PostgreSQL oracles; relationships never rewrite source facts."""

import asyncio
from dataclasses import replace
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import attribution, finance
from fincopilot_api import economic_relationships as economic
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import AccountInput, Allocation
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_races import run_fenced_read
from test_attribution import expense, share
from test_attribution import reviewed as reviewed
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent

pytestmark = pytest.mark.integration


@pytest.fixture
async def economic_ledger(ledger, migration_engine):
    try:
        yield ledger
    finally:
        with migration_engine.begin() as db:
            for table in (
                "economic_relationship_requests",
                "economic_relationship_history",
                "economic_relationships",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )


async def proposal(ledger, source, target, amount, *, kind="refund", request_id=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        proof = await economic.snapshot(context, scope, source.id, target.id if target else None)
        draft = economic.RelationshipDraft(
            kind=kind,
            source_id=source.id,
            target_id=target.id if target else None,
            matched_amount_minor=str(amount),
            currency="USD",
            currency_exponent=2,
            evidence_revision=proof.evidence_revision,
        )
        return await economic.propose(context, scope, draft, request_id or uuid4())


async def decision(ledger, row, state="confirmed", *, request_id=None, amount=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        return await economic.review(
            context,
            scope,
            row.id,
            economic.RelationshipReview(
                expected_revision=row.revision,
                evidence_revision=row.current_evidence_revision,
                state=state,
                request_id=request_id or uuid4(),
                matched_amount_minor=str(amount) if amount is not None else None,
            ),
        )


async def current(ledger, identity):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await economic.get(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), identity
        )


async def bank_digest(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return (
            await context.session.execute(
                text(
                    "SELECT t.id,t.source_revision,t.allocation_revision,t.active_allocation_set_id,"
                    "v.revision,v.amount_minor,v.source_amount_minor,v.source_sign,v.currency,"
                    "v.transaction_date,v.status FROM app.transactions t "
                    "JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id "
                    "ORDER BY t.id,v.revision"
                )
            )
        ).all()


async def test_partial_refunds_conserve_purchase_and_each_refund(economic_ledger):
    """F2-016 independent exact oracle: 100-30-20 leaves50, never a second expense."""
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-purchase", -10000)
    refunds = [
        await imported(ledger, name, amount)
        for name, amount in (("economic-refund-three", 3000), ("economic-refund-two", 2000))
    ]
    before = await bank_digest(ledger)
    confirmed = []
    for refund in refunds:
        row = await proposal(ledger, purchase, refund, refund.facts.normalized().amount_minor)
        confirmed.append(await decision(ledger, row))
    assert [row.state for row in confirmed] == ["confirmed", "confirmed"]
    assert sum(int(row.matched_amount_minor) for row in confirmed) == 5000
    assert 10000 - sum(int(row.matched_amount_minor) for row in confirmed) == 5000
    assert await bank_digest(ledger) == before


async def test_refund_endpoint_cannot_be_consumed_twice(economic_ledger):
    ledger = economic_ledger
    first = await imported(ledger, "economic-first-purchase", -10000)
    second = await imported(ledger, "economic-second-purchase", -10000)
    refund = await imported(ledger, "economic-shared-refund", 6000)
    await decision(ledger, await proposal(ledger, first, refund, 6000))
    candidate = await proposal(ledger, second, refund, 1)
    with pytest.raises(FinancialValidation):
        await decision(ledger, candidate)
    assert (await current(ledger, candidate.id)).state != "confirmed"


async def test_parallel_refunds_cannot_overconsume_one_purchase(economic_ledger):
    """Both individually fit; the actual shared database fence must choose one."""
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-parallel-purchase", -10000)
    refunds = [await imported(ledger, "economic-parallel-" + str(i), 6000) for i in range(2)]
    candidates = [await proposal(ledger, purchase, refund, 6000) for refund in refunds]
    release = asyncio.Event()

    async def confirm(row):
        await release.wait()
        try:
            return (await decision(ledger, row)).state
        except FinancialValidation:
            return "overmatched"

    tasks = [asyncio.create_task(confirm(row)) for row in candidates]
    release.set()
    assert sorted(await asyncio.gather(*tasks)) == ["confirmed", "overmatched"]
    rows = [await current(ledger, row.id) for row in candidates]
    assert sum(int(row.matched_amount_minor) for row in rows if row.state == "confirmed") == 6000


async def test_rejection_survives_reproposal_and_auto_attempt(economic_ledger):
    """REL-01: equal dates/merchant/amount never manufacture a verified source link."""
    ledger = economic_ledger
    debit = await imported(ledger, "economic-heuristic-debit", -10000)
    credit = await imported(ledger, "economic-heuristic-credit", 10000)
    before = await bank_digest(ledger)
    row = await proposal(ledger, debit, credit, 10000, kind="internal_transfer")
    rejected = await decision(ledger, row, "rejected")
    repeated = await proposal(ledger, debit, credit, 10000, kind="internal_transfer")
    assert repeated.id == rejected.id and repeated.state == "rejected"
    assert repeated.revision == rejected.revision
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        result = await economic.auto_confirm(
            context,
            await resolve_scope(context, "unified", None),
            repeated.id,
            repeated.revision,
            repeated.current_evidence_revision,
            uuid4(),
        )
        assert result.state != "confirmed"
        assert result.auto_confirm_eligible is False
        assert result.auto_confirm_reason == "no_verified_source_link"
    assert (await current(ledger, row.id)).state == "rejected"
    assert await bank_digest(ledger) == before


async def test_relationship_request_replay_is_current_and_collision_is_denied(economic_ledger):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-idempotent-purchase", -10000)
    refund = await imported(ledger, "economic-idempotent-refund", 3000)
    key = uuid4()
    row = await proposal(ledger, purchase, refund, 3000, request_id=key)
    assert (await proposal(ledger, purchase, refund, 3000, request_id=key)).id == row.id
    with pytest.raises(FinancialConflict):
        await proposal(ledger, purchase, refund, 2000, request_id=key)
    review_key = uuid4()
    confirmed = await decision(ledger, row, request_id=review_key)
    repeated = await decision(ledger, row, request_id=review_key)
    assert repeated.id == confirmed.id and repeated.revision == confirmed.revision
    with pytest.raises(FinancialConflict):
        await decision(ledger, row, "rejected")


async def test_source_revision_invalidates_link_without_rewriting_allocations(economic_ledger):
    """F2-019/020: economic metadata cannot mutate exact mixed-use allocations."""
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-corrected-purchase", -10000)
    refund = await imported(ledger, "economic-corrected-refund", 3000)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.finalize_allocations(
            context,
            await resolve_scope(context, "unified", None),
            purchase.id,
            1,
            0,
            (
                Allocation(ledger[3].id, Money(-4000, "USD", 2), "personal"),
                Allocation(ledger[4].id, Money(-6000, "USD", 2), "business"),
            ),
        )
    before = await bank_digest(ledger)
    row = await proposal(ledger, purchase, refund, 3000)
    review_key = uuid4()
    confirmed = await decision(ledger, row, request_id=review_key)
    assert await bank_digest(ledger) == before
    corrected = await imported(ledger, "economic-corrected-purchase", -9000, expected=1)
    assert corrected.id == purchase.id and corrected.source_revision == 2
    invalid = await current(ledger, row.id)
    assert invalid.state != "confirmed"
    assert invalid.revision > confirmed.revision
    replayed = await decision(ledger, row, request_id=review_key)
    assert replayed.state == invalid.state and replayed.revision == invalid.revision
    with pytest.raises(FinancialConflict):
        await decision(ledger, confirmed)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        history = await economic.history(
            context, await resolve_scope(context, "unified", None), row.id
        )
        assert len(history.items) >= 3
        amounts = (
            (
                await context.session.execute(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id ORDER BY revision"
                    ),
                    {"id": purchase.id},
                )
            )
            .scalars()
            .all()
        )
        assert amounts == [-10000, -9000]
        allocations = (
            (
                await context.session.execute(
                    text(
                        "SELECT p.amount_minor FROM app.transaction_allocations p JOIN app.allocation_sets s "
                        "ON s.id=p.set_id AND s.tenant_id=p.tenant_id WHERE s.transaction_id=:id ORDER BY p.amount_minor"
                    ),
                    {"id": purchase.id},
                )
            )
            .scalars()
            .all()
        )
        assert allocations == [-6000, -4000] and sum(allocations) == -10000


async def test_pending_source_cannot_be_manually_confirmed(economic_ledger):
    ledger = economic_ledger
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        pending = await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            "economic-pending",
            replace(facts(-10000), status="pending"),
        )
    refund = await imported(ledger, "economic-pending-refund", 3000)
    row = await proposal(ledger, pending, refund, 3000)
    with pytest.raises(FinancialValidation):
        await decision(ledger, row)
    assert (await current(ledger, row.id)).state != "confirmed"


async def test_saved_relationship_and_evidence_do_not_survive_consent_revocation(economic_ledger):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-revoked-purchase", -10000)
    refund = await imported(ledger, "economic-revoked-refund", 3000)
    row = await proposal(ledger, purchase, refund, 3000)
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    for operation in ("get", "snapshot", "list", "history", "review"):
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                scope = await resolve_scope(context, "workspace", [ledger[3].id])
                if operation == "get":
                    await economic.get(context, scope, row.id)
                elif operation == "snapshot":
                    await economic.snapshot(context, scope, purchase.id, refund.id)
                elif operation == "list":
                    await economic.list_relationships(context, scope)
                elif operation == "history":
                    await economic.history(context, scope, row.id)
                else:
                    await economic.review(
                        context,
                        scope,
                        row.id,
                        economic.RelationshipReview(
                            expected_revision=row.revision,
                            evidence_revision=row.evidence_revision,
                            state="confirmed",
                            request_id=uuid4(),
                        ),
                    )


@pytest.mark.parametrize(
    "source_amount,target_amount,kind,target_currency",
    [
        pytest.param(10000, 3000, "refund", "USD", id="refund-needs-negative-purchase"),
        pytest.param(-10000, -3000, "refund", "USD", id="refund-needs-positive-credit"),
        pytest.param(-10000, 3000, "refund", "EUR", id="no-implicit-fx"),
        pytest.param(-10000, 6000, "internal_transfer", "USD", id="transfer-needs-full-pair"),
    ],
)
async def test_incompatible_source_pair_cannot_be_confirmed(
    economic_ledger, source_amount, target_amount, kind, target_currency
):
    ledger = economic_ledger
    source = await imported(ledger, "economic-incompatible-source", source_amount)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        target_account = ledger[9]
        if target_currency == "EUR":
            target_account = await finance.create_account(
                context,
                scope,
                ledger[3].id,
                ledger[7].id,
                AccountInput("economic-euro", "Synthetic EUR target", "EUR", 2),
            )
        target = await finance.import_transaction(
            context,
            scope,
            target_account.id,
            "economic-incompatible-target",
            facts(target_amount, currency=target_currency),
        )
    before = await bank_digest(ledger)
    with pytest.raises(FinancialValidation):
        row = await proposal(
            ledger, source, target, min(abs(source_amount), abs(target_amount)), kind=kind
        )
        await decision(ledger, row)
    assert await bank_digest(ledger) == before


async def test_business_projection_does_not_grant_economic_source_access(economic_ledger, reviewed):
    ledger = economic_ledger
    await expense(ledger, reviewed)
    grant = await share(ledger, reviewed)
    refund = await imported(ledger, "economic-recipient-refund", 3000)
    row = await proposal(ledger, reviewed, refund, 3000)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        projection = await attribution.projection(context, grant)
        assert projection["business_id"] == str(ledger[4].id)
        scope = await resolve_scope(context, "unified", None)
    for operation in ("get", "snapshot", "history"):
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(ledger[0], ledger[2]) as context:
                if operation == "get":
                    await economic.get(context, scope, row.id)
                elif operation == "snapshot":
                    await economic.snapshot(context, scope, reviewed.id, refund.id)
                else:
                    await economic.history(context, scope, row.id)


async def test_relationship_and_history_keysets_preserve_every_current_receipt(economic_ledger):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-page-purchase", -10000)
    candidates = []
    for i in range(3):
        refund = await imported(ledger, "economic-page-refund-" + str(i), 1000)
        candidates.append(await proposal(ledger, purchase, refund, 1000))
    row = await decision(ledger, candidates[0], "rejected")
    row = await decision(ledger, row)
    row = await decision(ledger, row, "rejected")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        first = await economic.list_relationships(context, scope, limit=2)
        assert first.coverage == "bounded_local_window"
        assert len(first.items) == 2 and first.next_cursor is not None
        second = await economic.list_relationships(
            context, scope, limit=2, cursor=first.next_cursor
        )
        seen = [item.id for item in first.items + second.items]
        assert len(seen) == len(set(seen)) == 3
        assert set(seen) == {item.id for item in candidates}
        assert second.next_cursor is None
        full = await economic.history(context, scope, row.id)
        first_history = await economic.history(context, scope, row.id, limit=2)
        assert len(first_history.items) == 2 and first_history.next_revision is not None
        second_history = await economic.history(
            context, scope, row.id, limit=25, after_revision=first_history.next_revision
        )
        joined = first_history.items + second_history.items
        assert joined == full.items
        assert len({item["revision"] for item in joined}) == len(joined)
        assert {item["state"] for item in joined} >= {"candidate", "confirmed", "rejected"}


async def test_economic_private_tables_and_internal_proof_functions_are_not_app_grants(
    economic_ledger,
):
    ledger = economic_ledger
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        for signature in (
            "app.economic_current(uuid)",
            "app.economic_value(uuid[],uuid)",
            "app.economic_invalidate(uuid,text)",
            "app.economic_record(uuid,uuid,text)",
        ):
            assert (
                await context.session.scalar(
                    text("SELECT has_function_privilege(current_user,:signature,'EXECUTE')"),
                    {"signature": signature},
                )
                is False
            )
        for signature in (
            "app.economic_snapshot(uuid[],uuid,uuid)",
            "app.economic_propose(uuid[],jsonb,uuid)",
            "app.economic_review(uuid[],uuid,jsonb)",
            "app.economic_auto_review(uuid[],uuid,integer,text,uuid)",
        ):
            row = (
                await context.session.execute(
                    text(
                        "SELECT p.prosecdef,p.proconfig,r.rolname,"
                        "EXISTS(SELECT 1 FROM aclexplode(p.proacl) acl WHERE acl.grantee=0) "
                        "FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner WHERE p.oid=to_regprocedure(:signature)"
                    ),
                    {"signature": signature},
                )
            ).one()
            assert row[0] is True and row[2] == "fincopilot_migrator" and row[3] is False
            assert row[1] == ["search_path=pg_catalog, pg_temp"]
    for table in (
        "economic_relationships",
        "economic_relationship_history",
        "economic_relationship_requests",
    ):
        with pytest.raises(DBAPIError) as denied:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(f"DELETE FROM app.{table} WHERE false"))
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"


async def test_waiting_relationship_getter_returns_committed_review_not_stale_confirmed_header(
    economic_ledger, migration_engine
):
    ledger = economic_ledger
    purchase = await imported(ledger, "economic-header-race-purchase", -10000)
    refund = await imported(ledger, "economic-header-race-refund", 3000)
    confirmed = await decision(ledger, await proposal(ledger, purchase, refund, 3000))
    assert confirmed.state == "confirmed"

    async def writer(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "workspace", [ledger[3].id])
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["written"] = await economic.review(
                context,
                scope,
                confirmed.id,
                economic.RelationshipReview(
                    expected_revision=confirmed.revision,
                    evidence_revision=confirmed.current_evidence_revision,
                    state="rejected",
                    request_id=uuid4(),
                ),
            )
            assert captured["written"].state == "rejected"
            entered.set()
            await release.wait()

    async def getter(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "workspace", [ledger[3].id])
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            captured["delivered"] = await economic.get(context, scope, confirmed.id)

    # The existing helper observes actual database blocking before releasing
    # the writer; the held/blocked sessions are not timing-only simulations.
    captured = await run_fenced_read(writer, getter, migration_engine)
    delivered, written = captured["delivered"], captured["written"]
    assert delivered.state == written.state == "rejected"
    assert delivered.revision == written.revision > confirmed.revision
    assert (await current(ledger, confirmed.id)).state == "rejected"
