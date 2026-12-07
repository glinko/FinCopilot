"""Actual restricted PostgreSQL pages/leases/consent; synthetic bank facts only."""

import asyncio
import json
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import connection_lifecycle, finance, initial_sync, privacy
from fincopilot_api.initial_sync import BankPage, CursorVault, SyncHint, claim_once
from fincopilot_api.initial_sync import execute_page as run_page
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import (
    ErrorCode,
    PageRequest,
    ProviderContext,
    ProviderTransaction,
    SyncRequest,
)
from fincopilot_api.providers.mock import MockProvider, MockScenario
from fincopilot_api.providers.quiltt import QuilttFailure
from fincopilot_api.providers.webhooks import WebhookConfig, WebhookGateway
from fincopilot_api.worker.initial_sync import create_sync_worker, dispatch_pending
from fincopilot_api.worker.store import TerminalFailure, TransientFailure, database
from fincopilot_api.worker.webhooks import execute_hint
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.models import AccountInput, Allocation, ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_connection_lifecycle import source as source
from test_finance import facts as source_facts
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_sandbox_connector import sandbox as sandbox
from test_webhook_inbox import Capture
from test_webhook_inbox import inbox as inbox
from test_workers import service as service
from test_workers import until

pytestmark = pytest.mark.integration


def clear_sync_metadata(engine, tenant):
    with engine.begin() as db:
        for table in [
            "sync_issues",
            "sync_observations",
            "sync_pages",
            "event_outbox",
            "sync_checkpoints",
            "sync_work",
            "sync_runs",
            "transaction_external_refs",
            "reconciliation_transaction_roots",
        ]:
            db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant})


async def execute_page(*args, **kwargs):
    try:
        return await run_page(*args, **kwargs)
    except TerminalFailure as error:
        cause = error.__context__
        diagnostic = {"type": type(cause).__name__}
        if isinstance(cause, DBAPIError):
            diagnostic["sqlstate"] = getattr(cause.orig, "sqlstate", None)
            detail = getattr(cause.orig, "diag", None)
            diagnostic["constraint"] = getattr(detail, "constraint_name", None)
            diagnostic["column"] = getattr(detail, "column_name", None)
            diagnostic["functions"] = [
                line
                for line in (getattr(detail, "context", "") or "").splitlines()
                if line.startswith("PL/pgSQL function")
            ]
        print(json.dumps(diagnostic))  # Structural diagnostics only; no SQL/data/parameters.
        raise


@pytest.fixture
async def sync_source(ledger, sandbox, source, service, migration_engine):
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        view = await connection_lifecycle.current(context, source[0])
        await context.session.execute(
            text("SELECT app.lifecycle_observe(:id,:generation,:revision,'SYNCED',NULL)"),
            {"id": source[0], "generation": view.generation, "revision": view.revision},
        )
        binding = (
            await context.session.execute(
                text("SELECT id FROM app.provider_source_bindings WHERE connection_id=:id"),
                {"id": source[0]},
            )
        ).scalar_one()
    try:
        yield binding, service[0], CursorVault(bytes(range(32)))
    finally:
        with migration_engine.begin() as db:
            for table in [
                "sync_issues",
                "sync_observations",
                "sync_pages",
                "event_outbox",
                "sync_checkpoints",
                "sync_work",
                "sync_runs",
                "transaction_external_refs",
                "reconciliation_transaction_roots",
            ]:
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": workspace.tenant_id},
                )
            accounts = (
                "SELECT id FROM app.accounts WHERE tenant_id=:tenant AND connection_id=:connection"
            )
            transactions = "SELECT id FROM app.transactions WHERE account_id IN (" + accounts + ")"
            params = {"tenant": workspace.tenant_id, "connection": source[0]}
            db.execute(
                text(
                    "DELETE FROM app.transaction_allocations WHERE set_id IN (SELECT id FROM app.allocation_sets WHERE transaction_id IN ("
                    + transactions
                    + "))"
                ),
                params,
            )
            for table in [
                "allocation_sets",
                "classifications",
                "transaction_versions",
            ]:
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE transaction_id IN (" + transactions + ")"),
                    params,
                )
            db.execute(
                text("DELETE FROM app.transactions WHERE account_id IN (" + accounts + ")"), params
            )


