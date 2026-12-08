"""Actual private RabbitMQ/CLI privacy delivery; synthetic scoped records only."""

import asyncio
import os
import signal
import subprocess
import sys
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy, provider_usage
from fincopilot_api.privacy_storage import load_control
from fincopilot_api.worker.initial_sync import QUEUES as SYNC_QUEUES
from fincopilot_api.worker.initial_sync import create_sync_worker
from fincopilot_api.worker.privacy import QUEUES, PrivacyPublisher, create_privacy_worker
from sqlalchemy import text
from test_connection_lifecycle import source as source
from test_finance import imported
from test_finance import ledger as ledger
from test_initial_sync import pages, start
from test_initial_sync import sync_source as sync_source
from test_privacy_lifecycle import action_for, claim, request_job
from test_privacy_lifecycle import lifecycle_control as lifecycle_control
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker
from test_sandbox_connector import sandbox as sandbox
from test_workers import service as service
from test_workers import until

pytestmark = pytest.mark.integration


def receipt(engine, identity):
    with engine.connect() as db:
        return db.execute(
            text(
                "SELECT status,revision,ordinal,plain_bytes,processing_state,local_state,"
                "external_state,backup_state FROM app.privacy_jobs WHERE id=:id"
            ),
            {"id": UUID(identity)},
        ).one()


@pytest.fixture
def broker_runtime(lifecycle_http, lifecycle_worker, lifecycle_control, tmp_path):
    broker = os.environ.get("FINCOPILOT_WORKER_BROKER_URL")
    if not broker:
        pytest.skip("Requires the dedicated isolated verify-workers.py harness")
    config = replace(lifecycle_worker, broker_url=broker)
    apps, processes, logs = [], [], []

    class Runtime:
        def app(self, kind):
            app = create_privacy_worker(config, lifecycle_control, kind)
            apps.append(app)
            with app.connection_for_write() as connection:
                for queue in app.conf.task_queues:
                    queue.bind(connection.channel()).declare()
            return app

        def queue(self, app, kind, *, consumers=False):
            with app.connection_for_read() as connection:
                state = connection.channel().queue_declare(queue=QUEUES[kind], passive=True)
                return state.consumer_count if consumers else state.message_count

        def persistent(self, app, kind):
            # Inspect/requeue an actual delivery, rather than trusting a factory flag.
            with app.connection_for_read() as connection:
                channel = connection.channel()
                message = app.amqp.queues[QUEUES[kind]].bind(channel).get(no_ack=False)
                assert message is not None
                assert message.properties["delivery_mode"] == 2
                message.reject(requeue=True)

        def start(self, app, kind):
            log = tmp_path / (uuid4().hex + ".privacy.log")
            descriptor = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(descriptor, "wb") as output:
                process = subprocess.Popen(
                    [sys.executable, "-m", "fincopilot_api.worker.privacy", "--kind", kind],
                    env={
                        **os.environ,
                        "FINCOPILOT_WORKER_BROKER_URL": config.broker_url,
                        "FINCOPILOT_WORKER_DATABASE_URL": config.database_url,
                        "FINCOPILOT_WORKER_PRINCIPAL_ID": str(config.principal_id),
                        "FINCOPILOT_WORKER_INSTANCE_ID": config.instance_id,
                        "FINCOPILOT_PRIVACY_CONTROL_FILE": str(lifecycle_control),
                    },
                    stdout=output,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
            logs.append(log)
            processes.append(process)
            until(lambda: process.poll() is None and self.queue(app, kind, consumers=True) == 1)
            return process

        def stop(self, process):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=5)

        def stop_all(self):
            for process in processes:
                self.stop(process)

        async def publish(self, hint):
            await PrivacyPublisher(config.broker_url).publish(hint)

    runtime = Runtime()
    try:
        yield runtime
    finally:
        runtime.stop_all()
        for app in apps:
            with app.connection_for_write() as connection:
                for queue in app.conf.task_queues:
                    queue.bind(connection.channel()).purge()
            app.close()
        control = load_control(lifecycle_control)
        forbidden = (
            config.broker_url,
            config.database_url,
            urlsplit(config.broker_url).password,
            urlsplit(config.database_url).password,
            control.artifact_key.get_secret_value(),
            control.journal_key.get_secret_value(),
            "synthetic-profile-session-canary",
            "Synthetic store",
        )
        if any(
            value and value in log.read_text(errors="replace")
            for value in forbidden
            for log in logs
        ):
            pytest.fail(
                "Private value found in privacy worker diagnostics; values suppressed",
                pytrace=False,
            )


async def revoke_financial(ledger, control):
    # Use the accepted journal-aware revoke path, not an operator SQL mutation.
    ledger[0].kw["info"]["privacy_control_file"] = control
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row
            for row in await privacy.list_consents(context)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
        await privacy.revoke(context, consent.id)


