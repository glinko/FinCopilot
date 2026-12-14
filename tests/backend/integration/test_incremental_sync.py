"""Actual scoped PostgreSQL and broker recovery; fictional bank records only."""

import json
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import incremental_sync, initial_sync, privacy
from fincopilot_api.initial_sync import BankPage, SyncHint, claim_once
from fincopilot_api.providers.contracts import ErrorCode
from fincopilot_api.providers.quiltt import QuilttFailure
from fincopilot_api.providers.webhooks import WebhookConfig, WebhookGateway
from fincopilot_api.worker.initial_sync import create_sync_worker, dispatch_pending
from fincopilot_api.worker.store import TransientFailure, database
from fincopilot_api.worker.webhooks import execute_hint
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_financial_tenants import second_tenant as second_tenant
from test_initial_sync import counts, execute_page, record, start
from test_initial_sync import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import service as service
from test_initial_sync import source as source
from test_initial_sync import sync_source as sync_source
from test_webhook_inbox import Capture
from test_webhook_inbox import inbox as inbox
from test_workers import until

pytestmark = pytest.mark.integration


@pytest.fixture
async def polling(sync_source, ledger, migration_engine):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        policy = await incremental_sync.enroll(
            context, sync_source[0], sync_source[1].principal_id, uuid4(), interval_seconds=60
        )
    try:
        yield policy
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.sync_polling_policies WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )


def tick(selected, tenant):
    engine = database(selected[1])
    try:
        with engine.begin() as db:
            return db.execute(
                text("SELECT worker.incremental_poll(:principal,:tenant)"),
                {"principal": selected[1].principal_id, "tenant": tenant},
            ).scalar_one()
    finally:
        engine.dispose()


async def view(ledger, policy):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await incremental_sync.status(context, policy)


async def intent(ledger, policy, key=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await incremental_sync.request(context, policy, key or uuid4())


def hint(ledger, state):
    return SyncHint(
        tenant_id=ledger[3].tenant_id, run_id=UUID(state["active_run"]), kind="incremental"
    )


def available(*identities, amount="-10.00"):
    @asynccontextmanager
    async def factory(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                assert cursor is None  # Every snapshot begins afresh, not at an older list cursor.
                return BankPage(tuple(record(scope, name, amount) for name in identities), None)

        yield Reader()

    return factory


def advance_test_clock(engine, tenant):
    with engine.begin() as db:
        for table in ["sync_work", "sync_source_cooldowns", "sync_provider_cooldowns"]:
            db.execute(
                text(
                    f"UPDATE app.{table} SET not_before=clock_timestamp()-interval '1 second' WHERE tenant_id=:tenant"
                ),
                {"tenant": tenant},
            )


async def test_lost_notification_periodic_snapshot_recovers_available_changes(
    polling, sync_source, ledger, migration_engine
):
    tenant = ledger[3].tenant_id
    assert tick(sync_source, tenant) == 1
    first = hint(ledger, await view(ledger, polling))
    assert (
        await execute_page(sync_source[1], first, sync_source[2], available("first")) == "complete"
    )
    assert tick(sync_source, tenant) == 0
    done = await view(ledger, polling)
    assert done["requested"] == done["completed"] == 1 and done["active_run"] is None
    assert done["mode"] == "overlapping_snapshot" and not done["provider_refresh_supported"]
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.sync_polling_policies SET next_due=clock_timestamp()-interval '1 second' WHERE id=:id"
            ),
            {"id": polling},
        )
    assert tick(sync_source, tenant) == 1  # No webhook exists.
    second = hint(ledger, await view(ledger, polling))
    assert second.run_id != first.run_id
    assert (
        await execute_page(
            sync_source[1], second, sync_source[2], available("first", "missed_notification")
        )
        == "complete"
    )
    assert tick(sync_source, tenant) == 0
    assert (await view(ledger, polling))["completed"] == 2
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND provider='quiltt'"
                ),
                {"tenant": tenant},
            ).scalar_one()
            == 2
        )
        assert (
            db.execute(
                text("SELECT created_count FROM app.sync_work WHERE run_id=:run"),
                {"run": second.run_id},
            ).scalar_one()
            == 1
        )


