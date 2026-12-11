"""Actual scoped PostgreSQL reconciliation of fictional observed bank records."""

import asyncio
import json
import os
import threading
from contextlib import aclosing, asynccontextmanager
from dataclasses import replace
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import connection_lifecycle, finance, privacy, reconciliation
from fincopilot_api.initial_sync import BankPage
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.settings import load_migration_settings, load_settings
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import Allocation, ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_races import wait_for_database_fence
from test_initial_sync import clear_sync_metadata, execute_page, record, start
from test_initial_sync import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import second_tenant as second_tenant
from test_initial_sync import service as service
from test_initial_sync import source as source
from test_initial_sync import sync_source as sync_source

pytestmark = pytest.mark.integration


def cleanup(engine, tenant):
    with engine.begin() as db:
        for table in (
            "reconciliation_decisions",
            "reconciliation_transaction_links",
            "reconciliation_source_choices",
            "reconciliation_account_links",
            "reconciliation_observations",
            "reconciliation_transaction_roots",
        ):
            db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant})


@pytest.fixture
async def recon_source(sync_source, ledger, migration_engine):
    try:
        yield sync_source
    finally:
        cleanup(migration_engine, ledger[3].tenant_id)


@pytest.fixture
async def reference_source(ledger, sandbox, source, migration_engine):
    """Use real restricted sync SQL for the FK race without starting a broker."""
    tenant, principal = ledger[3].tenant_id, uuid4()
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    settings = load_migration_settings()
    url = os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_WORKER_DATABASE_URL"
    )
    assert url, "Restricted scenario worker URL required for database reference race"
    config = WorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@127.0.0.1/fincopilot_demo",
        url,
        principal,
        load_settings().instance_id,
    )

    def verify_target(db):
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
                text(
                    "SELECT t.slug FROM app.tenants t JOIN app.workspaces w ON w.tenant_id=t.id "
                    "WHERE t.id=:tenant AND w.id=:workspace AND w.owner_user_id=:owner"
                ),
                {"tenant": tenant, "workspace": ledger[3].id, "owner": ledger[1].id},
            )
            == "finance-" + tenant.hex
        )

    with migration_engine.begin() as db:
        verify_target(db)
        db.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:id,:tenant,'fincopilot_worker')"
            ),
            {"id": principal, "tenant": tenant},
        )
    try:
        # Reuse the existing source lifecycle and its teardown; only its config
        # slot is needed here. No Celery app, queue, subprocess or service fake.
        async with aclosing(
            sync_source.__wrapped__(ledger, sandbox, source, (config,), migration_engine)
        ) as selected:
            value = await anext(selected)
            try:
                yield value
            finally:
                cleanup(migration_engine, tenant)
    finally:
        with migration_engine.begin() as db:
            verify_target(db)
            db.execute(
                text("DELETE FROM worker.principals WHERE tenant_id=:tenant AND id=:id"),
                {"tenant": tenant, "id": principal},
            )


@pytest.fixture
async def mock_binding(recon_source, ledger, migration_engine):
    factory, actor, _, workspace, _, _, _, connection, cash, _ = ledger
    cfg, profile, binding = uuid4(), uuid4(), uuid4()
    tenant = workspace.tenant_id
    with migration_engine.begin() as db:
        reference = db.execute(
            text("SELECT configuration_ref FROM app.provider_namespaces WHERE id=:id"),
            {"id": factory.kw["info"]["namespace_id"]},
        ).scalar_one()
        params = dict(
            tenant=tenant,
            cfg=cfg,
            profile=profile,
            binding=binding,
            actor=actor.id,
            workspace=workspace.id,
            connection=connection.id,
            account=cash.id,
            ref=reference,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_configurations(id,tenant_id,adapter,environment,configuration_ref,status) VALUES(:cfg,:tenant,'mock','synthetic',:ref,'active')"
            ),
            params,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_profiles(id,tenant_id,configuration_id,authorized_user_id,external_id) VALUES(:profile,:tenant,:cfg,:actor,'synthetic-reconciliation-profile')"
            ),
            params,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,profile_id,configuration_id,external_connection_id,status,proof_digest) VALUES(:binding,:tenant,:workspace,:connection,:profile,:cfg,'connection','verified',repeat('d',64))"
            ),
            params,
        )
        db.execute(
            text(
                "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) VALUES(:tenant,:workspace,:connection,:binding,:account,'cash',repeat('e',64))"
            ),
            params,
        )
    async with tenant_transaction(factory, actor) as context:
        view = await connection_lifecycle.current(context, connection.id)
        await context.session.execute(
            text("SELECT app.lifecycle_observe(:id,:generation,:revision,'SYNCED',NULL)"),
            {"id": connection.id, "generation": view.generation, "revision": view.revision},
        )
    try:
        yield binding, recon_source[1], recon_source[2]
    finally:
        cleanup(migration_engine, tenant)
        clear_sync_metadata(migration_engine, tenant)
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.account_external_refs WHERE binding_id=:binding"), params
            )
            db.execute(text("DELETE FROM app.provider_source_bindings WHERE id=:binding"), params)
            db.execute(text("DELETE FROM app.provider_profiles WHERE id=:profile"), params)
            db.execute(text("DELETE FROM app.provider_configurations WHERE id=:cfg"), params)