async def test_actual_privacy_export_runtime_persistent_restart_and_duplicate_delivery(
    broker_runtime, lifecycle_http, lifecycle_control, ledger, migration_engine
):
    runtime = broker_runtime
    await imported(ledger)
    app = runtime.app("export")
    _, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    await runtime.publish(hint)
    assert runtime.queue(app, "export", consumers=True) == 0
    assert runtime.queue(app, "export") == 1
    runtime.persistent(app, "export")
    try:
        process = await asyncio.to_thread(runtime.start, app, "export")
        await asyncio.to_thread(
            until, lambda: receipt(migration_engine, job["id"]).status == "ready", 60
        )
        await asyncio.to_thread(runtime.stop, process)
        first = receipt(migration_engine, job["id"])
        assert first.ordinal > 0 and first.plain_bytes > 0
        await runtime.publish(hint)
        await runtime.publish(hint)
        assert runtime.queue(app, "export") == 2
        process = await asyncio.to_thread(runtime.start, app, "export")
        await asyncio.to_thread(until, lambda: runtime.queue(app, "export") == 0)
        await asyncio.to_thread(runtime.stop, process)
        assert receipt(migration_engine, job["id"]) == first

        # A real idle consumer, not a GET/download or an execute_hint call,
        # must erase expired ciphertext even when nobody returns to this job.
        process = await asyncio.to_thread(runtime.start, app, "export")
        assert runtime.queue(app, "export") == 0
        with migration_engine.begin() as db:
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.privacy_chunks WHERE job_id=:id"),
                    {"id": UUID(job["id"])},
                )
                > 0
            )
            db.execute(
                text(
                    "UPDATE app.privacy_jobs SET artifact_expires_epoch="
                    "extract(epoch FROM clock_timestamp())::bigint-1 WHERE id=:id"
                ),
                {"id": UUID(job["id"])},
            )
        await asyncio.to_thread(
            until, lambda: receipt(migration_engine, job["id"]).status == "expired"
        )
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.privacy_chunks WHERE job_id=:id"),
                    {"id": UUID(job["id"])},
                )
                == 0
            )
        assert runtime.queue(app, "export") == 0
        await asyncio.to_thread(runtime.stop, process)

        # A second durable job is revoked while queued, before the consumer starts.
        _, later, _ = await request_job(lifecycle_http, ledger)
        denied = await claim(ledger, later["id"])
        await runtime.publish(denied)
        await revoke_financial(ledger, lifecycle_control)
        await asyncio.to_thread(runtime.start, app, "export")
        await asyncio.to_thread(
            until, lambda: receipt(migration_engine, later["id"]).status == "cancelled"
        )
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.privacy_chunks WHERE job_id=:id"),
                    {"id": UUID(later["id"])},
                )
                == 0
            )
    finally:
        await asyncio.to_thread(runtime.stop_all)


async def test_actual_privacy_delete_budget_independence_with_queued_history_and_revocation(
    broker_runtime, lifecycle_http, lifecycle_control, ledger, sync_source, migration_engine
):
    runtime = broker_runtime
    transaction = await imported(ledger)
    binding, financial, vault = sync_source
    historical = await start(ledger, sync_source, "historical")
    history = create_sync_worker(financial, vault, pages, kind="historical")
    history_queue = SYNC_QUEUES["historical"]
    with history.connection_for_write() as connection:
        for queue in history.conf.task_queues:
            queue.bind(connection.channel()).declare()
    for _ in range(32):
        history.sync_publish(historical)

    def backlog():
        with history.connection_for_read() as connection:
            state = connection.channel().queue_declare(queue=history_queue, passive=True)
            assert state.consumer_count == 0
            return state.message_count

    try:
        assert backlog() == 32
        with migration_engine.connect() as db:
            configuration = db.scalar(
                text("SELECT configuration_id FROM app.provider_source_bindings WHERE id=:id"),
                {"id": binding},
            )
        now = datetime.now(timezone.utc)
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await provider_usage.configure(
                context,
                ledger[3].id,
                configuration,
                provider_usage.Policy(start=now, end=now + timedelta(hours=1), max_attempts=1),
                0,
            )
        meter = provider_usage.OwnerMeter(
            ledger[0], ledger[1], ledger[3].tenant_id, ledger[3].id, configuration
        )
        identity = await meter.reserve("bank_page", uuid4())
        assert isinstance(identity, UUID)
        # A durable unknown reservation consumes the explicit cap; no financial
        # provider request is dispatched or falsely marked successful here.
        with pytest.raises(provider_usage.UsageUnavailable) as denied:
            await meter.reserve("bank_page", uuid4())
        assert denied.value.limited
        await revoke_financial(ledger, lifecycle_control)
        _, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
        hint = await claim(ledger, job["id"])
        app = runtime.app("delete")
        await runtime.publish(hint)
        runtime.persistent(app, "delete")
        await asyncio.to_thread(runtime.start, app, "delete")
        await asyncio.to_thread(
            until,
            lambda: (
                receipt(migration_engine, job["id"]).status
                in {"waiting_external", "waiting_backup"}
            ),
            60,
        )
        result = receipt(migration_engine, job["id"])
        assert result.processing_state == result.local_state == "confirmed"
        assert result.backup_state == "manual_action"
        # Independent privacy consumer finishes local erasure while the actual
        # historical run's durable wakeups remain queued. This is queue-pressure
        # isolation evidence, not a CPU-saturation benchmark or deletion SLA.
        assert backlog() == 32
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE id=:id"),
                    {"id": transaction.id},
                )
                == 0
            )
            for table in (
                "provider_usage_events",
                "provider_usage_policies",
                "provider_usage_rates",
            ):
                assert (
                    db.scalar(
                        text(
                            f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND workspace_id=:workspace"
                        ),
                        {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
                    )
                    == 0
                )
    finally:
        await asyncio.to_thread(runtime.stop_all)
        with history.connection_for_write() as connection:
            for queue in history.conf.task_queues:
                queue.bind(connection.channel()).purge()
        history.close()