async def test_inflight_requests_coalesce_without_crossing_captured_barrier(
    polling, sync_source, ledger
):
    assert tick(sync_source, ledger[3].tenant_id) == 1
    first = hint(ledger, await view(ledger, polling))
    key = uuid4()

    @asynccontextmanager
    async def concurrent(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                assert await intent(ledger, polling, key) == 2
                assert await intent(ledger, polling, key) == 2
                assert await intent(ledger, polling) == 3
                return BankPage((record(scope, "stable"),), None)

        yield Reader()

    assert await execute_page(sync_source[1], first, sync_source[2], concurrent) == "complete"
    assert tick(sync_source, ledger[3].tenant_id) == 1
    state = await view(ledger, polling)
    assert state["completed"] == 1 and state["requested"] == state["active_target"] == 3
    second = hint(ledger, state)
    assert (
        await execute_page(
            sync_source[1],
            second,
            sync_source[2],
            available("stable", amount="-9007199254740993.01"),
        )
        == "complete"
    )
    assert tick(sync_source, ledger[3].tenant_id) == 0
    assert (await view(ledger, polling))["completed"] == 3


async def test_initial_import_delays_but_does_not_drop_incremental_request(
    polling, sync_source, ledger
):
    first = await start(ledger, sync_source)
    assert tick(sync_source, ledger[3].tenant_id) == 0
    state = await view(ledger, polling)
    assert state["active_run"] is None and state["requested"] == 1 and state["completed"] == 0
    assert (
        await execute_page(sync_source[1], first, sync_source[2], available("stable")) == "complete"
    )
    assert tick(sync_source, ledger[3].tenant_id) == 1
    second = hint(ledger, await view(ledger, polling))
    assert (
        await execute_page(sync_source[1], second, sync_source[2], available("stable"))
        == "complete"
    )
    tick(sync_source, ledger[3].tenant_id)
    assert (await view(ledger, polling))["completed"] == 1


async def test_retry_after_survives_stop_new_run_and_other_binding(
    polling, sync_source, ledger, migration_engine
):
    tenant = ledger[3].tenant_id
    tick(sync_source, tenant)
    current = hint(ledger, await view(ledger, polling))

    @asynccontextmanager
    async def limited(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                raise QuilttFailure(ErrorCode.UNAVAILABLE, 37)

        yield Reader()

    with pytest.raises(TransientFailure):
        await execute_page(sync_source[1], current, sync_source[2], limited)
    state = await view(ledger, polling)
    assert state["completed"] == 0 and state["not_before"] is not None
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT extract(epoch FROM not_before-clock_timestamp()) FROM app.sync_provider_cooldowns WHERE tenant_id=:tenant"
                ),
                {"tenant": tenant},
            ).scalar_one()
            > 35
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await incremental_sync.stop(context, polling)
    other = uuid4()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,profile_id,configuration_id,external_connection_id,connectivity_origin,status,proof_digest) SELECT :other,tenant_id,workspace_id,connection_id,profile_id,configuration_id,'conn_synthetic_other',connectivity_origin,'verified',proof_digest FROM app.provider_source_bindings WHERE id=:binding"
            ),
            {"other": other, "binding": sync_source[0]},
        )
        db.execute(
            text(
                "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) SELECT tenant_id,workspace_id,connection_id,:other,account_id,'acct_synthetic_other',proof_digest FROM app.account_external_refs WHERE binding_id=:binding LIMIT 1"
            ),
            {"other": other, "binding": sync_source[0]},
        )
    next_run = await start(ledger, (other, sync_source[1], sync_source[2]))
    assert (
        claim_once(sync_source[1], next_run) is None
    )  # Configuration-wide cooldown, not just binding.
    advance_test_clock(migration_engine, tenant)
    assert claim_once(sync_source[1], next_run) is not None


async def test_circuit_and_retry_exhaustion_require_explicit_new_policy(
    polling, sync_source, ledger, migration_engine
):
    tenant = ledger[3].tenant_id
    tick(sync_source, tenant)
    current = hint(ledger, await view(ledger, polling))
    calls = []

    @asynccontextmanager
    async def failure(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                calls.append(1)
                raise TimeoutError

        yield Reader()

    for _ in range(5):
        advance_test_clock(migration_engine, tenant)
        with pytest.raises(TransientFailure):
            await execute_page(sync_source[1], current, sync_source[2], failure)
    assert await execute_page(sync_source[1], current, sync_source[2], failure) == "idle"
    tick(sync_source, tenant)
    assert len(calls) == 5 and not (await view(ledger, polling))["enabled"]
    with pytest.raises(DBAPIError):
        await intent(ledger, polling)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        fresh = await incremental_sync.enroll(
            context, sync_source[0], sync_source[1].principal_id, uuid4(), interval_seconds=60
        )
    tick(sync_source, tenant)
    assert (await view(ledger, fresh))["active_run"] is None
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT extract(epoch FROM not_before-clock_timestamp()) FROM app.sync_provider_cooldowns WHERE tenant_id=:tenant"
                ),
                {"tenant": tenant},
            ).scalar_one()
            > 295
        )


