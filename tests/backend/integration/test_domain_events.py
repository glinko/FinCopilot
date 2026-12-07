"""Transactional emission, bounded recovery and restricted real-broker receipts."""

import asyncio
import os
import subprocess
import sys
from dataclasses import replace
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, privacy
from fincopilot_api.domain_events import DomainEnvelope, EventDispatcher
from fincopilot_api.worker.events import EventPublisher, create_event_worker, execute_hint
from fincopilot_api.worker.store import TerminalFailure, database
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import Allocation, BalanceInput, ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_workers import service as service
from test_workers import until

pytestmark = pytest.mark.integration


class Capture:
    def __init__(self, failure=False):
        self.hints = []
        self.failure = failure

    async def publish(self, hint):
        self.hints.append(hint)
        if self.failure:
            raise RuntimeError("synthetic ambiguous publish")


@pytest.fixture
async def subscription(ledger, migration_engine):
    tenant, workspace = ledger[3].tenant_id, ledger[3].id
    principal, sub = uuid4(), uuid4()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:id,:tenant,'fincopilot_worker')"
            ),
            {"id": principal, "tenant": tenant},
        )
        db.execute(
            text(
                "INSERT INTO app.event_subscriptions(id,tenant_id,workspace_id,principal_id,enabled) VALUES(:id,:tenant,:workspace,:principal,true)"
            ),
            {"id": sub, "tenant": tenant, "workspace": workspace, "principal": principal},
        )
    try:
        yield EventDispatcher(ledger[0]), tenant, sub, principal
    finally:
        with migration_engine.begin() as db:
            db.execute(text("DELETE FROM app.event_subscriptions WHERE id=:id"), {"id": sub})
            db.execute(text("DELETE FROM worker.principals WHERE id=:id"), {"id": principal})


def rows(engine, tenant, aggregate=None):
    with engine.connect() as db:
        return (
            db.execute(
                text(
                    "SELECT id AS event_id,event_type,event_version,tenant_id,workspace_id,connection_id,aggregate_type,aggregate_id,aggregate_revision,correlation_id,purpose,authorization_proof,recorded_at AS occurred_at FROM app.event_outbox WHERE tenant_id=:tenant AND event_version=1 AND (CAST(:aggregate AS uuid) IS NULL OR aggregate_id=CAST(:aggregate AS uuid)) ORDER BY aggregate_revision"
                ),
                {"tenant": tenant, "aggregate": str(aggregate) if aggregate else None},
            )
            .mappings()
            .all()
        )


def deliveries(engine, sub):
    with engine.connect() as db:
        return db.execute(
            text(
                "SELECT event_id,state,attempts FROM app.event_deliveries WHERE subscription_id=:sub ORDER BY event_id"
            ),
            {"sub": sub},
        ).all()


def expire(engine, sub):
    with engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.event_deliveries SET lease_until=clock_timestamp()-interval '1 second' WHERE subscription_id=:sub AND state IN ('claimed','published')"
            ),
            {"sub": sub},
        )


async def dispatch(subscription, capture=None):
    gateway, tenant, sub, _ = subscription
    capture = capture or Capture()
    count = await gateway.dispatch_once(tenant, sub, 1, capture)
    return count, capture


async def test_atomic_rollback_idempotent_source_retry_and_strict_envelope(
    ledger, subscription, migration_engine
):
    tenant = subscription[1]
    initial = len(rows(migration_engine, tenant))
    with pytest.raises(RuntimeError):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "unified", None)
            await finance.import_transaction(context, scope, ledger[8].id, "rollback", facts(), 0)
            raise RuntimeError("synthetic rollback")
    assert len(rows(migration_engine, tenant)) == initial
    tx = await imported(ledger)
    assert len(rows(migration_engine, tenant, tx.id)) == 1
    await imported(ledger)
    events = rows(migration_engine, tenant, tx.id)
    assert len(events) == 1
    event = DomainEnvelope.model_validate(dict(events[0]))
    assert event.event_type == "transaction.created" and event.authorization_proof
    assert set(event.authorization_proof) == {"generation"}
    assert (await dispatch(subscription))[0] == 1


