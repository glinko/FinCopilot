"""Actual restricted DB attribution, scoped disclosures and revocation races."""

import asyncio
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import attribution, finance, privacy, taxonomy
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import AccountInput, Allocation, ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_initial_sync import second_tenant as second_tenant

pytestmark = pytest.mark.integration


@pytest.fixture
async def reviewed(ledger, migration_engine):
    tx = await imported(ledger)
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.memberships(id,tenant_id,workspace_id,user_id,role) VALUES(:id,:tenant,:business,:user,'Accountant')"
            ),
            {
                "id": uuid4(),
                "tenant": ledger[3].tenant_id,
                "business": ledger[4].id,
                "user": ledger[2].id,
            },
        )
    try:
        yield tx
    finally:
        with migration_engine.begin() as db:
            for table in [
                "projection_revocations",
                "business_projections",
                "transfer_reviews",
                "purpose_reviews",
                "attribution_source_versions",
                "category_decisions",
            ]:
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )


def parts(ledger):
    return (
        Allocation(ledger[4].id, Money(-84000, "USD", 2), "business"),
        Allocation(ledger[3].id, Money(-36000, "USD", 2), "personal"),
    )


async def get(ledger, tx):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await attribution.snapshot(context, tx.id)


async def decide(
    ledger, tx, purpose="personal", state="confirmed", split=None, key=None, snapshot=None
):
    row = snapshot or await get(ledger, tx)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await attribution.review(
            context,
            tx.id,
            row["input_token"],
            row["review_revision"],
            purpose,
            state,
            key or uuid4(),
            split,
        )


async def expense(ledger, tx):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            tx.id,
            1,
            0,
            ClassificationInput("unknown", None, "expense", "not_reviewed"),
        )
    await decide(ledger, tx, "mixed", split=parts(ledger))


async def share(ledger, tx, key=None):
    row = await get(ledger, tx)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await attribution.grant(
            context, tx.id, row["input_token"], ledger[4].id, ledger[2].id, key or uuid4()
        )


async def visible(ledger, identity):
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        return await attribution.projection(context, identity)


