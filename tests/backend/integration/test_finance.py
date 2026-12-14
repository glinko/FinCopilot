import asyncio
import json
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from financial_fixture import admitted_tenant_transaction, tenant_transaction
from fincopilot_api import finance, privacy
from fincopilot_api.database import create_database, session_scope
from fincopilot_api.identity import principal_for_identity
from fincopilot_api.settings import load_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_api.workspaces import WorkspaceCreate, create_workspace
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import (
    AccountInput,
    Allocation,
    BalanceInput,
    ClassificationInput,
    SourceFacts,
)
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker

pytestmark = pytest.mark.integration


@pytest.fixture
async def ledger(migration_engine):
    engine = create_database(load_settings())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    users = []
    for _ in range(2):
        async with session_scope(factory) as session:
            users.append(
                await principal_for_identity(
                    session, load_settings().oidc_issuer, "p007-" + uuid4().hex, None
                )
            )
    a, b = users
    tenant, namespace = uuid4(), uuid4()
    factory.kw["info"] = {"tenant_id": tenant, "namespace_id": namespace}
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.tenants(id,slug,display_name) VALUES (:id,:slug,'Synthetic finance')"
            ),
            {"id": tenant, "slug": "finance-" + tenant.hex},
        )
        for user in users:
            db.execute(
                text(
                    "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES (:tenant,:user,'tenant_user')"
                ),
                {"tenant": tenant, "user": user.id},
            )
        db.execute(
            text(
                "INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES (:id,:tenant,'mock','synthetic','reviewed_fixture')"
            ),
            {"id": namespace, "tenant": tenant},
        )
    spaces = []
    for user, kind in [(a, "personal"), (a, "business"), (a, "business"), (b, "household")]:
        async with tenant_transaction(factory, user) as context:
            spaces.append(
                await create_workspace(context, WorkspaceCreate(name="Synthetic ledger", type=kind))
            )
            if len(spaces) == 1:
                await privacy.grant(
                    context, spaces[-1].id, "financial_data", privacy.POLICY_VERSION
                )
                worker_consent = await privacy.grant(
                    context, spaces[-1].id, "synthetic_demo", privacy.POLICY_VERSION
                )
                factory.kw["info"]["worker_consent_id"] = worker_consent.id
                factory.kw["info"]["worker_consent_revision"] = worker_consent.revision
    personal, business, other, foreign = spaces
    try:
        async with tenant_transaction(factory, a) as context:
            scope = await resolve_scope(context, "unified", None)
            connection = await finance.create_connection(
                context, scope, personal.id, "connection", namespace_id=namespace
            )
            cash = await finance.create_account(
                context,
                scope,
                personal.id,
                connection.id,
                AccountInput("cash", "Synthetic cash", "USD", 2, "checking", "individual", "mixed"),
            )
            card = await finance.create_account(
                context,
                scope,
                personal.id,
                connection.id,
                AccountInput(
                    "card", "Synthetic card", "USD", 2, "credit_card", "individual", "personal"
                ),
            )
        yield factory, a, b, personal, business, other, foreign, connection, cash, card
    finally:
        with migration_engine.begin() as connection:
            params = {"a": a.id, "b": b.id}
            owned = "SELECT id FROM app.workspaces WHERE owner_user_id IN (:a,:b)"
            for table in [
                "transaction_allocations",
                "allocation_sets",
                "classifications",
                "balance_snapshots",
                "transaction_versions",
                "transactions",
                "accounts",
            ]:
                connection.execute(
                    text(f"DELETE FROM app.{table} WHERE source_workspace_id IN ({owned})"), params
                )
            connection.execute(
                text(f"DELETE FROM app.connections WHERE workspace_id IN ({owned})"), params
            )
            for table in ["business_entities", "memberships"]:
                connection.execute(
                    text(f"DELETE FROM app.{table} WHERE workspace_id IN ({owned})"), params
                )
            connection.execute(
                text("DELETE FROM app.workspaces WHERE owner_user_id IN (:a,:b)"), params
            )
            connection.execute(
                text("DELETE FROM app.provider_namespaces WHERE tenant_id=:id"), {"id": tenant}
            )
            connection.execute(
                text("DELETE FROM app.tenant_memberships WHERE tenant_id=:id"), {"id": tenant}
            )
            connection.execute(text("DELETE FROM app.tenants WHERE id=:id"), {"id": tenant})
            connection.execute(text("DELETE FROM app.users WHERE id IN (:a,:b)"), params)
        await engine.dispose()