async def test_existing_financial_writers_emit_classification_allocation_balance_and_posting(
    ledger, subscription, migration_engine
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        tx = await finance.import_transaction(
            context, scope, ledger[8].id, "pending", replace(facts(), status="pending"), 0
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.import_transaction(context, scope, ledger[8].id, "pending", facts(), 1)
        await finance.classify(
            context,
            scope,
            tx.id,
            2,
            0,
            ClassificationInput(purpose="personal", economic_type="expense"),
        )
        await finance.finalize_allocations(
            context, scope, tx.id, 2, 0, (Allocation(ledger[3].id, Money(-120000, "USD", 2)),)
        )
        await finance.record_balance(
            context, scope, ledger[8].id, "observation", BalanceInput(Money(12345, "USD", 2), None)
        )
    events = rows(migration_engine, subscription[1], tx.id)
    types = {row["event_type"] for row in events}
    assert {
        "transaction.created",
        "transaction.updated",
        "transaction.posted",
        "transaction.classified",
        "transaction.allocated",
    } <= types
    assert "balance.updated" in {
        row["event_type"] for row in rows(migration_engine, subscription[1], ledger[8].id)
    }
    revisions = [row["aggregate_revision"] for row in events]
    assert revisions == list(range(1, len(revisions) + 1))
    await imported(ledger, external="pending", amount=-125000, expected=2)
    assert "transaction.review_requested" in {
        row["event_type"] for row in rows(migration_engine, subscription[1], tx.id)
    }


async def test_broker_receipt_commit_serializes_before_successful_revocation(
    service, ledger, subscription, migration_engine
):
    config = replace(service[0], principal_id=subscription[3])
    await imported(ledger)
    _, capture = await dispatch(subscription)
    hint = capture.hints[0]
    with migration_engine.connect() as db:
        consent = db.execute(
            text(
                "SELECT id FROM app.consents WHERE tenant_id=:tenant AND purpose='financial_data' AND revoked_at IS NULL"
            ),
            {"tenant": subscription[1]},
        ).scalar_one()

    async def revoke():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await privacy.revoke(context, consent)

    engine = database(config)
    revoking = None
    try:
        with engine.begin() as db:
            assert (
                db.execute(
                    text(
                        "SELECT worker.event_consume(:principal,:tenant,:subscription,:event,:claim)"
                    ),
                    {
                        "principal": config.principal_id,
                        "tenant": hint.tenant_id,
                        "subscription": hint.subscription_id,
                        "event": hint.event_id,
                        "claim": hint.claim_id,
                    },
                ).scalar_one()
                == "completed"
            )
            revoking = asyncio.create_task(revoke())
            await asyncio.sleep(0.1)
            assert not revoking.done()
        await asyncio.wait_for(revoking, 5)
        assert execute_hint(config, hint) == "suppressed"
    finally:
        if revoking is not None and not revoking.done():
            await asyncio.wait_for(revoking, 5)
        engine.dispose()


async def test_dispatch_crash_windows_reclaim_fences_and_bounded_poison(
    ledger, subscription, migration_engine
):
    await imported(ledger)
    count, failed = await dispatch(subscription, Capture(True))
    assert count == 0 and len(failed.hints) == 1
    assert deliveries(migration_engine, subscription[2])[0][1:] == ("claimed", 1)
    assert (await dispatch(subscription))[0] == 0
    expire(migration_engine, subscription[2])
    count, recovered = await dispatch(subscription)
    assert count == 1 and failed.hints[0].claim_id != recovered.hints[0].claim_id
    # Broker success followed by lost published ACK is the same recoverable lease.
    expire(migration_engine, subscription[2])
    assert (await dispatch(subscription))[0] == 1
    for _ in range(8):
        expire(migration_engine, subscription[2])
        await dispatch(subscription, Capture(True))
    assert deliveries(migration_engine, subscription[2])[0][1:] == ("dead_letter", 10)


async def test_competing_dispatchers_claim_once_and_reordering_suppresses_old_revision(
    ledger, subscription, migration_engine
):
    tx = await imported(ledger)
    await imported(ledger, amount=-130000, expected=1)
    a, b = await asyncio.gather(dispatch(subscription), dispatch(subscription))
    assert a[0] + b[0] == 1
    states = [row[1] for row in deliveries(migration_engine, subscription[2])]
    assert (
        states.count("published") == 1
        and states.count("suppressed") + states.count("superseded") == 1
    )
    assert [
        row["aggregate_revision"] for row in rows(migration_engine, subscription[1], tx.id)
    ] == [1, 2]


@pytest.mark.parametrize(
    "root", ["consent", "membership", "namespace", "owner", "subscription", "principal"]
)
async def test_revoke_restore_never_revives_pending_delivery(
    ledger, subscription, migration_engine, root
):
    await imported(ledger)
    tenant, sub, principal = subscription[1:]
    with migration_engine.begin() as db:
        if root == "consent":
            db.execute(
                text(
                    "UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 WHERE tenant_id=:tenant AND purpose='financial_data' AND revoked_at IS NULL"
                ),
                {"tenant": tenant},
            )
        elif root == "membership":
            for role in ("Member", "Owner"):
                db.execute(
                    text(
                        "UPDATE app.memberships SET role=:role WHERE workspace_id=:ws AND user_id=:user"
                    ),
                    {"ws": ledger[3].id, "user": ledger[1].id, "role": role},
                )
        elif root == "namespace":
            for status in ("revoked", "active"):
                db.execute(
                    text(
                        "UPDATE app.provider_namespaces SET status=:status WHERE tenant_id=:tenant"
                    ),
                    {"tenant": tenant, "status": status},
                )
        elif root == "owner":
            for user in (ledger[2].id, ledger[1].id):
                db.execute(
                    text("UPDATE app.workspaces SET owner_user_id=:user WHERE id=:ws"),
                    {"user": user, "ws": ledger[3].id},
                )
        elif root == "subscription":
            for enabled in (False, True):
                db.execute(
                    text(
                        "UPDATE app.event_subscriptions SET enabled=:enabled,generation=generation+1 WHERE id=:id"
                    ),
                    {"id": sub, "enabled": enabled},
                )
        else:
            for status in ("revoked", "active"):
                db.execute(
                    text("UPDATE worker.principals SET status=:status WHERE id=:id"),
                    {"status": status, "id": principal},
                )
    if root == "consent":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    generation = 3 if root == "subscription" else 1
    count = await subscription[0].dispatch_once(tenant, sub, generation, Capture())
    assert count == 0
    assert all(row[1] == "suppressed" for row in deliveries(migration_engine, sub))


async def test_runtime_cannot_read_publish_enroll_or_cross_route(
    ledger, subscription, migration_engine
):
    await imported(ledger)
    for workspace, principal in ((uuid4(), subscription[3]), (ledger[3].id, uuid4())):
        with pytest.raises(DBAPIError), migration_engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.event_subscriptions(id,tenant_id,workspace_id,principal_id) VALUES(:id,:tenant,:workspace,:principal)"
                ),
                {
                    "id": uuid4(),
                    "tenant": subscription[1],
                    "workspace": workspace,
                    "principal": principal,
                },
            )
    for query in (
        "SELECT * FROM app.event_subscriptions",
        "SELECT * FROM app.event_receipts",
        "SELECT app.event_proof(NULL,NULL,NULL,NULL,NULL)",
        "SELECT app.event_emit(NULL,NULL,NULL,NULL,NULL,NULL,NULL)",
        "INSERT INTO app.event_streams VALUES(NULL,NULL,NULL,1)",
    ):
        with pytest.raises(DBAPIError):
            async with ledger[0].begin() as db:
                await db.execute(text(query))
    with pytest.raises(DBAPIError):
        await subscription[0].dispatch_once(uuid4(), subscription[2], 1, Capture())
    assert (await dispatch(subscription))[0] == 1