async def test_atomic_mixed_review_preserves_bank_category_economic_and_tax(
    reviewed, ledger, monkeypatch
):
    from fincopilot_api.providers.quiltt import QuilttClient

    def forbidden(*args, **kwargs):
        raise AssertionError("Attribution must use local records")

    monkeypatch.setattr(QuilttClient, "__init__", forbidden)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            reviewed.id,
            1,
            0,
            ClassificationInput("unknown", None, "expense", "not_reviewed"),
        )
        await taxonomy.confirm(context, reviewed.id, 1, 1, 0, "expenses.equipment", uuid4())
    await decide(ledger, reviewed, "mixed", split=parts(ledger))
    row = await get(ledger, reviewed)
    assert (
        row["classification_revision"] == 1
        and row["allocation_revision"] == 1
        and row["amount_minor"] == "-120000"
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        view = await attribution.assessment(context, reviewed.id)
        assert view.purpose == "mixed" and view.confirmed and not view.needs_review
        category = await taxonomy.effective(context, reviewed.id)
        assert category.category_code == "expenses.equipment" and category.confirmed
        values = (
            await context.session.execute(
                text(
                    "SELECT purpose,economic_type,tax_review_status,source_revision FROM app.classifications WHERE transaction_id=:id"
                ),
                {"id": reviewed.id},
            )
        ).one()
        assert values == ("unknown", "expense", "not_reviewed", 1)
        amounts = (
            (
                await context.session.execute(
                    text(
                        "SELECT amount_minor::text FROM app.transaction_allocations WHERE set_id=:id ORDER BY ordinal"
                    ),
                    {"id": UUID(row["allocation_set_id"])},
                )
            )
            .scalars()
            .all()
        )
        assert amounts == ["-84000", "-36000"]


async def test_invalid_split_and_target_leave_previous_valid_state(reviewed, ledger):
    await decide(ledger, reviewed, "mixed", split=parts(ledger))
    before = await get(ledger, reviewed)
    for invalid in [
        (
            Allocation(ledger[4].id, Money(-90000, "USD", 2), "business"),
            Allocation(ledger[3].id, Money(-40000, "USD", 2), "personal"),
        ),
        (Allocation(ledger[3].id, Money(-120000, "USD", 2), "business"),),
    ]:
        with pytest.raises(FinancialValidation):
            await decide(ledger, reviewed, "business", split=invalid)
        assert await get(ledger, reviewed) == before


async def test_same_key_replay_and_competing_reviews(reviewed, ledger):
    row = await get(ledger, reviewed)
    key = uuid4()
    first, second = await asyncio.gather(
        decide(ledger, reviewed, key=key, snapshot=row),
        decide(ledger, reviewed, key=key, snapshot=row),
    )
    assert first == second
    row = await get(ledger, reviewed)
    results = await asyncio.gather(
        decide(ledger, reviewed, snapshot=row),
        decide(ledger, reviewed, state="rejected", snapshot=row),
        return_exceptions=True,
    )
    assert sum(isinstance(r, UUID) for r in results) == 1
    assert sum(isinstance(r, FinancialConflict) for r in results) == 1


async def test_manual_conflict_rejection_and_source_change_keep_history(reviewed, ledger):
    await decide(ledger, reviewed)
    await decide(ledger, reviewed, "business", "rejected")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (await attribution.assessment(context, reviewed.id)).purpose == "personal"
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            reviewed.id,
            1,
            0,
            ClassificationInput("business", None, "expense", "candidate"),
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        view = await attribution.assessment(context, reviewed.id)
        assert view.needs_review and "manual_conflict" in view.reasons
    await decide(ledger, reviewed, "mixed", split=parts(ledger))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.import_transaction(
            context, scope, ledger[8].id, "transaction", facts(-120100), 1
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        view = await attribution.assessment(context, reviewed.id)
        assert view.needs_review and not view.confirmed
        history = await attribution.history(context, reviewed.id)
        assert len(history) == 3 and history[-1]["purpose"] == "personal"
    stale = {**(await get(ledger, reviewed)), "input_token": "stale"}
    with pytest.raises(FinancialConflict):
        await decide(ledger, reviewed, snapshot=stale)


async def test_membership_alone_never_grants_source_or_business_projection(reviewed, ledger):
    await expense(ledger, reviewed)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        assert await attribution.projections(context, ledger[4].id) == []
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.transactions WHERE id=:id"), {"id": reviewed.id}
            )
        ).scalar_one() == 0
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await finance.get_transaction(
                context, await resolve_scope(context, "unified", None), reviewed.id
            )


async def test_owner_review_queue_is_local_qualified_and_clears_only_current_feedback(
    reviewed, ledger, monkeypatch
):
    from fincopilot_api.providers.quiltt import QuilttClient

    def forbidden(*args, **kwargs):
        raise AssertionError("Review queue must not contact provider")

    monkeypatch.setattr(QuilttClient, "__init__", forbidden)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        window = await attribution.review_queue(context, (ledger[3].id,))
        assert not window.incomplete and [r.transaction_id for r in window.items] == [reviewed.id]
    await decide(ledger, reviewed)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (await attribution.review_queue(context, (ledger[3].id,))).items == ()
        await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            "transaction",
            facts(-120100),
            1,
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (
            (await attribution.review_queue(context, (ledger[3].id,)))
            .items[0]
            .assessment.needs_review
        )


async def test_projection_is_exact_allowlist_and_scoped_business_part_only(reviewed, ledger):
    await expense(ledger, reviewed)
    key = uuid4()
    identity = await share(ledger, reviewed, key)
    assert await share(ledger, reviewed, key) == identity
    value = await visible(ledger, identity)
    assert set(value) == {
        "id",
        "business_id",
        "amount_minor",
        "currency",
        "currency_exponent",
        "date",
        "merchant",
        "purpose",
    }
    assert (
        value["amount_minor"] == "-84000"
        and value["purpose"] == "business"
        and value["business_id"] == str(ledger[4].id)
    )
    assert value["currency"] == "USD" and value["date"] == "2026-11-25"
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        assert await attribution.projections(context, ledger[4].id) == [value]
        assert (
            await context.session.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=:id"), {"id": reviewed.id}
            )
        ) == 0
        assert (
            await context.session.scalar(
                text("SELECT count(*) FROM app.accounts WHERE id=:id"), {"id": ledger[8].id}
            )
        ) == 0
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await finance.get_transaction(
                context, await resolve_scope(context, "unified", None), reviewed.id
            )