def facts(amount=-120000, merchant="Synthetic store", currency="USD"):
    return SourceFacts(
        Money(amount, currency, 2), "debit_negative", date(2026, 11, 25), merchant_name=merchant
    )


async def imported(ledger, external="transaction", amount=-120000, expected=0):
    factory, a, _, _, _, _, _, _, cash, _ = ledger
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        return await finance.import_transaction(
            context, scope, cash.id, external, facts(amount), expected
        )


async def test_retries_concurrent_imports_and_external_namespaces(ledger):
    factory, a, _, personal, _, _, _, _, cash, _ = ledger

    async def once():
        # Eight logical writers share the unchanged three-connection pool.
        # Retry only admission before any verified context/business work exists.
        async with admitted_tenant_transaction(factory, a) as context:
            scope = await resolve_scope(context, "unified", None)
            return await finance.import_transaction(context, scope, cash.id, "same", facts())

    # Drain/cancel every sibling before fixture teardown on any real failure.
    async with asyncio.TaskGroup() as group:
        attempts = [group.create_task(once()) for _ in range(8)]
    results = [attempt.result() for attempt in attempts]
    assert len({result.id for result in results}) == 1 and all(
        result.source_revision == 1 for result in results
    )
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        connection = await finance.create_connection(
            context,
            scope,
            personal.id,
            "second-connection",
            namespace_id=factory.kw["info"]["namespace_id"],
        )
        account = await finance.create_account(
            context,
            scope,
            personal.id,
            connection.id,
            AccountInput("cash", "Same external ID", "USD", 2),
        )
        distinct = await finance.import_transaction(context, scope, account.id, "same", facts())
        assert distinct.id != results[0].id and account.id != cash.id
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.transaction_versions WHERE transaction_id=:id"),
                {"id": results[0].id},
            )
        ).scalar_one() == 1


async def test_atomic_exact_allocations_and_invalid_prior_state(ledger):
    factory, a, _, personal, business, *_ = ledger
    transaction = await imported(ledger)
    valid = (
        Allocation(business.id, Money(-90000, "USD", 2), "business"),
        Allocation(personal.id, Money(-30000, "USD", 2), "personal"),
    )
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        result = await finance.finalize_allocations(context, scope, transaction.id, 1, 0, valid)
    for amounts in [(-90000, -40000), (-130000, 10000)]:
        invalid = tuple(
            Allocation(part.workspace_id, Money(amount, "USD", 2), part.purpose)
            for part, amount in zip(valid, amounts)
        )
        with pytest.raises(FinancialValidation):
            async with tenant_transaction(factory, a) as context:
                scope = await resolve_scope(context, "unified", None)
                await finance.finalize_allocations(context, scope, transaction.id, 1, 1, invalid)
    # Bypass Python validation deliberately: database writer still rejects entire set.
    invalid = [valid[0].to_json(), {**valid[1].to_json(), "amount_minor": "-40000"}]
    with pytest.raises(DBAPIError):
        async with tenant_transaction(factory, a) as context:
            await context.session.execute(
                text("SELECT app.finance_finalize(:ws,:id,1,1,CAST(:parts AS jsonb))"),
                {"ws": personal.id, "id": transaction.id, "parts": json.dumps(invalid)},
            )
    async with tenant_transaction(factory, a) as context:
        row = (
            await context.session.execute(
                text(
                    "SELECT active_allocation_set_id,allocation_revision FROM app.transactions WHERE id=:id"
                ),
                {"id": transaction.id},
            )
        ).one()
        assert tuple(row) == (result, 1)
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.allocation_sets WHERE transaction_id=:id"),
                {"id": transaction.id},
            )
        ).scalar_one() == 1


