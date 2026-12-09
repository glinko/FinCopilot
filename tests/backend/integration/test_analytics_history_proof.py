"""Real restricted acquisition provenance, independent of any production age SLA."""

import os
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_history, connection_lifecycle, finance
from fincopilot_api.initial_sync import BankPage, CursorVault
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import ProviderContext
from fincopilot_api.providers.mock import DAY, OBSERVED, MockProvider
from fincopilot_api.providers.mock_history import MockHistoryReader
from fincopilot_api.settings import load_settings
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_races import run_fenced_read
from test_finance import ledger as ledger
from test_initial_sync import clear_sync_metadata, execute_page, start
from test_privacy import clear_financial_consent
from test_reconciliation import cleanup as clear_reconciliation_metadata

pytestmark = pytest.mark.integration


@pytest.fixture
async def trusted_history_source(ledger, migration_engine, request):
    factory, actor, _, workspace, *_ = ledger
    url = os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_WORKER_DATABASE_URL"
    )
    assert url, "Restricted scenario worker URL required; no silent acquisition omission"
    principal, configuration, profile, binding = (uuid4() for _ in range(4))
    with migration_engine.connect() as db:
        reference = db.scalar(
            text("SELECT configuration_ref FROM app.provider_namespaces WHERE id=:id"),
            {"id": factory.kw["info"]["namespace_id"]},
        )
    provider = MockProvider(dataset=getattr(request, "param", None))
    context = ProviderContext(
        NamespaceIdentity(
            workspace.tenant_id, factory.kw["info"]["namespace_id"], "mock", "synthetic", reference
        ),
        actor.id,
    )
    upstream_profile = await provider.create_profile(context)
    upstream = (
        await provider.create_connection_session(context, "actual-history-source")
    ).connection
    upstream_accounts = await provider.get_accounts(context, upstream.external_id)
    async with tenant_transaction(factory, actor) as transaction:
        scope = await resolve_scope(transaction, "workspace", [workspace.id])
        connection = await finance.create_connection(
            transaction,
            scope,
            workspace.id,
            upstream.external_id,
            namespace_id=context.namespace.namespace_id,
        )
        accounts = {
            row.external_id: await finance.create_account(
                transaction, scope, workspace.id, connection.id, row
            )
            for row in upstream_accounts
        }
    params = {
        "tenant": workspace.tenant_id,
        "actor": actor.id,
        "workspace": workspace.id,
        "configuration": configuration,
        "profile": profile,
        "binding": binding,
        "external_profile": upstream_profile.external_id,
        "external_connection": upstream.external_id,
        "connection": connection.id,
        "reference": reference,
        "principal": principal,
    }
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:principal,:tenant,'fincopilot_worker')"
            ),
            params,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_configurations(id,tenant_id,adapter,environment,configuration_ref,status) VALUES(:configuration,:tenant,'mock','synthetic',:reference,'active')"
            ),
            params,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_profiles(id,tenant_id,configuration_id,authorized_user_id,external_id) VALUES(:profile,:tenant,:configuration,:actor,:external_profile)"
            ),
            params,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,profile_id,configuration_id,external_connection_id,status,proof_digest) VALUES(:binding,:tenant,:workspace,:connection,:profile,:configuration,:external_connection,'verified',repeat('a',64))"
            ),
            params,
        )
        for name, account in accounts.items():
            db.execute(
                text(
                    "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) VALUES(:tenant,:workspace,:connection,:binding,:account,:external,repeat('b',64))"
                ),
                {**params, "account": account.id, "external": name},
            )
    async with tenant_transaction(factory, actor) as transaction:
        view = await connection_lifecycle.current(transaction, connection.id)
        await transaction.session.execute(
            text("SELECT app.lifecycle_observe(:id,:generation,:revision,'SYNCED',NULL)"),
            {"id": connection.id, "generation": view.generation, "revision": view.revision},
        )
    config = WorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@127.0.0.1:5672/fincopilot_demo",
        url,
        principal,
        load_settings().instance_id,
    )
    selected = binding, config, CursorVault(bytes(range(32)))

    @asynccontextmanager
    async def reader(_claim):
        yield MockHistoryReader(
            provider, context, upstream.external_id, upstream_profile.external_id, page_limit=1
        )

    try:
        yield selected, reader, accounts
    finally:
        # F2-017 may create canonical links to this fixture's acquired rows.
        # Reuse the established child-first reconciliation teardown before
        # removing the sync roots; this tenant belongs only to this ledger.
        clear_reconciliation_metadata(migration_engine, workspace.tenant_id)
        clear_sync_metadata(migration_engine, workspace.tenant_id)
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.account_external_refs WHERE binding_id=:binding"), params
            )
            db.execute(text("DELETE FROM app.provider_source_bindings WHERE id=:binding"), params)
            db.execute(text("DELETE FROM app.provider_profiles WHERE id=:profile"), params)
            db.execute(
                text("DELETE FROM app.provider_configurations WHERE id=:configuration"), params
            )
            db.execute(text("DELETE FROM worker.principals WHERE id=:principal"), params)


async def evidence(ledger, account):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await analytics_history.current(context, account.id)