def snapshot(*values):
    @asynccontextmanager
    async def reader(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                assert cursor is None
                rows = []
                for identity, amount, status in values:
                    if scope.adapter == "mock":
                        from test_finance import facts

                        rows.append(
                            ProviderTransaction(
                                scope.accounts[0].external_id,
                                identity,
                                replace(
                                    facts(int(amount)),
                                    status=status,
                                    transaction_date=date(2026, 12, 1),
                                ),
                            )
                        )
                    else:
                        row = record(scope, identity, amount)
                        row["status"] = status.upper()
                        rows.append(row)
                return BankPage(tuple(rows), None)

        yield Reader()

    return reader


async def ingest(ledger, selected, *values):
    hint = await start(ledger, selected)
    assert await execute_page(selected[1], hint, selected[2], snapshot(*values)) == "complete"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await reconciliation.candidates(context, selected[0], 100)


async def transactions(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await finance.list_transactions(
            context, await resolve_scope(context, "unified", None), 100
        )


async def current_totals(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = await context.session.execute(
            text(
                "SELECT t.currency,t.currency_exponent,sum(v.amount_minor)::text FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision WHERE t.tenant_id=:tenant AND v.status<>'removed' AND app.reconciliation_current(t.tenant_id,t.id,'transaction') GROUP BY t.currency,t.currency_exponent"
            ),
            {"tenant": ledger[3].tenant_id},
        )
        return {(currency, exponent): int(amount) for currency, exponent, amount in rows}


async def apply(ledger, selected, observed, target, revision, operation="revise", key=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await reconciliation.apply(
            context, UUID(observed["id"]), selected[0], target, revision, operation, key or uuid4()
        )


async def test_pending_posted_preserves_identity_decisions_history_and_revalidates_allocations(
    recon_source, ledger, migration_engine
):
    await ingest(ledger, recon_source, ("pending-authorization", "-75.00", "pending"))
    pending = (await transactions(ledger))[0]
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.finalize_allocations(
            context, scope, pending.id, 1, 0, (Allocation(ledger[3].id, Money(-7500, "USD", 2)),)
        )
        await finance.classify(
            context,
            scope,
            pending.id,
            1,
            0,
            ClassificationInput("personal", "Dining", "expense", "not_reviewed"),
        )
    observed = (await ingest(ledger, recon_source, ("posted-with-tip", "-90.00", "posted")))[-1]
    assert len(await transactions(ledger)) == 2  # No amount/date/merchant inference.
    key = uuid4()
    decision = await apply(ledger, recon_source, observed, pending.id, 1, "pending_posted", key)
    assert (
        await apply(ledger, recon_source, observed, pending.id, 1, "pending_posted", key)
        == decision
    )
    current = await transactions(ledger)
    assert (
        len(current) == 1
        and current[0].id == pending.id
        and current[0].facts.normalized().amount_minor == -9000
    )
    assert current[0].source_revision == 2 and current[0].classification_revision == 1
    assert current[0].allocation_state == "needs_review"
    assert await current_totals(ledger) == {("USD", 2): -9000}
    with migration_engine.connect() as db:
        assert db.execute(
            text(
                "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id ORDER BY revision"
            ),
            {"id": pending.id},
        ).scalars().all() == [-7500, -9000]
        assert (
            db.execute(
                text("SELECT provenance FROM app.classifications WHERE transaction_id=:id"),
                {"id": pending.id},
            ).scalar_one()
            == "user_confirmed"
        )
    with pytest.raises(FinancialConflict):
        await apply(ledger, recon_source, observed, pending.id, 2, "pending_posted")


async def test_source_revision_cas_and_competing_observation_cannot_overwrite(recon_source, ledger):
    await ingest(ledger, recon_source, ("bank-tx", "-10.00", "posted"))
    original = (await transactions(ledger))[0]
    first = (await ingest(ledger, recon_source, ("bank-tx", "-11.00", "posted")))[-1]
    second = (await ingest(ledger, recon_source, ("bank-tx", "-12.00", "posted")))[-1]
    assert (await transactions(ledger))[0].facts.normalized().amount_minor == -1000
    await apply(ledger, recon_source, first, original.id, 1)
    with pytest.raises(FinancialConflict):
        await apply(ledger, recon_source, second, original.id, 1)
    with pytest.raises(FinancialConflict):
        await apply(ledger, recon_source, second, original.id, 2)
    assert (await transactions(ledger))[0].facts.normalized().amount_minor == -1100


async def test_explicit_mock_removal_retains_history_and_absence_never_removes(
    mock_binding, ledger, migration_engine
):
    initial = await ingest(ledger, mock_binding, ("bank-tx", "-1000", "posted"))
    original = (await transactions(ledger))[0]
    with pytest.raises(FinancialValidation):
        await apply(ledger, mock_binding, initial[-1], original.id, 1, "remove")
    await ingest(ledger, mock_binding)  # Exhausted empty snapshot is not deletion evidence.
    assert (await transactions(ledger))[0].facts.status == "posted"
    removed = (await ingest(ledger, mock_binding, ("bank-tx", "-1000", "removed")))[-1]
    await apply(ledger, mock_binding, removed, original.id, 1, "remove")
    assert (await transactions(ledger))[0].facts.status == "removed"
    assert await current_totals(ledger) == {}
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.transaction_versions WHERE transaction_id=:id"),
                {"id": original.id},
            ).scalar_one()
            == 2
        )


async def test_confirmed_category_on_shadow_prevents_implicit_reconciliation_loss(
    recon_source, ledger, migration_engine
):
    from fincopilot_api import taxonomy

    seen = await ingest(
        ledger,
        recon_source,
        ("category-one", "-5.00", "posted"),
        ("category-two", "-5.00", "posted"),
    )
    one, two = await transactions(ledger)
    observation = next(o for o in seen if UUID(o["transaction_id"]) == two.id)
    try:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await taxonomy.confirm(context, two.id, 1, 0, 0, "expenses.food.dining", uuid4())
        with pytest.raises(FinancialConflict):
            await apply(ledger, recon_source, observation, one.id, 1, "same_transaction")
        assert len(await transactions(ledger)) == 2
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert (await taxonomy.effective(context, two.id)).confirmed
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.category_decisions WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )


async def test_confirmed_purpose_on_shadow_prevents_implicit_reconciliation_loss(
    recon_source, ledger, migration_engine
):
    from fincopilot_api import attribution

    seen = await ingest(
        ledger, recon_source, ("purpose-one", "-5.00", "posted"), ("purpose-two", "-5.00", "posted")
    )
    one, two = await transactions(ledger)
    observation = next(o for o in seen if UUID(o["transaction_id"]) == two.id)
    try:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            row = await attribution.snapshot(context, two.id)
            await attribution.review(
                context, two.id, row["input_token"], 0, "personal", "confirmed", uuid4()
            )
        with pytest.raises(FinancialConflict):
            await apply(ledger, recon_source, observation, one.id, 1, "same_transaction")
        assert len(await transactions(ledger)) == 2
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert (await attribution.assessment(context, two.id)).confirmed
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.purpose_reviews WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )


async def test_identical_genuine_purchases_stay_distinct_until_explicit_confirmation(
    recon_source, ledger
):
    seen = await ingest(
        ledger, recon_source, ("coffee-one", "-5.00", "posted"), ("coffee-two", "-5.00", "posted")
    )
    current = await transactions(ledger)
    assert len(current) == 2 and len({t.id for t in current}) == 2
    assert await current_totals(ledger) == {("USD", 2): -1000}
    one, two = current
    observation = next(o for o in seen if UUID(o["transaction_id"]) == two.id)
    await apply(ledger, recon_source, observation, one.id, 1, "same_transaction")
    assert [t.id for t in await transactions(ledger)] == [one.id]
    assert await current_totals(ledger) == {("USD", 2): -500}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        hidden = await context.session.scalars(
            text("SELECT app.reconciliation_excluded(:tenant,CAST(:ids AS uuid[]),'transaction')"),
            {"tenant": ledger[3].tenant_id, "ids": [ledger[3].id]},
        )
        assert set(hidden) == {two.id}
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        hidden = await context.session.scalars(
            text("SELECT app.reconciliation_excluded(:tenant,CAST(:ids AS uuid[]),'transaction')"),
            {"tenant": ledger[3].tenant_id, "ids": [ledger[3].id]},
        )
        assert list(hidden) == []
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        assert (await finance.get_transaction(context, scope, two.id)).id == two.id
        with pytest.raises(FinancialConflict):
            await finance.classify(
                context,
                scope,
                two.id,
                1,
                0,
                ClassificationInput("personal", "Coffee", "expense", "not_reviewed"),
            )