async def test_parallel_finalization_has_one_winner(ledger):
    factory, a, _, personal, business, *_ = ledger
    transaction = await imported(ledger)

    async def finalize(destination):
        try:
            async with tenant_transaction(factory, a) as context:
                scope = await resolve_scope(context, "unified", None)
                await finance.finalize_allocations(
                    context,
                    scope,
                    transaction.id,
                    1,
                    0,
                    (Allocation(destination, Money(-120000, "USD", 2)),),
                )
            return "committed"
        except FinancialConflict:
            return "conflict"

    assert sorted(await asyncio.gather(finalize(personal.id), finalize(business.id))) == [
        "committed",
        "conflict",
    ]


async def test_source_correction_reopens_and_preserves_history(ledger):
    factory, a, _, personal, _, _, _, _, cash, _ = ledger
    transaction = await imported(ledger)
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.finalize_allocations(
            context,
            scope,
            transaction.id,
            1,
            0,
            (Allocation(personal.id, Money(-120000, "USD", 2)),),
        )
    corrected = await imported(ledger, amount=-130000, expected=1)
    assert (
        corrected.id == transaction.id
        and corrected.source_revision == 2
        and corrected.allocation_state == "needs_review"
    )
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        old = (
            (
                await context.session.execute(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id ORDER BY revision"
                    ),
                    {"id": transaction.id},
                )
            )
            .scalars()
            .all()
        )
        assert old == [-120000, -130000]
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.allocation_sets WHERE transaction_id=:id"),
                {"id": transaction.id},
            )
        ).scalar_one() == 1
        assert (
            await context.session.execute(
                text("SELECT active_allocation_set_id FROM app.transactions WHERE id=:id"),
                {"id": transaction.id},
            )
        ).scalar_one() is None
        again = await finance.import_transaction(
            context, scope, cash.id, "transaction", facts(-130000)
        )
        assert again.source_revision == 2
    with pytest.raises(FinancialConflict):
        await imported(ledger)  # An old retry cannot roll the correction back.


async def test_parallel_source_corrections_require_current_revision(ledger):
    transaction = await imported(ledger)

    async def correct(amount):
        try:
            return await imported(ledger, amount=amount, expected=1)
        except FinancialConflict:
            return None

    results = await asyncio.gather(correct(-125000), correct(-130000))
    winners = [result for result in results if result is not None]
    assert len(winners) == 1 and winners[0].id == transaction.id and winners[0].source_revision == 2


async def test_null_revision_cannot_bypass_database_optimistic_lock(ledger):
    factory, a, _, personal, *_ = ledger
    transaction = await imported(ledger)
    parts = [Allocation(personal.id, Money(-120000, "USD", 2)).to_json()]
    with pytest.raises(DBAPIError):
        async with tenant_transaction(factory, a) as context:
            await context.session.execute(
                text("SELECT app.finance_finalize(:workspace,:id,NULL,NULL,CAST(:parts AS jsonb))"),
                {"workspace": personal.id, "id": transaction.id, "parts": json.dumps(parts)},
            )
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        assert (
            await finance.get_transaction(context, scope, transaction.id)
        ).allocation_revision == 0


async def test_classification_provenance_never_rewrites_bank_facts(ledger):
    factory, a, *_ = ledger
    transaction = await imported(ledger)
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        confirmed = await finance.classify(
            context,
            scope,
            transaction.id,
            1,
            0,
            ClassificationInput("business", "equipment", "expense", "candidate"),
        )
        await finance.classify(
            context,
            scope,
            transaction.id,
            1,
            1,
            ClassificationInput("personal", "other"),
            "bank_provider",
            Decimal("0.800000"),
        )
        row = (
            await context.session.execute(
                text(
                    "SELECT effective_classification_id,classification_revision FROM app.transactions WHERE id=:id"
                ),
                {"id": transaction.id},
            )
        ).one()
        assert tuple(row) == (confirmed, 2)
        assert (
            await finance.get_transaction(context, scope, transaction.id)
        ).facts == transaction.facts
        provenance = (
            await context.session.execute(
                text(
                    "SELECT provenance,confidence FROM app.classifications WHERE transaction_id=:id ORDER BY revision"
                ),
                {"id": transaction.id},
            )
        ).all()
        assert provenance[0].confidence is None and provenance[1].confidence == Decimal("0.8")