async def complete(ledger, source, *, reader=None):
    selected, actual, _ = source
    hint = await start(ledger, selected, kind="historical")
    for _ in range(3):
        result = await execute_page(selected[1], hint, selected[2], reader or actual)
    assert result == "complete"
    return hint


async def test_actual_mock_pages_publish_only_exhausted_current_declared_interval(
    ledger, trusted_history_source
):
    selected, reader, accounts = trusted_history_source
    initial = await evidence(ledger, accounts["cash"])
    assert initial.state == "unknown" and initial.observed_at is None
    hint = await start(ledger, selected, kind="historical")
    assert await execute_page(selected[1], hint, selected[2], reader) == "more"
    partial = await evidence(ledger, accounts["cash"])
    assert partial.state == "partial" and partial.reason == "acquiring"
    assert partial.start == DAY and partial.end_exclusive == DAY + timedelta(days=1)
    assert await execute_page(selected[1], hint, selected[2], reader) == "more"
    assert (await evidence(ledger, accounts["cash"])).state == "partial"
    assert await execute_page(selected[1], hint, selected[2], reader) == "complete"
    for account in accounts.values():
        final = await evidence(ledger, account)
        assert final.state == "complete" and final.reason == "verified"
        assert final.origin == "mock-bounded-snapshot-v1"
        assert final.start == DAY and final.end_exclusive == DAY + timedelta(days=1)
        assert final.observed_at == OBSERVED and final.generation > partial.generation
        assert final.revision != partial.revision


async def test_new_acquisition_immediately_invalidates_previous_complete_proof(
    ledger, trusted_history_source
):
    selected, reader, accounts = trusted_history_source
    await complete(ledger, trusted_history_source)
    before = await evidence(ledger, accounts["cash"])
    hint = await start(ledger, selected, kind="historical")
    reset = await evidence(ledger, accounts["cash"])
    assert reset.state == "unknown" and reset.revision != before.revision
    assert reset.generation > before.generation
    assert reset.start is reset.end_exclusive is reset.observed_at is None
    assert await execute_page(selected[1], hint, selected[2], reader) == "more"
    partial = await evidence(ledger, accounts["cash"])
    assert partial.state == "partial" and partial.revision != before.revision


async def test_exhausted_bare_source_rows_remain_unknown_instead_of_date_inference(
    ledger, trusted_history_source
):
    selected, actual, accounts = trusted_history_source

    @asynccontextmanager
    async def bare(claim):
        async with actual(claim) as wrapped:

            class Reader:
                async def fetch(self, scope, cursor):
                    page = await wrapped.fetch(scope, cursor)
                    return BankPage(page.rows, page.next_cursor)

            yield Reader()

    await complete(ledger, trusted_history_source, reader=bare)
    result = await evidence(ledger, accounts["cash"])
    assert result.state == "unknown" and result.reason == "unattested"
    assert result.origin is result.start is result.end_exclusive is result.observed_at is None
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = await finance.list_transactions(
            context, await resolve_scope(context, "workspace", [ledger[3].id])
        )
        assert len(rows) == 3 and {row.facts.transaction_date for row in rows} == {DAY}


async def test_inconsistent_attestation_across_actual_pages_cannot_publish_complete(
    ledger, trusted_history_source
):
    selected, actual, accounts = trusted_history_source

    @asynccontextmanager
    async def inconsistent(claim):
        async with actual(claim) as wrapped:

            class Reader:
                async def fetch(self, scope, cursor):
                    page = await wrapped.fetch(scope, cursor)
                    proof = page.history_attestation
                    if cursor is not None:
                        proof = replace(proof, snapshot_digest="f" * 64)
                    return BankPage(page.rows, page.next_cursor, proof)

            yield Reader()

    await complete(ledger, trusted_history_source, reader=inconsistent)
    result = await evidence(ledger, accounts["cash"])
    assert result.state == "unknown" and result.reason == "inconsistent"
    assert result.start is result.end_exclusive is result.observed_at is None


async def test_current_history_reader_rechecks_owner_and_revoked_consent(
    ledger, trusted_history_source
):
    _, _, accounts = trusted_history_source
    await complete(ledger, trusted_history_source)
    for actor in (ledger[2],):
        with pytest.raises(DBAPIError) as denied:
            async with tenant_transaction(ledger[0], actor) as context:
                await analytics_history.current(context, accounts["cash"].id)
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(DBAPIError) as denied:
        await evidence(ledger, accounts["cash"])
    assert getattr(denied.value.orig, "sqlstate", None) == "42501"