async def test_confirmed_cross_provider_account_and_transaction_identity_cutover_and_rollback(
    mock_binding, recon_source, ledger
):
    await ingest(ledger, mock_binding, ("old-external", "-1000", "posted"))
    original = (await transactions(ledger))[0]
    observed = (await ingest(ledger, recon_source, ("new-external", "-10.00", "posted")))[-1]
    incoming = UUID(observed["account_id"])
    with pytest.raises(FinancialAccessDenied):
        await apply(ledger, mock_binding, observed, original.id, 1, "same_transaction")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await reconciliation.link_accounts(
            context, recon_source[0], incoming, mock_binding[0], original.account_id, uuid4()
        )
    from fincopilot_api import initial_sync
    from fincopilot_api.worker.store import database
    from test_finance import facts

    late_hint = await start(ledger, mock_binding)
    claim = initial_sync.claim_once(mock_binding[1], late_hint)
    assert claim is not None
    page = BankPage(
        (ProviderTransaction(claim.accounts[0].external_id, "late-old-source", facts(-1300)),), None
    )
    payload = initial_sync.normalized_page(claim, page, datetime.now(timezone.utc))
    reached_commit = threading.Event()

    def commit_late_page():
        engine = database(mock_binding[1])
        try:
            with engine.begin() as db:
                reached_commit.set()
                return db.execute(
                    text(
                        "SELECT worker.sync_commit(:principal,:tenant,:run,:lease,:revision,CAST(:page AS jsonb),:cursor,:request,NULL,true)"
                    ),
                    {
                        "principal": mock_binding[1].principal_id,
                        "tenant": claim.tenant,
                        "run": claim.id,
                        "lease": claim.lease,
                        "revision": claim.revision,
                        "page": json.dumps(payload, default=lambda value: value.isoformat()),
                        "cursor": mock_binding[2].seal(claim, None),
                        "request": initial_sync.cursor_digest(None),
                    },
                ).scalar_one()
        finally:
            engine.dispose()

    async with tenant_transaction(ledger[0], ledger[1]) as context:
        key = uuid4()
        selected = await reconciliation.choose_source(
            context, recon_source[0], original.account_id, 0, key
        )
        assert (
            await reconciliation.choose_source(
                context, recon_source[0], original.account_id, 0, key
            )
            == selected
        )
        late_page = asyncio.create_task(asyncio.to_thread(commit_late_page))
        assert await asyncio.to_thread(reached_commit.wait, 5)
        assert not late_page.done()  # Source choice and page commit share the actual DB fence.
    assert await late_page == "complete"
    assert (
        len(await transactions(ledger)) == 2
    )  # The unselected late source created no extra bank fact.
    await apply(ledger, mock_binding, observed, original.id, 1, "same_transaction")
    assert [t.id for t in await transactions(ledger)] == [original.id]
    correction = (await ingest(ledger, recon_source, ("new-external", "-12.00", "posted")))[-1]
    await apply(ledger, mock_binding, correction, original.id, 1)
    assert (await transactions(ledger))[0].facts.normalized().amount_minor == -1200
    stale_source = (await ingest(ledger, mock_binding, ("old-external", "-1300", "posted")))[-1]
    with pytest.raises(FinancialAccessDenied):
        await apply(ledger, mock_binding, stale_source, original.id, 2)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await reconciliation.choose_source(
            context, mock_binding[0], original.account_id, 1, uuid4()
        )
    await apply(ledger, mock_binding, stale_source, original.id, 2)
    assert (await transactions(ledger))[0].facts.normalized().amount_minor == -1300