async def test_destination_and_accountant_never_grant_source_reads(ledger, migration_engine):
    factory, a, b, personal, business, _, foreign, *_ = ledger
    transaction = await imported(ledger)
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.finalize_allocations(
            context,
            scope,
            transaction.id,
            1,
            0,
            (Allocation(business.id, Money(-120000, "USD", 2), "business"),),
        )
        single = await resolve_scope(context, "workspace", [business.id])
        assert await finance.list_transactions(context, single) == []
        with pytest.raises(FinancialAccessDenied):
            await finance.get_transaction(context, single, transaction.id)
    with migration_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO app.memberships(tenant_id,id,workspace_id,user_id,role) VALUES (:tenant,:id,:workspace,:user,'Accountant')"
            ),
            {"tenant": business.tenant_id, "id": uuid4(), "workspace": business.id, "user": b.id},
        )
    async with tenant_transaction(factory, b) as context:
        scope = await resolve_scope(context, "unified", None)
        assert scope.workspace_ids == (foreign.id,)
        assert await finance.list_transactions(context, scope) == []
        with pytest.raises(FinancialAccessDenied):
            await finance.get_transaction(context, scope, transaction.id)
        for table in [
            "connections",
            "accounts",
            "transactions",
            "transaction_versions",
            "allocation_sets",
            "transaction_allocations",
            "classifications",
            "balance_snapshots",
        ]:
            assert (
                await context.session.execute(text(f"SELECT count(*) FROM app.{table}"))
            ).scalar_one() == 0
        assert (
            await context.session.execute(
                text("SELECT sum(amount_minor::numeric) FROM app.transaction_versions")
            )
        ).scalar_one() is None


async def test_unknown_balances_credit_semantics_and_snapshot_identity(ledger):
    factory, a, _, _, _, _, _, _, cash, card = ledger
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        first = await finance.record_balance(
            context, scope, cash.id, "snapshot", BalanceInput(Money(10000, "USD", 2), None)
        )
        assert first == await finance.record_balance(
            context, scope, cash.id, "snapshot", BalanceInput(Money(10000, "USD", 2), None)
        )
        await finance.record_balance(
            context,
            scope,
            card.id,
            "snapshot",
            BalanceInput(
                Money(50000, "USD", 2), None, Money(100000, "USD", 2), Money(50000, "USD", 2)
            ),
        )
        row = (
            await context.session.execute(
                text("SELECT available_minor,observed_at FROM app.balance_snapshots WHERE id=:id"),
                {"id": first},
            )
        ).one()
        assert tuple(row) == (None, None)
        with pytest.raises(FinancialValidation):
            await finance.record_balance(
                context,
                scope,
                card.id,
                "invalid",
                BalanceInput(Money(50000, "USD", 2), Money(50000, "USD", 2)),
            )


async def test_direct_writes_and_helper_execute_are_not_runtime_grants(ledger):
    factory, a, _, personal, *_ = ledger
    transaction = await imported(ledger)
    for sql, params in [
        (
            "UPDATE app.transaction_versions SET amount_minor=0 WHERE transaction_id=:id",
            {"id": transaction.id},
        ),
        ("DELETE FROM app.classifications", {}),
        (
            "SELECT app.finance_lock_transaction(:workspace,:id)",
            {"workspace": personal.id, "id": transaction.id},
        ),
    ]:
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, a) as context:
                await context.session.execute(text(sql), params)
    async with tenant_transaction(factory, a) as context:
        assert tuple(
            (
                await context.session.execute(
                    text(
                        "SELECT current_user,rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                    )
                )
            ).one()
        ) == ("fincopilot_app", False, False)
        for table in [
            "connections",
            "accounts",
            "transactions",
            "transaction_versions",
            "allocation_sets",
            "transaction_allocations",
            "classifications",
            "balance_snapshots",
        ]:
            privileges = (
                await context.session.execute(
                    text(
                        "SELECT has_table_privilege(current_user,:table,'INSERT'),has_table_privilege(current_user,:table,'UPDATE'),has_table_privilege(current_user,:table,'DELETE'),relrowsecurity,relforcerowsecurity FROM pg_class WHERE oid=CAST(:table AS regclass)"
                    ),
                    {"table": "app." + table},
                )
            ).one()
            assert tuple(privileges) == (False, False, False, True, True)


async def test_deferred_database_constraint_rejects_partial_history(ledger, migration_engine):
    _, a, _, personal, *_ = ledger
    transaction = await imported(ledger)
    set_id = uuid4()
    with pytest.raises(DBAPIError):
        with migration_engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO app.allocation_sets(tenant_id,id,transaction_id,source_workspace_id,revision,source_revision,amount_minor,currency,currency_exponent,actor_user_id) VALUES (:tenant,:id,:tx,:workspace,1,1,-120000,'USD',2,:actor)"
                ),
                {
                    "tenant": personal.tenant_id,
                    "id": set_id,
                    "tx": transaction.id,
                    "workspace": personal.id,
                    "actor": a.id,
                },
            )
            connection.execute(
                text(
                    "INSERT INTO app.transaction_allocations(tenant_id,set_id,source_workspace_id,ordinal,workspace_id,amount_minor,currency,currency_exponent,purpose) VALUES (:tenant,:id,:workspace,0,:workspace,-110000,'USD',2,'personal')"
                ),
                {"tenant": personal.tenant_id, "id": set_id, "workspace": personal.id},
            )
            # Error is intentionally deferred until commit, not Python validation.
    with migration_engine.connect() as connection:
        assert (
            connection.execute(
                text("SELECT count(*) FROM app.allocation_sets WHERE id=:id"), {"id": set_id}
            ).scalar_one()
            == 0
        )