async def test_history_proof_table_and_private_producer_are_not_app_writable(
    ledger, trusted_history_source, migration_engine
):
    for operation in (
        "DELETE FROM app.analytics_history_heads WHERE false",
        "SELECT app.analytics_history_valid('{}'::jsonb)",
        "SELECT worker.sync_commit_pre_coverage(NULL::uuid,NULL::uuid,NULL::uuid,NULL::uuid,"
        "NULL::integer,NULL::jsonb,NULL::bytea,NULL::text,NULL::text,NULL::boolean)",
    ):
        with pytest.raises(DBAPIError) as denied:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(operation))
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    # The app intentionally cannot resolve names in the private worker schema.
    # Observe the exact function ACL separately without granting schema USAGE.
    with migration_engine.connect() as db:
        permissions = db.execute(
            text(
                "SELECT has_schema_privilege('fincopilot_app','worker','USAGE'),"
                "has_function_privilege('fincopilot_app',to_regprocedure(:signature),'EXECUTE')"
            ),
            {
                "signature": "worker.sync_commit_pre_coverage(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean)"
            },
        ).one()
        assert tuple(permissions) == (False, False)


async def test_history_read_serializes_source_correction_and_old_proof_becomes_unknown(
    ledger, trusted_history_source, migration_engine
):
    _, _, accounts = trusted_history_source
    await complete(ledger, trusted_history_source)

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["proof"] = await analytics_history.current(context, accounts["cash"].id)
            assert captured["proof"].state == "complete"
            entered.set()
            await release.wait()

    async def writer(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "workspace", [ledger[3].id])
            rows = await finance.list_transactions(context, scope)
            source = next(
                row
                for row in rows
                if row.account_id == accounts["cash"].id
                and row.facts.normalized().amount_minor == -120000
            )
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            corrected = await finance.import_transaction(
                context,
                scope,
                accounts["cash"].id,
                "purchase",
                replace(source.facts, source_amount=Money(-121000, "USD", 2)),
                expected_source_revision=1,
            )
            assert corrected.id == source.id and corrected.source_revision == 2

    captured = await run_fenced_read(reader, writer, migration_engine)
    after = await evidence(ledger, accounts["cash"])
    assert after.state == "unknown" and after.reason == "source_changed"
    assert after.revision != captured["proof"].revision


async def test_route_away_and_back_cannot_resurrect_old_verified_history(
    ledger, trusted_history_source, migration_engine
):
    """The initial complete head is produced by actual Mock pages, never seeded."""
    selected, _, accounts = trusted_history_source
    shadow, profile = uuid4(), uuid4()
    with migration_engine.connect() as db:
        current = db.execute(
            text(
                "SELECT workspace_id,connection_id,configuration_id FROM app.provider_source_bindings WHERE id=:binding"
            ),
            {"binding": selected[0]},
        ).one()
    values = {
        "tenant": ledger[3].tenant_id,
        "actor": ledger[1].id,
        "workspace": current.workspace_id,
        "connection": current.connection_id,
        "configuration": current.configuration_id,
        "profile": profile,
        "shadow": shadow,
        "binding": selected[0],
        "account": accounts["cash"].id,
    }

    def route(db, revision, binding):
        db.execute(
            text(
                "INSERT INTO app.provider_route_revisions(tenant_id,workspace_id,binding_id,account_id,revision,"
                "accounts_binding_id,balances_binding_id,transactions_binding_id,enrichment_mode) "
                "VALUES(:tenant,:workspace,:binding,:account,:revision,:binding,:binding,:selected,'none')"
            ),
            {**values, "revision": revision, "selected": binding},
        )

    try:
        # A separate synthetic, unacquired source has only its existing scoped
        # mapping receipt. It never receives a fabricated complete attestation.
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.provider_profiles(id,tenant_id,configuration_id,authorized_user_id,external_id) VALUES(:profile,:tenant,:configuration,:actor,'synthetic-unacquired-profile')"
                ),
                values,
            )
            db.execute(
                text(
                    "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id,status,proof_digest) VALUES(:shadow,:tenant,:workspace,:connection,:configuration,:profile,'synthetic-unacquired-connection','verified',repeat('d',64))"
                ),
                values,
            )
            db.execute(
                text(
                    "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) VALUES(:tenant,:workspace,:connection,:shadow,:account,'synthetic-unacquired-cash',repeat('e',64))"
                ),
                values,
            )
            route(db, 1, selected[0])
        await complete(ledger, trusted_history_source)
        before = await evidence(ledger, accounts["cash"])
        assert before.state == "complete"
        with migration_engine.begin() as db:
            route(db, 2, shadow)
        away = await evidence(ledger, accounts["cash"])
        assert away.state == "unknown" and away.revision != before.revision
        with migration_engine.begin() as db:
            route(db, 3, selected[0])
        returned = await evidence(ledger, accounts["cash"])
        assert returned.state == "unknown" and returned.reason == "source_changed"
        assert returned.revision != before.revision
        assert returned.start is returned.end_exclusive is returned.observed_at is None
        await complete(ledger, trusted_history_source)
        new = await evidence(ledger, accounts["cash"])
        assert new.state == "complete" and new.generation > before.generation
        assert new.revision != before.revision
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "DELETE FROM app.provider_route_revisions WHERE tenant_id=:tenant AND account_id=:account"
                ),
                values,
            )
            db.execute(
                text("DELETE FROM app.account_external_refs WHERE binding_id=:shadow"), values
            )
            db.execute(text("DELETE FROM app.provider_source_bindings WHERE id=:shadow"), values)
            db.execute(text("DELETE FROM app.provider_profiles WHERE id=:profile"), values)