async def start(ledger, selected, kind="initial", key=None):
    binding, config, _ = selected
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        run = await initial_sync.schedule(
            context, binding, config.principal_id, kind, key or uuid4()
        )
    return SyncHint(tenant_id=ledger[3].tenant_id, run_id=run, kind=kind)


def record(claim, identity="synthetic_first", amount="-9007199254740993.01"):
    return {
        "id": identity,
        "account": {"id": claim.accounts[0].external_id},
        "amount": Decimal(amount),
        "currencyCode": claim.accounts[0].currency,
        "date": "2026-12-01",
        "description": "Synthetic original bank text",
        "entryType": "DEBIT",
        "status": "POSTED",
        "provider": "MOCK",
        "remoteData": {"fingoal": "invalid enrichment"},
    }


@asynccontextmanager
async def pages(claim):
    class Reader:
        async def fetch(self, scope, cursor):
            if cursor is None:
                return BankPage(
                    (record(scope), record(scope, "synthetic_bad", "-1.001")), "synthetic_page_two"
                )
            assert cursor == "synthetic_page_two"
            return BankPage((record(scope, "synthetic_second", "-2.00"),), None)

    yield Reader()


def counts(engine, hint):
    with engine.connect() as db:
        return db.execute(
            text(
                "SELECT (SELECT count(*) FROM app.sync_pages WHERE run_id=:run),"
                "(SELECT count(*) FROM app.event_outbox WHERE run_id=:run),"
                "(SELECT count(*) FROM app.sync_observations WHERE run_id=:run),"
                "(SELECT count(*) FROM app.sync_issues WHERE run_id=:run)"
            ),
            {"run": hint.run_id},
        ).one()


async def test_all_available_pages_partial_history_exact_metadata_and_idempotence(
    sync_source, ledger, migration_engine
):
    _, config, vault = sync_source
    key = uuid4()
    hint = await start(ledger, sync_source, key=key)
    assert await start(ledger, sync_source, key=key) == hint
    assert await execute_page(config, hint, vault, pages) == "more"
    assert await execute_page(config, hint, vault, pages) == "complete"
    assert await execute_page(config, hint, vault, pages) == "idle"
    assert tuple(counts(migration_engine, hint)) == (2, 2, 2, 1)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        state = await initial_sync.status(context, hint.run_id)
    assert (
        state["stage"] == "complete"
        and state["pages"] == 2
        and state["accepted"] == 2
        and state["issues"] == 1
    )
    assert state["available_pages_exhausted"] and state["history_coverage"] == "partial"
    assert (
        state["created"] == 2
        and state["observed_from"] == state["observed_through"] == "2026-12-01"
    )
    assert state["total"] is state["percentage"] is None
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT v.amount_minor,o.description,o.authorized_at,o.provider_updated_at,o.rule_version "
                "FROM app.sync_observations o JOIN app.transaction_versions v ON v.transaction_id=o.transaction_id AND v.revision=o.source_revision "
                "WHERE o.run_id=:run ORDER BY o.page_revision LIMIT 1"
            ),
            {"run": hint.run_id},
        ).one()
        assert tuple(row) == (
            -900719925474099301,
            "Synthetic original bank text",
            None,
            None,
            "source-normalization-v1",
        )
        cipher = db.execute(
            text("SELECT sealed_cursor FROM app.sync_checkpoints WHERE run_id=:run"),
            {"run": hint.run_id},
        ).scalar_one()
        assert b"synthetic_page_two" not in cipher
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.sync_pages p JOIN app.event_outbox e ON e.idempotency_key=p.event_key AND e.run_id=p.run_id WHERE p.run_id=:run"
                ),
                {"run": hint.run_id},
            ).scalar_one()
            == 2
        )