async def test_bulk_physical_deletion_keeps_atomic_tombstones_and_no_replay(
    ledger, subscription, migration_engine
):
    transactions = [await imported(ledger, external="bulk-" + str(i)) for i in range(3)]
    ids = [row.id for row in transactions]
    with migration_engine.begin() as db:
        db.execute(
            text(
                "DELETE FROM app.transaction_versions WHERE transaction_id=ANY(CAST(:ids AS uuid[]))"
            ),
            {"ids": ids},
        )
        assert set(
            db.execute(
                text(
                    "DELETE FROM app.transactions WHERE id=ANY(CAST(:ids AS uuid[])) RETURNING id"
                ),
                {"ids": ids},
            )
            .scalars()
            .all()
        ) == set(ids)
    for tx in transactions:
        events = rows(migration_engine, subscription[1], tx.id)
        assert [event["aggregate_revision"] for event in events] == [1, 2]
        assert events[-1]["event_type"] == "financial_data.deleted"
        assert events[-1]["authorization_proof"] is None
    assert (await dispatch(subscription))[0] == 0
    assert len(deliveries(migration_engine, subscription[2])) == 6
    assert all(row[1] == "suppressed" for row in deliveries(migration_engine, subscription[2]))


async def test_broker_receipt_duplicate_reorder_and_privilege_negatives(
    service, ledger, subscription, migration_engine
):
    config = replace(service[0], principal_id=subscription[3])
    tx = await imported(ledger)
    _, capture = await dispatch(subscription)
    hint = capture.hints[0]
    expire(migration_engine, subscription[2])
    _, reclaimed = await dispatch(subscription)
    with pytest.raises(TerminalFailure):
        execute_hint(config, hint)
    hint = reclaimed.hints[0]
    assert execute_hint(config, hint) == "completed"
    assert execute_hint(config, hint) == "duplicate"
    for change in (
        {"tenant_id": uuid4()},
        {"subscription_id": uuid4()},
        {"event_id": uuid4()},
        {"claim_id": uuid4()},
    ):
        with pytest.raises(TerminalFailure):
            execute_hint(config, hint.model_copy(update=change))
    with pytest.raises(TerminalFailure):
        execute_hint(replace(config, principal_id=uuid4()), hint)
    engine = database(config)
    try:
        for table in ("transactions", "event_outbox", "event_receipts", "event_subscriptions"):
            with engine.begin() as db, pytest.raises(DBAPIError):
                db.execute(text(f"SELECT * FROM app.{table}"))
    finally:
        engine.dispose()
    await imported(ledger, amount=-125000, expected=1)
    assert execute_hint(config, hint) in {"suppressed", "superseded"}
    _, later = await dispatch(subscription)
    assert execute_hint(config, later.hints[0]) == "completed"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.event_receipts WHERE subscription_id=:sub AND aggregate_id=:tx"
                ),
                {"sub": subscription[2], "tx": tx.id},
            ).scalar_one()
            == 2
        )