async def test_confirmed_alias_enrichment_keeps_both_sources_and_current_bank_revision(
    mock_binding, recon_source, ledger, migration_engine
):
    from fincopilot_api import enrichment
    from fincopilot_api.enrichment import EnrichmentResult

    await ingest(ledger, mock_binding, ("old-enrichment", "-1000", "posted"))
    original = (await transactions(ledger))[0]
    incoming = (await ingest(ledger, recon_source, ("new-enrichment", "-10.00", "posted")))[-1]
    try:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await enrichment.configure(
                context, recon_source[0], UUID(incoming["account_id"]), 0, True, uuid4()
            )
        with pytest.raises(DBAPIError):
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await enrichment.prepare(context, recon_source[0], original.id)
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await reconciliation.link_accounts(
                context,
                recon_source[0],
                UUID(incoming["account_id"]),
                mock_binding[0],
                original.account_id,
                uuid4(),
            )
        await apply(ledger, mock_binding, incoming, original.id, 1, "same_transaction")
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await enrichment.prepare(context, recon_source[0], original.id)
            assert scope.transaction != scope.canonical == original.id
            result = EnrichmentResult(
                status="partial",
                category="Synthetic source category",
                observed_at=datetime.now(timezone.utc),
            )
            await enrichment.commit(context, scope, result, datetime.now(timezone.utc))
            assert len(await enrichment.history(context, original.id)) == 1
        correction = (await ingest(ledger, recon_source, ("new-enrichment", "-12.00", "posted")))[
            -1
        ]
        await apply(ledger, mock_binding, correction, original.id, 1)
        with pytest.raises(DBAPIError) as stale:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await enrichment.commit(context, scope, result, datetime.now(timezone.utc))
        assert stale.value.orig.sqlstate == "40001"
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert not (await enrichment.history(context, original.id))[0][
                "matches_current_revision"
            ]
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.provider_profiles SET status='revoked',generation=generation+1 WHERE id=(SELECT profile_id FROM app.provider_source_bindings WHERE id=:id)"
                ),
                {"id": recon_source[0]},
            )
        with pytest.raises(DBAPIError) as revoked:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await enrichment.history(context, original.id)
        assert revoked.value.orig.sqlstate == "42501"
    finally:
        with migration_engine.begin() as db:
            for table in (
                "transaction_enrichments",
                "enrichment_route_requests",
                "provider_route_revisions",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )


@pytest.mark.parametrize("change", ["owner", "tenant", "consent"])
async def test_reconciliation_denies_wrong_or_revoked_authority(
    recon_source, ledger, second_tenant, change
):
    observed = (await ingest(ledger, recon_source, ("bank-tx", "-10.00", "posted")))[-1]
    factory, actor = ledger[0], ledger[1]
    if change == "owner":
        actor = ledger[2]
    if change == "tenant":
        factory = second_tenant[0]
    if change == "consent":
        async with tenant_transaction(factory, actor) as context:
            for consent in await privacy.list_consents(context, limit=100):
                if consent.workspace_id == ledger[3].id and consent.purpose == "financial_data":
                    await privacy.revoke(context, consent.id)
    with pytest.raises((DBAPIError, FinancialAccessDenied)):
        async with tenant_transaction(factory, actor) as context:
            await reconciliation.candidates(context, recon_source[0])
    with pytest.raises((DBAPIError, FinancialAccessDenied)):
        async with tenant_transaction(factory, actor) as context:
            await reconciliation.apply(
                context,
                UUID(observed["id"]),
                recon_source[0],
                UUID(observed["transaction_id"]),
                1,
                "revise",
                uuid4(),
            )