async def test_interrupted_page_retries_keep_checkpoint_and_fence_expired_claim(
    sync_source, ledger, migration_engine
):
    _, config, vault = sync_source
    hint = await start(ledger, sync_source)
    old = claim_once(config, hint)
    assert old is not None
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.sync_work SET lease_until=clock_timestamp()-interval '1 second' WHERE run_id=:run"
            ),
            {"run": hint.run_id},
        )
    assert await execute_page(config, hint, vault, pages) == "more"
    engine = database(config)
    try:
        with pytest.raises(DBAPIError), engine.begin() as db:
            db.execute(
                text(
                    "SELECT worker.sync_commit(:principal,:tenant,:run,:lease,0,CAST(:page AS jsonb),:cursor,:request,NULL,true)"
                ),
                {
                    "principal": config.principal_id,
                    "tenant": hint.tenant_id,
                    "run": hint.run_id,
                    "lease": old.lease,
                    "page": json.dumps({"accepted": [], "issues": []}),
                    "cursor": vault.seal(old, None),
                    "request": initial_sync.cursor_digest(None),
                },
            )
    finally:
        engine.dispose()

    @asynccontextmanager
    async def failed(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                raise TimeoutError("synthetic_interrupted_page")

        yield Reader()

    with pytest.raises(TransientFailure):
        await execute_page(config, hint, vault, failed)
    assert tuple(counts(migration_engine, hint)) == (1, 1, 1, 1)
    assert await execute_page(config, hint, vault, pages) == "idle"  # Persisted retry cooldown.
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.sync_work SET not_before=clock_timestamp()-interval '1 second' WHERE run_id=:run"
            ),
            {"run": hint.run_id},
        )
        db.execute(
            text(
                "UPDATE app.sync_source_cooldowns SET not_before=clock_timestamp()-interval '1 second' WHERE tenant_id=:tenant"
            ),
            {"tenant": hint.tenant_id},
        )
        db.execute(
            text(
                "UPDATE app.sync_provider_cooldowns SET not_before=clock_timestamp()-interval '1 second' WHERE tenant_id=:tenant"
            ),
            {"tenant": hint.tenant_id},
        )
    assert await execute_page(config, hint, vault, pages) == "complete"
    assert tuple(counts(migration_engine, hint)) == (2, 2, 2, 1)


@pytest.mark.parametrize("point", ["schedule", "start", "commit", "regrant"])
async def test_current_consent_at_schedule_start_commit_and_regrant(
    sync_source, ledger, migration_engine, point
):
    _, config, vault = sync_source

    async def revoke():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            for consent in await privacy.list_consents(context, limit=100):
                if consent.workspace_id == ledger[3].id and consent.purpose == "financial_data":
                    await privacy.revoke(context, consent.id)

    if point == "schedule":
        await revoke()
        with pytest.raises(DBAPIError):
            await start(ledger, sync_source)
        return
    hint = await start(ledger, sync_source)
    if point in {"start", "regrant"}:
        await revoke()
        if point == "regrant":
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await privacy.grant(context, ledger[3].id, "financial_data", "phase0-synthetic-v1")
        assert await execute_page(config, hint, vault, pages) == "idle"
    else:

        @asynccontextmanager
        async def revoked(claim):
            class Reader:
                async def fetch(self, scope, cursor):
                    await revoke()
                    return BankPage((record(scope),), None)

            yield Reader()

        with pytest.raises(TerminalFailure):
            await execute_page(config, hint, vault, revoked)
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)