async def test_grant_requires_independent_current_expense_and_purpose_confirmation(
    reviewed, ledger
):
    with pytest.raises(FinancialValidation):
        await share(ledger, reviewed)
    await decide(ledger, reviewed, "mixed", split=parts(ledger))
    with pytest.raises(FinancialValidation):
        await share(ledger, reviewed)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            reviewed.id,
            1,
            0,
            ClassificationInput("unknown", None, "expense", "not_reviewed"),
        )
    with pytest.raises(FinancialValidation):
        await share(ledger, reviewed)
    await decide(ledger, reviewed, "mixed")
    assert (await visible(ledger, await share(ledger, reviewed)))["amount_minor"] == "-84000"


@pytest.mark.parametrize(
    "change", ["source", "allocation", "purpose", "consent", "membership", "tenant_member"]
)
async def test_changed_rights_or_inputs_cannot_revive_old_projection(
    reviewed, ledger, migration_engine, change
):
    await expense(ledger, reviewed)
    identity = await share(ledger, reviewed)
    assert (await visible(ledger, identity))["amount_minor"] == "-84000"
    if change in {"source", "allocation", "purpose", "consent"}:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "unified", None)
            if change == "source":
                await finance.import_transaction(
                    context, scope, ledger[8].id, "transaction", facts(-120100), 1
                )
            elif change == "allocation":
                await finance.finalize_allocations(context, scope, reviewed.id, 1, 1, parts(ledger))
            elif change == "purpose":
                row = await attribution.snapshot(context, reviewed.id)
                await attribution.review(
                    context,
                    reviewed.id,
                    row["input_token"],
                    row["review_revision"],
                    "mixed",
                    "confirmed",
                    uuid4(),
                )
            else:
                consent = (
                    await context.session.execute(
                        text(
                            "SELECT id FROM app.consents WHERE workspace_id=:id AND purpose='financial_data' AND revoked_at IS NULL"
                        ),
                        {"id": ledger[3].id},
                    )
                ).scalar_one()
                await privacy.revoke(context, consent)
        if change == "consent":
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    else:
        with migration_engine.begin() as db:
            if change == "membership":
                for role in ["Viewer", "Accountant"]:
                    db.execute(
                        text(
                            "UPDATE app.memberships SET role=CAST(:role AS app.workspace_role) WHERE tenant_id=:tenant AND workspace_id=:business AND user_id=:user"
                        ),
                        {
                            "role": role,
                            "tenant": ledger[3].tenant_id,
                            "business": ledger[4].id,
                            "user": ledger[2].id,
                        },
                    )
            else:
                db.execute(
                    text(
                        "UPDATE app.tenant_memberships SET version=version+1 WHERE tenant_id=:tenant AND user_id=:user"
                    ),
                    {"tenant": ledger[3].tenant_id, "user": ledger[2].id},
                )
    with pytest.raises(DBAPIError) as error:
        await visible(ledger, identity)
    assert error.value.orig.sqlstate == "42501"
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        assert await attribution.projections(context, ledger[4].id) == []


async def test_explicit_revocation_serializes_with_read_and_leaves_bank_access(reviewed, ledger):
    await expense(ledger, reviewed)
    identity = await share(ledger, reviewed)
    entered, release = asyncio.Event(), asyncio.Event()

    async def reader():
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await attribution.projection(context, identity)
            entered.set()
            await release.wait()

    async def revoke():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await attribution.revoke(context, identity)

    reading = asyncio.create_task(reader())
    await asyncio.wait_for(entered.wait(), 5)
    revoking = asyncio.create_task(revoke())
    try:
        await asyncio.sleep(0.05)
        assert not revoking.done()
    finally:
        release.set()
        await asyncio.gather(reading, revoking)
    with pytest.raises(DBAPIError):
        await visible(ledger, identity)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.revoke(context, identity)
        assert (
            await finance.get_transaction(
                context, await resolve_scope(context, "unified", None), reviewed.id
            )
        ).facts == reviewed.facts