async def test_reconciliation_runtime_cannot_read_or_mutate_private_evidence(recon_source, ledger):
    for table in (
        "reconciliation_observations",
        "reconciliation_transaction_roots",
        "reconciliation_decisions",
        "reconciliation_transaction_links",
        "reconciliation_account_links",
        "reconciliation_source_choices",
    ):
        with pytest.raises(DBAPIError):
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(f"SELECT * FROM app.{table}"))


async def test_partial_and_multiple_captures_are_not_automatically_paired(recon_source, ledger):
    await ingest(ledger, recon_source, ("authorization", "-75.00", "pending"))
    await ingest(
        ledger,
        recon_source,
        ("first-capture", "-45.00", "posted"),
        ("second-capture", "-30.00", "posted"),
    )
    current = await transactions(ledger)
    assert len(current) == 3
    assert sorted(t.facts.normalized().amount_minor for t in current) == [-7500, -4500, -3000]
    assert sorted(t.facts.status for t in current) == ["pending", "posted", "posted"]


async def test_page_failure_rolls_back_bank_observations_facts_and_checkpoint(
    recon_source, ledger, migration_engine, monkeypatch
):
    from fincopilot_api import initial_sync
    from fincopilot_api.worker.store import TerminalFailure

    original = initial_sync.normalized_page

    def invalid_metadata(*args):
        result = original(*args)
        result["accepted"][0]["rule"] = "x" * 101
        return result

    monkeypatch.setattr(initial_sync, "normalized_page", invalid_metadata)
    hint = await start(ledger, recon_source)
    # P1-18 records earlier connection/account lifecycle events too. A failed
    # page must preserve existing events. Only the separately committed terminal
    # sync.failed control event may be added; no failed page/financial events.
    outbox_query = text(
        "SELECT to_jsonb(e) FROM app.event_outbox e WHERE tenant_id=:tenant ORDER BY id"
    )
    params = {"tenant": ledger[3].tenant_id}
    with migration_engine.connect() as db:
        before_outbox = db.execute(outbox_query, params).scalars().all()
    with pytest.raises(TerminalFailure):
        await execute_page(
            recon_source[1], hint, recon_source[2], snapshot(("new-bank-tx", "-10.00", "posted"))
        )
    with migration_engine.connect() as db:
        for table in (
            "reconciliation_observations",
            "sync_pages",
            "sync_checkpoints",
        ):
            assert (
                db.execute(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                ).scalar_one()
                == 0
            )
        after_outbox = db.execute(outbox_query, params).scalars().all()
        before = {row["id"]: row for row in before_outbox}
        after = {row["id"]: row for row in after_outbox}
        assert all(after.get(key) == value for key, value in before.items())
        added = [row for key, row in after.items() if key not in before]
        assert len(added) == 1
        assert added[0]["event_version"] == 1 and added[0]["event_type"] == "sync.failed"
        assert added[0]["aggregate_type"] == "sync"
        assert added[0]["aggregate_id"] == str(hint.run_id)
        assert added[0]["binding_id"] is None and added[0]["run_id"] is None
    assert await transactions(ledger) == []


async def test_reconnection_reference_maps_without_recreating_canonical_account_or_transaction(
    mock_binding, ledger, migration_engine
):
    await ingest(ledger, mock_binding, ("original-reference", "-1000", "posted"))
    original = (await transactions(ledger))[0]
    rebound = uuid4()
    tenant = ledger[3].tenant_id
    with migration_engine.begin() as db:
        params = {"old": mock_binding[0], "new": rebound}
        db.execute(
            text(
                "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,profile_id,configuration_id,external_connection_id,status,proof_digest) SELECT :new,tenant_id,workspace_id,connection_id,profile_id,configuration_id,'synthetic-reconnected','verified',repeat('f',64) FROM app.provider_source_bindings WHERE id=:old"
            ),
            params,
        )
        db.execute(
            text(
                "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) SELECT tenant_id,workspace_id,connection_id,:new,account_id,'cash-reconnected',repeat('a',64) FROM app.account_external_refs WHERE binding_id=:old"
            ),
            params,
        )
    selected = (rebound, mock_binding[1], mock_binding[2])
    try:
        observed = (await ingest(ledger, selected, ("reconnected-reference", "-1000", "posted")))[
            -1
        ]
        assert (
            observed["transaction_id"] is None
        )  # No original source-location proof, no guessed import.
        await apply(ledger, mock_binding, observed, original.id, 1, "same_transaction")
        changed = (await ingest(ledger, selected, ("reconnected-reference", "-1100", "posted")))[-1]
        await apply(ledger, mock_binding, changed, original.id, 1)
        current = await transactions(ledger)
        assert (
            len(current) == 1
            and current[0].id == original.id
            and current[0].account_id == original.account_id
        )
        assert (
            current[0].facts.normalized().amount_minor == -1100 and current[0].source_revision == 2
        )
    finally:
        cleanup(migration_engine, tenant)
        clear_sync_metadata(migration_engine, tenant)
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.account_external_refs WHERE binding_id=:id"), {"id": rebound}
            )
            db.execute(
                text("DELETE FROM app.provider_source_bindings WHERE id=:id"), {"id": rebound}
            )