async def test_owner_cross_tenant_principal_and_direct_dml_denied(
    sync_source, ledger, second_tenant, migration_engine
):
    binding, config, vault = sync_source
    hint = await start(ledger, sync_source)
    for factory, actor in [(ledger[0], ledger[2]), (second_tenant[0], ledger[1])]:
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, actor) as context:
                await initial_sync.schedule(
                    context, binding, config.principal_id, "initial", uuid4()
                )
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, actor) as context:
                await initial_sync.status(context, hint.run_id)
    with pytest.raises(TerminalFailure):
        claim_once(replace(config, principal_id=uuid4()), hint)
    with pytest.raises(TerminalFailure):
        claim_once(config, hint.model_copy(update={"tenant_id": uuid4()}))
    engine = database(config)
    try:
        for query in [
            "SELECT * FROM app.sync_work",
            "SELECT * FROM app.sync_observations",
            "SELECT worker.sync_access(NULL,NULL,NULL)",
            "SELECT app.finance_import_pre_lifecycle(NULL,NULL,'forbidden',0,'{}'::jsonb)",
            "SET ROLE fincopilot_app",
        ]:
            with pytest.raises(DBAPIError), engine.begin() as db:
                db.execute(text(query))
        with pytest.raises(DBAPIError), engine.begin() as db:
            db.execute(
                text(
                    'SELECT worker.sync_commit(:principal,:tenant,:run,NULL,0,\'{"accepted":[],"issues":[]}\'::jsonb,:cursor,:request,NULL,true)'
                ),
                {
                    "principal": config.principal_id,
                    "tenant": hint.tenant_id,
                    "run": hint.run_id,
                    "cursor": bytes(32),
                    "request": initial_sync.cursor_digest(None),
                },
            )
    finally:
        engine.dispose()
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)
    with migration_engine.connect() as db:
        account = db.execute(
            text("SELECT account_id FROM app.account_external_refs WHERE binding_id=:id LIMIT 1"),
            {"id": binding},
        ).scalar_one()
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "unified", None)
            await finance.import_transaction(
                context, scope, account, "forbidden_legacy_sandbox_import", source_facts()
            )
    assert await execute_page(config, hint, vault, pages) == "more"


@pytest.mark.parametrize(
    "changed",
    [
        "binding",
        "profile",
        "configuration",
        "context",
        "disconnect",
        "namespace",
        "tenant",
        "membership",
        "principal",
    ],
)
async def test_source_generation_lifecycle_and_identity_changes_cancel_stale_work(
    sync_source, ledger, migration_engine, changed
):
    binding, config, vault = sync_source
    hint = await start(ledger, sync_source)
    if changed == "disconnect":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            selected = (
                await context.session.execute(
                    text("SELECT connection_id FROM app.provider_source_bindings WHERE id=:id"),
                    {"id": binding},
                )
            ).scalar_one()
            view = await connection_lifecycle.current(context, selected)
            await connection_lifecycle.disconnect(
                context,
                selected,
                connection_lifecycle.LifecycleAction(
                    expected_revision=view.revision, request_id=uuid4()
                ),
            )
    else:
        statements = {
            "binding": "UPDATE app.provider_source_bindings SET status='revoked',generation=generation+1 WHERE id=:binding",
            "profile": "UPDATE app.provider_profiles SET generation=generation+1 WHERE id=(SELECT profile_id FROM app.provider_source_bindings WHERE id=:binding)",
            "configuration": "UPDATE app.provider_configurations SET generation=generation+1 WHERE id=(SELECT configuration_id FROM app.provider_source_bindings WHERE id=:binding)",
            "context": "UPDATE app.provider_profile_contexts SET state='revoked',generation=generation+1 WHERE profile_id=(SELECT profile_id FROM app.provider_source_bindings WHERE id=:binding)",
            "namespace": "UPDATE app.provider_namespaces SET status='revoked' WHERE tenant_id=:tenant AND provider='quiltt'",
            "tenant": "UPDATE app.tenants SET status='suspended' WHERE id=:tenant",
            "membership": "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:tenant AND user_id=:actor",
            "principal": "UPDATE worker.principals SET status='revoked' WHERE id=:principal",
        }
        with migration_engine.begin() as db:
            db.execute(
                text(statements[changed]),
                {
                    "binding": binding,
                    "tenant": hint.tenant_id,
                    "actor": ledger[1].id,
                    "principal": config.principal_id,
                },
            )
    if changed == "principal":
        with pytest.raises(TerminalFailure):
            await execute_page(config, hint, vault, pages)
    else:
        assert await execute_page(config, hint, vault, pages) == "idle"
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)