@pytest.mark.parametrize(
    "operation", ["snapshot", "history", "review", "grant", "context", "queue"]
)
async def test_other_owner_cross_tenant_and_revoked_source_denials(
    reviewed, ledger, second_tenant, operation
):
    row = await get(ledger, reviewed)

    async def run(factory, user):
        async with tenant_transaction(factory, user) as context:
            if operation == "snapshot":
                await attribution.snapshot(context, reviewed.id)
            elif operation == "history":
                await attribution.history(context, reviewed.id)
            elif operation == "review":
                await attribution.review(
                    context, reviewed.id, row["input_token"], 0, "personal", "confirmed", uuid4()
                )
            elif operation == "grant":
                await attribution.grant(
                    context, reviewed.id, row["input_token"], ledger[4].id, ledger[2].id, uuid4()
                )
            elif operation == "queue":
                await attribution.review_queue(context, (ledger[3].id,))
            else:
                await attribution.candidates(context, (ledger[3].id,))

    for factory, user in [(ledger[0], ledger[2]), (second_tenant[0], ledger[1])]:
        with pytest.raises((DBAPIError, FinancialAccessDenied)):
            await run(factory, user)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = (
            await context.session.execute(
                text(
                    "SELECT id FROM app.consents WHERE workspace_id=:id AND purpose='financial_data' AND revoked_at IS NULL"
                ),
                {"id": ledger[3].id},
            )
        ).scalar_one()
        await privacy.revoke(context, consent)
    with pytest.raises((DBAPIError, FinancialAccessDenied)):
        await run(ledger[0], ledger[1])


async def test_private_tables_helpers_and_foreign_projection_deny(reviewed, ledger, second_tenant):
    await expense(ledger, reviewed)
    identity = await share(ledger, reviewed)
    for table in [
        "purpose_reviews",
        "transfer_reviews",
        "business_projections",
        "projection_revocations",
        "attribution_source_versions",
    ]:
        for command in ["SELECT * FROM", "DELETE FROM"]:
            with pytest.raises(DBAPIError) as error:
                async with tenant_transaction(ledger[0], ledger[2]) as context:
                    await context.session.execute(text(f"{command} app.{table}"))
            assert error.value.orig.sqlstate == "42501"
    for function in ["attribution_raw", "business_projection_value"]:
        with pytest.raises(DBAPIError):
            async with tenant_transaction(ledger[0], ledger[2]) as context:
                await context.session.scalar(text(f"SELECT app.{function}(:id)"), {"id": identity})
    for actor, factory, target in [
        (ledger[1], ledger[0], identity),
        (ledger[1], second_tenant[0], identity),
        (ledger[2], ledger[0], uuid4()),
    ]:
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, actor) as context:
                await attribution.projection(context, target)


async def test_source_change_racing_grant_never_publishes_stale_projection(reviewed, ledger):
    await expense(ledger, reviewed)
    row = await get(ledger, reviewed)

    async def change():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            return await finance.import_transaction(
                context,
                await resolve_scope(context, "unified", None),
                ledger[8].id,
                "transaction",
                facts(-120100),
                1,
            )

    async def grant():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            return await attribution.grant(
                context, reviewed.id, row["input_token"], ledger[4].id, ledger[2].id, uuid4()
            )

    a, b = await asyncio.gather(change(), grant(), return_exceptions=True)
    assert not isinstance(a, Exception)
    if isinstance(b, UUID):
        with pytest.raises(DBAPIError):
            await visible(ledger, b)
    else:
        assert isinstance(b, FinancialConflict)