async def test_unauthorized_target_and_currency_fail_in_database(ledger):
    factory, a, _, personal, _, _, foreign, *_ = ledger
    transaction = await imported(ledger)
    invalids = [
        Allocation(foreign.id, Money(-120000, "USD", 2)),
        Allocation(personal.id, Money(-120000, "EUR", 2)),
    ]
    for part in invalids:
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, a) as context:
                await context.session.execute(
                    text("SELECT app.finance_finalize(:workspace,:id,1,0,CAST(:parts AS jsonb))"),
                    {
                        "workspace": personal.id,
                        "id": transaction.id,
                        "parts": json.dumps([part.to_json()]),
                    },
                )
    async with tenant_transaction(factory, a) as context:
        row = (
            await context.session.execute(
                text(
                    "SELECT allocation_revision,active_allocation_set_id FROM app.transactions WHERE id=:id"
                ),
                {"id": transaction.id},
            )
        ).one()
        assert tuple(row) == (0, None)


async def test_metadata_only_source_correction_preserves_exact_decision(ledger):
    factory, a, _, personal, _, _, _, _, cash, _ = ledger
    transaction = await imported(ledger)
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        active = await finance.finalize_allocations(
            context,
            scope,
            transaction.id,
            1,
            0,
            (Allocation(personal.id, Money(-120000, "USD", 2)),),
        )
        updated = await finance.import_transaction(
            context,
            scope,
            cash.id,
            "transaction",
            facts(merchant="Corrected synthetic merchant"),
            1,
        )
        assert updated.source_revision == 2 and updated.allocation_state == "finalized"
        assert (
            await context.session.execute(
                text("SELECT active_allocation_set_id FROM app.transactions WHERE id=:id"),
                {"id": transaction.id},
            )
        ).scalar_one() == active


async def test_snapshot_conflict_is_not_a_silent_balance_rewrite(ledger):
    factory, a, _, personal, _, _, _, _, cash, card = ledger
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.record_balance(
            context, scope, cash.id, "one", BalanceInput(Money(100, "USD", 2), None)
        )
    with pytest.raises(FinancialConflict):
        async with tenant_transaction(factory, a) as context:
            scope = await resolve_scope(context, "unified", None)
            await finance.record_balance(
                context, scope, cash.id, "one", BalanceInput(Money(200, "USD", 2), None)
            )
    with pytest.raises(DBAPIError):
        async with tenant_transaction(factory, a) as context:
            await context.session.execute(
                text("SELECT app.finance_balance(:workspace,:account,'bad',CAST(:data AS jsonb))"),
                {
                    "workspace": personal.id,
                    "account": card.id,
                    "data": json.dumps(
                        {
                            "currency": "USD",
                            "currency_exponent": 2,
                            "current_minor": "500",
                            "available_minor": "500",
                            "credit_limit_minor": None,
                            "available_credit_minor": None,
                            "observed_at": None,
                        }
                    ),
                },
            )