@pytest.mark.parametrize("changed", ["consent", "configuration", "principal"])
async def test_revoked_polling_authority_cannot_resume(
    polling, sync_source, ledger, migration_engine, changed
):
    await intent(ledger, polling)
    if changed == "consent":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            for consent in await privacy.list_consents(context, limit=100):
                if consent.workspace_id == ledger[3].id and consent.purpose == "financial_data":
                    await privacy.revoke(context, consent.id)
    else:
        with migration_engine.begin() as db:
            if changed == "configuration":
                db.execute(
                    text(
                        "UPDATE app.provider_configurations SET generation=generation+1 WHERE tenant_id=:tenant AND adapter='quiltt'"
                    ),
                    {"tenant": ledger[3].tenant_id},
                )
            else:
                db.execute(
                    text("UPDATE worker.principals SET status='revoked' WHERE id=:id"),
                    {"id": sync_source[1].principal_id},
                )
    if changed == "principal":
        with pytest.raises(DBAPIError):
            tick(sync_source, ledger[3].tenant_id)
    else:
        assert tick(sync_source, ledger[3].tenant_id) == 0
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.sync_runs WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            ).scalar_one()
            == 0
        )
    if changed == "consent":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await privacy.grant(context, ledger[3].id, "financial_data", "phase0-synthetic-v1")
        with pytest.raises(DBAPIError):
            await intent(ledger, polling)


async def test_polling_owner_tenant_principal_and_private_writers_denied(
    polling, sync_source, ledger, second_tenant
):
    with pytest.raises(DBAPIError):
        async with tenant_transaction(second_tenant[0], ledger[1]) as context:
            await incremental_sync.request(context, polling, uuid4())
    with pytest.raises(DBAPIError):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await incremental_sync.status(context, polling)
    for query in [
        "SELECT * FROM app.sync_polling_policies",
        "SELECT app.sync_refresh_record(:id,:key,'scheduled')",
    ]:
        with pytest.raises(DBAPIError):
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(query), {"id": polling, "key": uuid4()})
    engine = database(sync_source[1])
    try:
        for query, principal, tenant in [
            ("SELECT worker.incremental_poll(:principal,:tenant)", uuid4(), ledger[3].tenant_id),
            (
                "SELECT worker.incremental_poll(:principal,:tenant)",
                sync_source[1].principal_id,
                second_tenant[1].tenant_id,
            ),
            (
                "SELECT * FROM app.sync_provider_cooldowns",
                sync_source[1].principal_id,
                ledger[3].tenant_id,
            ),
            (
                "SELECT worker.sync_claim_pre_incremental(:principal,:tenant,:id)",
                sync_source[1].principal_id,
                ledger[3].tenant_id,
            ),
        ]:
            with pytest.raises(DBAPIError), engine.begin() as db:
                db.execute(text(query), {"principal": principal, "tenant": tenant, "id": uuid4()})
    finally:
        engine.dispose()


async def test_page_failure_keeps_poll_barrier_checkpoint_and_circuit_state(
    polling, sync_source, ledger, migration_engine
):
    tick(sync_source, ledger[3].tenant_id)
    current = hint(ledger, await view(ledger, polling))
    claim = claim_once(sync_source[1], current)
    payload = initial_sync.normalized_page(
        claim, BankPage((record(claim),), None), datetime.now(timezone.utc)
    )
    payload["accepted"][0]["position"] = 100
    engine = database(sync_source[1])
    try:
        with pytest.raises(DBAPIError), engine.begin() as db:
            db.execute(
                text(
                    "SELECT worker.sync_commit(:principal,:tenant,:run,:lease,0,CAST(:page AS jsonb),:cursor,:request,NULL,true)"
                ),
                {
                    "principal": sync_source[1].principal_id,
                    "tenant": current.tenant_id,
                    "run": current.run_id,
                    "lease": claim.lease,
                    "page": json.dumps(payload, default=lambda v: v.isoformat()),
                    "cursor": sync_source[2].seal(claim, None),
                    "request": initial_sync.cursor_digest(None),
                },
            )
    finally:
        engine.dispose()
    assert tuple(counts(migration_engine, current)) == (0, 0, 0, 0)
    assert (await view(ledger, polling))["completed"] == 0