async def test_retry_after_is_durable_and_does_not_advance_source_checkpoint(
    sync_source, ledger, migration_engine
):
    _, config, vault = sync_source
    hint = await start(ledger, sync_source)

    @asynccontextmanager
    async def limited(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                raise QuilttFailure(ErrorCode.UNAVAILABLE, 37)

        yield Reader()

    with pytest.raises(TransientFailure):
        await execute_page(config, hint, vault, limited)
    with migration_engine.connect() as db:
        remaining = db.execute(
            text(
                "SELECT extract(epoch FROM not_before-clock_timestamp()) FROM app.sync_work WHERE run_id=:run"
            ),
            {"run": hint.run_id},
        ).scalar_one()
        assert remaining > 35
    assert await execute_page(config, hint, vault, pages) == "idle"
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)


async def test_existing_mock_port_uses_same_writer_without_rescaling_or_currency_merge(
    ledger, service, migration_engine
):
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        row = (
            await context.session.execute(
                text("SELECT id,configuration_ref FROM app.provider_namespaces WHERE id=:id"),
                {"id": factory.kw["info"]["namespace_id"]},
            )
        ).one()
    provider_context = ProviderContext(
        NamespaceIdentity(workspace.tenant_id, row.id, "mock", "synthetic", row.configuration_ref),
        actor.id,
    )
    port = MockProvider(MockScenario(enrichment_unavailable=True))
    profile = await port.create_profile(provider_context)
    upstream = (await port.create_connection_session(provider_context, "initial_sync")).connection
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        connection = await finance.create_connection(
            context, scope, workspace.id, upstream.external_id, namespace_id=row.id
        )
        cash = await finance.create_account(
            context,
            scope,
            workspace.id,
            connection.id,
            AccountInput("cash", "Synthetic cash", "USD", 2),
        )
        euro = await finance.create_account(
            context,
            scope,
            workspace.id,
            connection.id,
            AccountInput("euro", "Synthetic euro", "EUR", 2),
        )
    cfg, local_profile, binding = uuid4(), uuid4(), uuid4()
    values = {
        "tenant": workspace.tenant_id,
        "workspace": workspace.id,
        "actor": actor.id,
        "configuration": cfg,
        "profile": local_profile,
        "binding": binding,
        "connection": connection.id,
        "reference": row.configuration_ref,
        "external_profile": profile.external_id,
        "external_connection": upstream.external_id,
        "proof": "a" * 64,
    }
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.provider_configurations(id,tenant_id,adapter,environment,configuration_ref,status) VALUES(:configuration,:tenant,'mock','synthetic',:reference,'active')"
            ),
            values,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_profiles(id,tenant_id,configuration_id,authorized_user_id,external_id) VALUES(:profile,:tenant,:configuration,:actor,:external_profile)"
            ),
            values,
        )
        db.execute(
            text(
                "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id,status,proof_digest) VALUES(:binding,:tenant,:workspace,:connection,:configuration,:profile,:external_connection,'verified',:proof)"
            ),
            values,
        )
        for account, external in [(cash, "cash"), (euro, "euro")]:
            db.execute(
                text(
                    "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) VALUES(:tenant,:workspace,:connection,:binding,:account,:external,:proof)"
                ),
                {**values, "account": account.id, "external": external},
            )
    config = service[0]
    selected = (binding, config, CursorVault(bytes(range(32))))

    @asynccontextmanager
    async def reader(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                page = await port.sync_transactions(
                    provider_context, SyncRequest(upstream.external_id, PageRequest(1, cursor))
                )
                return BankPage(page.transactions, page.next_page)

        yield Reader()

    try:
        hint = await start(ledger, selected)
        assert await execute_page(config, hint, selected[2], reader) == "more"
        assert await execute_page(config, hint, selected[2], reader) == "more"
        assert await execute_page(config, hint, selected[2], reader) == "complete"
        assert tuple(counts(migration_engine, hint)) == (3, 3, 3, 0)
        with migration_engine.connect() as db:
            rows = db.execute(
                text(
                    "SELECT currency,amount_minor,source_amount_minor,source_sign FROM app.transaction_versions WHERE source_workspace_id=:workspace ORDER BY currency,amount_minor"
                ),
                {"workspace": workspace.id},
            ).all()
            assert [tuple(r) for r in rows] == [
                ("EUR", -3300, 3300, "debit_positive"),
                ("USD", -120000, -120000, "debit_negative"),
                ("USD", 1500, 1500, "debit_negative"),
            ]
        first = (
            await port.sync_transactions(
                provider_context, SyncRequest(upstream.external_id, PageRequest(1))
            )
        ).transactions[0]
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            # The legacy gateway and paged worker share the same exact scoped bank key.
            original = await finance.import_transaction(
                context, scope, cash.id, first.external_id, first.facts
            )
            assert original.external_id == first.external_id
            legacy = await finance.import_transaction(
                context, scope, cash.id, "legacy_unmapped_source", first.facts
            )
        shadow = uuid4()
        shadow_values = {**values, "shadow": shadow, "account": cash.id}
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id,status,proof_digest) VALUES(:shadow,:tenant,:workspace,:connection,:configuration,:profile,'synthetic_shadow','verified',:proof)"
                ),
                shadow_values,
            )
            db.execute(
                text(
                    "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) VALUES(:tenant,:workspace,:connection,:shadow,:account,'cash_shadow',:proof)"
                ),
                shadow_values,
            )
        shadow_selected = (shadow, config, selected[2])

        @asynccontextmanager
        async def alias_reader(claim):
            class Reader:
                async def fetch(self, scope, cursor):
                    return BankPage(
                        (
                            ProviderTransaction(
                                "cash_shadow", "synthetic_proved_alias", first.facts
                            ),
                        ),
                        None,
                    )

            yield Reader()

        missing = await start(ledger, shadow_selected)
        assert await execute_page(config, missing, selected[2], alias_reader) == "complete"
        assert tuple(counts(migration_engine, missing)) == (1, 1, 0, 1)
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.transaction_external_refs(tenant_id,workspace_id,account_id,binding_id,transaction_id,external_id,proof_digest) VALUES(:tenant,:workspace,:account,:binding,:transaction,:external,:proof)"
                ),
                {
                    **values,
                    "binding": shadow,
                    "account": cash.id,
                    "transaction": legacy.id,
                    "external": "synthetic_proved_alias",
                },
            )
        proved = await start(ledger, shadow_selected)
        # Introducing an explicit identical banking route must not invalidate work.
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.provider_route_revisions(tenant_id,workspace_id,binding_id,account_id,revision,accounts_binding_id,balances_binding_id,transactions_binding_id,enrichment_mode) VALUES(:tenant,:workspace,:binding,:account,1,:binding,:binding,:shadow,'none')"
                ),
                shadow_values,
            )
        assert await execute_page(config, proved, selected[2], alias_reader) == "complete"
        assert tuple(counts(migration_engine, proved)) == (1, 1, 1, 0)
        with migration_engine.connect() as db:
            row = db.execute(
                text(
                    "SELECT transaction_id,source_effect FROM app.sync_observations WHERE run_id=:id"
                ),
                {"id": proved.run_id},
            ).one()
            assert tuple(row) == (legacy.id, "unchanged")
            assert (
                db.execute(
                    text(
                        "SELECT count(*) FROM app.transactions WHERE source_workspace_id=:workspace"
                    ),
                    {"workspace": workspace.id},
                ).scalar_one()
                == 4
            )
        # A separately selected banking binding is never silently overridden.
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.provider_route_revisions(tenant_id,workspace_id,binding_id,account_id,revision,accounts_binding_id,balances_binding_id,transactions_binding_id,enrichment_mode) VALUES(:tenant,:workspace,:binding,:account,2,:binding,:binding,:binding,'none')"
                ),
                {**values, "shadow": shadow, "account": cash.id},
            )
        with pytest.raises(DBAPIError):
            await start(ledger, shadow_selected)
    finally:
        clear_sync_metadata(migration_engine, workspace.tenant_id)
        with migration_engine.begin() as db:
            for table in [
                "provider_route_revisions",
                "account_external_refs",
                "provider_source_bindings",
                "provider_profiles",
                "provider_configurations",
            ]:
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": workspace.tenant_id},
                )