async def test_scoped_reference_constraints_and_concurrent_parent_deletion(
    reference_source, ledger, second_tenant, migration_engine
):
    observed = (
        await ingest(ledger, reference_source, ("protected-reference", "-10.00", "posted"))
    )[-1]
    canonical = UUID(observed["transaction_id"])
    insert = text(
        "INSERT INTO app.reconciliation_transaction_links(tenant_id,workspace_id,transaction_id,canonical_transaction_id,binding_id,account_id,external_id,observation_id,kind,actor_id) VALUES(:tenant,:workspace,:transaction,:canonical,:binding,:account,:external,:observation,'same_transaction',:actor)"
    )
    params = {
        "tenant": ledger[3].tenant_id,
        "workspace": ledger[3].id,
        "canonical": canonical,
        "binding": reference_source[0],
        "account": UUID(observed["account_id"]),
        "external": "synthetic-reference-proof",
        "observation": UUID(observed["id"]),
        "actor": ledger[1].id,
    }
    for identity in (uuid4(), second_tenant[4].id):
        with pytest.raises(DBAPIError) as error:
            with migration_engine.begin() as db:
                db.execute(insert, {**params, "transaction": identity})
        assert getattr(error.value.orig, "sqlstate", None) == "23503"
    with pytest.raises(DBAPIError) as error:
        with migration_engine.begin() as db:
            db.execute(
                text("UPDATE app.transactions SET id=:new WHERE tenant_id=:tenant AND id=:id"),
                {"new": uuid4(), "tenant": ledger[3].tenant_id, "id": canonical},
            )
    assert getattr(error.value.orig, "sqlstate", None) == "23503"

    from test_finance import facts

    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        fresh = await finance.import_transaction(
            context, scope, ledger[8].id, "key-lock-source", facts(-1000)
        )
    entered = threading.Event()
    captured = {}

    def remove_parent():
        try:
            with migration_engine.begin() as db:
                captured["waiting_pid"] = db.scalar(text("SELECT pg_backend_pid()"))
                db.execute(text("SET CONSTRAINTS ALL DEFERRED"))
                # Atomic scope invalidation can fence the first source mutation,
                # before deletion reaches the canonical transaction FK itself.
                entered.set()
                db.execute(
                    text(
                        "DELETE FROM app.transaction_versions WHERE tenant_id=:tenant AND transaction_id=:id"
                    ),
                    {"tenant": ledger[3].tenant_id, "id": fresh.id},
                )
                db.execute(
                    text("DELETE FROM app.transactions WHERE tenant_id=:tenant AND id=:id"),
                    {"tenant": ledger[3].tenant_id, "id": fresh.id},
                )
            return "deleted"
        except DBAPIError as error:
            return getattr(error.orig, "sqlstate", None)

    with migration_engine.begin() as db:
        db.execute(insert, {**params, "transaction": fresh.id})
        captured["reader_pid"] = db.scalar(text("SELECT pg_backend_pid()"))
        deleting = asyncio.create_task(asyncio.to_thread(remove_parent))
        assert await asyncio.to_thread(entered.wait, 5)
        await asyncio.wait_for(
            wait_for_database_fence(
                migration_engine, captured["waiting_pid"], captured["reader_pid"]
            ),
            0.7,
        )
        assert not deleting.done()
    assert await deleting == "23503"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND id=:id"),
                {"tenant": ledger[3].tenant_id, "id": fresh.id},
            ).scalar_one()
            == 1
        )