async def test_unordered_changed_snapshot_is_gap_not_stale_overwrite(
    polling, sync_source, ledger, migration_engine
):
    tick(sync_source, ledger[3].tenant_id)
    first = hint(ledger, await view(ledger, polling))
    await execute_page(sync_source[1], first, sync_source[2], available("same", amount="-10.00"))
    tick(sync_source, ledger[3].tenant_id)
    await intent(ledger, polling)
    tick(sync_source, ledger[3].tenant_id)
    second = hint(ledger, await view(ledger, polling))
    await execute_page(sync_source[1], second, sync_source[2], available("same", amount="-20.00"))
    tick(sync_source, ledger[3].tenant_id)
    assert tuple(counts(migration_engine, second)) == (1, 1, 0, 1)
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT amount_minor FROM app.transaction_versions WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            ).scalar_one()
            == -1000
        )
        assert (
            db.execute(
                text("SELECT reason FROM app.sync_issues WHERE run_id=:id"), {"id": second.run_id}
            ).scalar_one()
            == "source_revision_requires_reconciliation"
        )


async def test_generic_verified_notice_real_broker_crash_and_duplicate_recovery(
    polling, sync_source, ledger, inbox, migration_engine, tmp_path
):
    old_gateway, endpoint, notice, _ = inbox
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.webhook_subscriptions SET worker_principal_id=:principal,generation=generation+1 WHERE id=:id"
            ),
            {"principal": sync_source[1].principal_id, "id": endpoint.id},
        )
        db.execute(
            text(
                "UPDATE app.sync_polling_policies SET next_due=clock_timestamp()+interval '1 hour' WHERE id=:id"
            ),
            {"id": polling},
        )
    endpoint = endpoint.model_copy(update={"generation": 2})
    gateway = WebhookGateway(old_gateway.factory, WebhookConfig(endpoints=(endpoint,)))
    notice = notice.model_copy(
        update={"occurred_at": datetime.now(timezone.utc) - timedelta(days=1)}
    )
    await gateway.receive(endpoint, (notice,))
    captured = Capture()
    await gateway.dispatch_once(endpoint, captured)
    assert execute_hint(sync_source[1], captured.hints[0]) == "ready"
    app = create_sync_worker(
        sync_source[1], sync_source[2], available("unused"), kind="incremental"
    )
    assert dispatch_pending(app, sync_source[1], ledger[3].tenant_id, "incremental") == 1
    current = hint(ledger, await view(ledger, polling))
    app.sync_publish(current)
    marker = tmp_path / "incremental-committed-before-ack.marker"
    descriptor = os.open(
        tmp_path / "incremental-worker.log", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
    )
    with os.fdopen(descriptor, "wb") as output:
        process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("initial_sync_probe.py"))],
            env={
                **os.environ,
                "FINCOPILOT_WORKER_PRINCIPAL_ID": str(sync_source[1].principal_id),
                "FINCOPILOT_WORKER_INSTANCE_ID": sync_source[1].instance_id,
                "P111_TEST_KIND": "incremental",
                "P111_TEST_CRASH": "1",
                "P111_TEST_MARKER": str(marker),
            },
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    try:

        def complete():
            with migration_engine.connect() as db:
                return (
                    db.execute(
                        text("SELECT status FROM app.sync_runs WHERE id=:run"),
                        {"run": current.run_id},
                    ).scalar_one()
                    == "complete"
                )

        until(complete)
        assert marker.exists() and tuple(counts(migration_engine, current)) == (2, 2, 2, 0)
        assert dispatch_pending(app, sync_source[1], ledger[3].tenant_id, "incremental") == 0
        assert (await view(ledger, polling))["completed"] == 1
        await gateway.receive(endpoint, (notice,))
        assert dispatch_pending(app, sync_source[1], ledger[3].tenant_id, "incremental") == 0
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