async def test_same_source_schedules_and_deliveries_are_serialized(
    sync_source, ledger, migration_engine
):
    results = await asyncio.gather(
        start(ledger, sync_source), start(ledger, sync_source), return_exceptions=True
    )
    hints = [value for value in results if isinstance(value, SyncHint)]
    assert len(hints) == 1 and sum(isinstance(value, DBAPIError) for value in results) == 1
    _, config, vault = sync_source

    @asynccontextmanager
    async def delayed(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                await asyncio.sleep(0.1)
                return BankPage((record(scope),), None)

        yield Reader()

    outcomes = await asyncio.gather(
        *(execute_page(config, hints[0], vault, delayed) for _ in range(2))
    )
    assert sorted(outcomes) == ["complete", "idle"] and tuple(
        counts(migration_engine, hints[0])
    ) == (1, 1, 1, 0)


async def test_unordered_history_and_incomplete_snapshots_preserve_confirmed_state(
    sync_source, ledger, migration_engine
):
    _, config, vault = sync_source

    @asynccontextmanager
    async def one(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                return BankPage((record(scope, amount="-10.00"),), None)

        yield Reader()

    hint = await start(ledger, sync_source)
    await execute_page(config, hint, vault, one)
    with migration_engine.connect() as db:
        transaction = db.execute(
            text("SELECT transaction_id FROM app.sync_observations WHERE run_id=:run"),
            {"run": hint.run_id},
        ).scalar_one()
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.classify(
            context,
            scope,
            transaction,
            1,
            0,
            ClassificationInput("business", "User reviewed", "expense"),
        )
        await finance.finalize_allocations(
            context,
            scope,
            transaction,
            1,
            0,
            (Allocation(ledger[4].id, Money(-1000, "USD", 2), "business"),),
        )

    @asynccontextmanager
    async def old(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                return BankPage((record(scope, amount="-9.00"),), None)

        yield Reader()

    historical = await start(ledger, sync_source, "historical")
    await execute_page(config, historical, vault, old)
    assert tuple(counts(migration_engine, historical)) == (1, 1, 0, 1)

    @asynccontextmanager
    async def empty(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                return BankPage((), None)

        yield Reader()

    await execute_page(config, await start(ledger, sync_source), vault, empty)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        current = await finance.get_transaction(context, scope, transaction)
        assert current.facts.normalized().amount_minor == -1000 and current.source_revision == 1
        assert current.allocation_revision == 1 and current.classification_revision == 1


async def test_verified_historical_wakeup_real_broker_crash_and_duplicate_recovery(
    sync_source, ledger, inbox, migration_engine, tmp_path
):
    _, config, vault = sync_source
    old_gateway, endpoint, notice, _ = inbox
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.webhook_subscriptions SET worker_principal_id=:principal,generation=generation+1 WHERE id=:id"
            ),
            {"principal": config.principal_id, "id": endpoint.id},
        )
    endpoint = endpoint.model_copy(update={"generation": 2})
    gateway = WebhookGateway(old_gateway.factory, WebhookConfig(endpoints=(endpoint,)))
    await gateway.receive(
        endpoint,
        (notice.model_copy(update={"event_type": "connection.synced.successful.historical"}),),
    )
    collected = Capture()
    await gateway.dispatch_once(endpoint, collected)
    assert execute_hint(config, collected.hints[0]) == "ready"
    app = create_sync_worker(config, vault, pages, kind="historical")
    engine = database(config)
    try:
        with engine.begin() as db:
            assert (
                db.execute(
                    text("SELECT worker.sync_seed(:principal,:tenant,'initial')"),
                    {"principal": config.principal_id, "tenant": ledger[3].tenant_id},
                ).scalar_one()
                == 0
            )
    finally:
        engine.dispose()
    assert dispatch_pending(app, config, ledger[3].tenant_id, "historical") == 1
    with migration_engine.connect() as db:
        run = db.execute(
            text("SELECT id FROM app.sync_runs WHERE tenant_id=:tenant"),
            {"tenant": ledger[3].tenant_id},
        ).scalar_one()
    hint = SyncHint(tenant_id=ledger[3].tenant_id, run_id=run, kind="historical")
    app.sync_publish(hint)
    marker = tmp_path / "committed-before-ack.marker"
    log = tmp_path / "initial-history-worker.log"
    descriptor = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("initial_sync_probe.py"))],
            env={
                **os.environ,
                "FINCOPILOT_WORKER_PRINCIPAL_ID": str(config.principal_id),
                "FINCOPILOT_WORKER_INSTANCE_ID": config.instance_id,
                "P111_TEST_CRASH": "1",
                "P111_TEST_MARKER": str(marker),
            },
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    try:

        def completed():
            with migration_engine.connect() as db:
                return (
                    db.execute(
                        text("SELECT status FROM app.sync_runs WHERE id=:id"), {"id": run}
                    ).scalar_one()
                    == "complete"
                )

        until(completed)
        assert marker.exists() and tuple(counts(migration_engine, hint)) == (2, 2, 2, 0)
        app.sync_publish(hint)
        assert await execute_page(config, hint, vault, pages) == "idle"
        assert tuple(counts(migration_engine, hint)) == (2, 2, 2, 0)
        assert dispatch_pending(app, config, ledger[3].tenant_id, "historical") == 0
        with migration_engine.begin() as db:
            for query in [
                "UPDATE app.sync_work SET active=true WHERE run_id=:run",
                "UPDATE app.sync_work SET source_proof='{}'::jsonb WHERE run_id=:run",
                "UPDATE app.sync_observations SET description='rewritten' WHERE run_id=:run",
            ]:
                with pytest.raises(DBAPIError), db.begin_nested():
                    db.execute(text(query), {"run": run})
    finally:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        with app.connection_for_write() as connection:
            for queue in app.conf.task_queues:
                queue.bind(connection.channel()).purge()
        app.close()