@pytest.mark.parametrize("root", ["consent", "deleted", "principal", "tenant"])
async def test_broker_late_claim_cannot_recreate_revoked_or_deleted_data(
    service, ledger, subscription, migration_engine, root
):
    config = replace(service[0], principal_id=subscription[3])
    tx = await imported(ledger)
    _, capture = await dispatch(subscription)
    hint = capture.hints[0]
    with migration_engine.begin() as db:
        if root == "consent":
            db.execute(
                text(
                    "UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 WHERE tenant_id=:tenant AND purpose='financial_data' AND revoked_at IS NULL"
                ),
                {"tenant": subscription[1]},
            )
        elif root == "deleted":
            db.execute(
                text("DELETE FROM app.transaction_versions WHERE transaction_id=:tx"), {"tx": tx.id}
            )
            db.execute(text("DELETE FROM app.transactions WHERE id=:tx"), {"tx": tx.id})
        elif root == "principal":
            db.execute(
                text("UPDATE worker.principals SET status='revoked' WHERE id=:id"),
                {"id": subscription[3]},
            )
        else:
            db.execute(
                text("UPDATE app.tenants SET status='suspended',version=version+1 WHERE id=:id"),
                {"id": subscription[1]},
            )
    if root == "principal":
        with pytest.raises(TerminalFailure):
            execute_hint(config, hint)
    else:
        assert execute_hint(config, hint) == "suppressed"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.event_receipts WHERE subscription_id=:sub"),
                {"sub": subscription[2]},
            ).scalar_one()
            == 0
        )


async def test_actual_event_worker_persistent_queue_and_lost_ack_replay(
    service, ledger, subscription, migration_engine, tmp_path
):
    config = replace(service[0], principal_id=subscription[3])
    await imported(ledger)
    app = create_event_worker(config)
    publisher = EventPublisher(app)
    _, capture = await dispatch(subscription)
    hint = capture.hints[0]
    await publisher.publish(hint)
    descriptor = os.open(tmp_path / "event-worker.log", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        process = subprocess.Popen(
            [sys.executable, "-m", "fincopilot_api.worker.events"],
            env={
                **os.environ,
                "FINCOPILOT_WORKER_PRINCIPAL_ID": str(config.principal_id),
                "FINCOPILOT_WORKER_INSTANCE_ID": config.instance_id,
            },
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    try:
        until(lambda: deliveries(migration_engine, subscription[2])[0][1] == "completed")
        # Lost ACK/repeated persistent publish cannot create another receipt.
        await publisher.publish(hint)
        assert execute_hint(config, hint) == "duplicate"
        with migration_engine.connect() as db:
            assert (
                db.execute(
                    text("SELECT count(*) FROM app.event_receipts WHERE subscription_id=:sub"),
                    {"sub": subscription[2]},
                ).scalar_one()
                == 1
            )
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, 9)
            process.wait(timeout=5)
        with app.connection_for_write() as connection:
            for queue in app.conf.task_queues:
                queue.bind(connection.channel()).purge()
        app.close()
