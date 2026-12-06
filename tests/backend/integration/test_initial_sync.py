"""Actual restricted PostgreSQL pages/leases/consent; synthetic bank facts only."""

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import connection_lifecycle, finance, initial_sync, privacy
from fincopilot_api.initial_sync import BankPage, CursorVault, SyncHint, claim_once, execute_page
from fincopilot_api.worker.store import TerminalFailure, TransientFailure, database
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import Allocation, ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_connection_lifecycle import source as source
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_sandbox_connector import sandbox as sandbox
from test_workers import service as service

pytestmark = pytest.mark.integration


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
                    "UPDATE app.transactions SET active_allocation_set_id=NULL WHERE id IN ("
                    + transactions
                    + ")"
                ),
                params,
            )
            for table in [
                "transaction_allocations",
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
    for factory, actor in [(ledger[0], ledger[2]), (second_tenant[0], second_tenant[1])]:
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
            "SET ROLE fincopilot_app",
        ]:
            with pytest.raises(DBAPIError), engine.begin() as db:
                db.execute(text(query))
    finally:
        engine.dispose()
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)
    assert await execute_page(config, hint, vault, pages) == "more"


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
            (Allocation(ledger[3].id, Money(-1000, "USD", 2), "business"),),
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