async def test_corrupt_page_rolls_back_facts_metadata_checkpoint_and_outbox(
    sync_source, ledger, migration_engine
):
    _, config, vault = sync_source
    hint = await start(ledger, sync_source)
    claim = claim_once(config, hint)
    payload = initial_sync.normalized_page(
        claim,
        BankPage((record(claim),), None),
        datetime.now(timezone.utc),
    )
    payload["accepted"][0]["position"] = 100  # Late metadata constraint after canonical writer.
    engine = database(config)
    try:
        with pytest.raises(DBAPIError), engine.begin() as db:
            db.execute(
                text(
                    'SELECT worker.sync_commit(:principal,:tenant,:run,:lease,0,\'{"accepted":[],"issues":[]}\'::jsonb,:cursor,:request,NULL,true)'
                ),
                {
                    "principal": config.principal_id,
                    "tenant": hint.tenant_id,
                    "run": hint.run_id,
                    "lease": claim.lease,
                    "cursor": vault.seal(claim, None),
                    "request": initial_sync.cursor_digest("wrong_request"),
                },
            )
        with pytest.raises(DBAPIError), engine.begin() as db:
            db.execute(
                text(
                    "SELECT worker.sync_commit(:principal,:tenant,:run,:lease,0,CAST(:page AS jsonb),:cursor,:request,NULL,true)"
                ),
                {
                    "principal": config.principal_id,
                    "tenant": hint.tenant_id,
                    "run": hint.run_id,
                    "lease": claim.lease,
                    "page": json.dumps(payload, default=lambda value: value.isoformat()),
                    "cursor": vault.seal(claim, None),
                    "request": initial_sync.cursor_digest(None),
                },
            )
    finally:
        engine.dispose()
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.transactions WHERE account_id=:account"),
                {"account": claim.accounts[0].id},
            ).scalar_one()
            == 0
        )