async def test_transfer_candidates_never_merge_or_reclassify_and_keep_stale_history(
    reviewed, ledger
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        other = await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[9].id,
            "counterparty",
            facts(120000),
        )
        window = await attribution.candidates(context, (ledger[3].id,))
        assert not window.incomplete and len(window.candidates) == 1
    candidate = window.candidates[0]
    key = uuid4()
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        receipt = await attribution.review_transfer(context, candidate, "confirmed", key)
        assert await attribution.review_transfer(context, candidate, "confirmed", key) == receipt
        rows = await finance.list_transactions(
            context, await resolve_scope(context, "unified", None), 100
        )
        assert len(rows) == 2 and all(t.classification_revision == 0 for t in rows)
        assert (await attribution.candidates(context, (ledger[3].id,))).candidates[
            0
        ].state == "confirmed"
        await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[9].id,
            "counterparty",
            facts(120100),
            1,
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        changed = (await attribution.candidates(context, (ledger[3].id,))).candidates[0]
        assert changed.state == "needs_review" and not changed.eligible
        assert (await attribution.candidates(context, (ledger[3].id,), 1)).incomplete
    with pytest.raises(FinancialValidation):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await attribution.review_transfer(context, changed, "confirmed", uuid4())
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.review_transfer(context, changed, "rejected", uuid4())
    assert (await get(ledger, other))["classification_revision"] == 0


async def test_one_sided_explicit_transfer_has_no_fabricated_partner(reviewed, ledger):
    await decide(ledger, reviewed, "transfer")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        window = await attribution.candidates(context, (ledger[3].id,))
        assert len(window.candidates) == 1 and window.candidates[0].right is None
        await attribution.review_transfer(context, window.candidates[0], "rejected", uuid4())


async def test_version_anchor_preserves_exact_source_workspace_and_revision(
    reviewed, ledger, migration_engine
):
    for workspace, revision in [(ledger[4].id, 1), (ledger[3].id, 99)]:
        with pytest.raises(DBAPIError) as error:
            with migration_engine.begin() as db:
                db.execute(
                    text(
                        "INSERT INTO app.attribution_source_versions VALUES(:tenant,:ws,:tx,:revision)"
                    ),
                    {
                        "tenant": ledger[3].tenant_id,
                        "ws": workspace,
                        "tx": reviewed.id,
                        "revision": revision,
                    },
                )
        assert error.value.orig.sqlstate == "23503"


async def test_business_purchase_on_personal_card_preserves_ownership_and_partial_disclosure(
    reviewed, ledger
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        tx = await finance.import_transaction(
            context, scope, ledger[9].id, "personal-card-laptop", facts()
        )
        await finance.classify(
            context,
            scope,
            tx.id,
            1,
            0,
            ClassificationInput("unknown", None, "expense", "not_reviewed"),
        )
    await decide(ledger, tx, "mixed", split=parts(ledger))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        view = await attribution.assessment(context, tx.id)
        assert view.confirmed and "business_on_personal" in view.reasons
        account = await finance.get_account(
            context, await resolve_scope(context, "unified", None), ledger[9].id
        )
        assert account.details.ownership == "individual" and account.details.usage == "personal"
        assert (
            await finance.get_transaction(
                context, await resolve_scope(context, "unified", None), tx.id
            )
        ).facts == tx.facts
    assert (await visible(ledger, await share(ledger, tx)))["amount_minor"] == "-84000"


async def test_personal_purchase_on_business_card_stays_private_after_review(reviewed, ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[4].id, "financial_data", privacy.POLICY_VERSION)
        scope = await resolve_scope(context, "unified", None)
        connection = await finance.create_connection(
            context,
            scope,
            ledger[4].id,
            "business-source",
            namespace_id=ledger[0].kw["info"]["namespace_id"],
        )
        card = await finance.create_account(
            context,
            scope,
            ledger[4].id,
            connection.id,
            AccountInput(
                "business-card",
                "Synthetic business card",
                "USD",
                2,
                "credit_card",
                "business",
                "business",
            ),
        )
        tx = await finance.import_transaction(
            context, scope, card.id, "personal-groceries", facts(-15000)
        )
    await decide(ledger, tx, "personal")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        view = await attribution.assessment(context, tx.id)
        assert view.confirmed and "personal_on_business" in view.reasons
        account = await finance.get_account(
            context, await resolve_scope(context, "unified", None), card.id
        )
        assert account.details.ownership == "business" and account.details.usage == "business"
    with pytest.raises(FinancialValidation):
        await share(ledger, tx)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        assert await attribution.projections(context, ledger[4].id) == []
        assert (
            await context.session.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=:id"), {"id": tx.id}
            )
            == 0
        )
