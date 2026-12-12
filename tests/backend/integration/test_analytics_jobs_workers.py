"""Real private broker/runtime evidence for the separate analytics service role."""

import json
import os
import re
import signal
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import insight_rules
from fincopilot_api.worker.analytics import (
    QUEUE,
    AnalyticsPublisher,
    create_analytics_worker,
    reconcile_and_publish,
    schedule_and_publish,
)
from sqlalchemy import text
from test_analytics_jobs import (
    JOB_SOURCE,
    acquire_source,
    committed_insight,
    enroll,
    hint,
    job_policy,
    verify_target,
    worker_config,
)
from test_analytics_jobs import analytics_service as analytics_service
from test_analytics_jobs import contribution_ledger as contribution_ledger
from test_analytics_jobs import economic_ledger as economic_ledger
from test_analytics_jobs import insight_ledger as insight_ledger
from test_analytics_jobs import ledger as ledger
from test_analytics_jobs import recurring_ledger as recurring_ledger
from test_analytics_jobs import service_sql_diagnostic as service_sql_diagnostic
from test_analytics_jobs import trusted_history_source as trusted_history_source
from test_contribution_batches import bank_digest
from test_insight_rules import of_rule
from test_recurring_series import SOURCE_PROFILE
from test_transfer_matching import write
from test_workers import until

pytestmark = pytest.mark.integration

PROBE = r"""
import os
from pathlib import Path
from uuid import UUID
import fincopilot_api.worker.analytics as runtime
from fincopilot_api.settings import load_settings
from test_analytics_jobs import job_policy,service_sql_error
from sqlalchemy import event
from sqlalchemy.engine import Engine
event.listen(Engine,'handle_error',service_sql_error)
policy=job_policy()
config=runtime.AnalyticsWorkerConfig(os.environ['FINCOPILOT_WORKER_BROKER_URL'],os.environ['FINCOPILOT_ANALYTICS_DATABASE_URL'],UUID(os.environ['FINCOPILOT_ANALYTICS_PRINCIPAL_ID']),load_settings().instance_id)
if os.environ['P221_CRASH_AFTER_COMMIT']=='1':
 original=runtime.execute_hint
 marker=Path(os.environ['P221_ANALYTICS_MARKER'])
 def commit_then_crash(*args,**kwargs):
  result=original(*args,**kwargs)
  first=not marker.exists()
  fd=os.open(marker,os.O_CREAT|os.O_APPEND|os.O_WRONLY,0o600)
  with os.fdopen(fd,'a') as stream:stream.write(result+'\n')
  if first and result=='completed':os._exit(71)
  return result
 runtime.execute_hint=commit_then_crash
app=runtime.create_analytics_worker(config,{policy.key:policy})
app.worker_main(['worker','--queues',runtime.QUEUE,'--loglevel=WARNING','--pool=prefork','--concurrency=1','--without-gossip','--without-mingle','--without-heartbeat'])
"""


def child_sql_diagnostics(raw):
    for line in raw.splitlines():
        if line.startswith("P221_SERVICE_SQL_ERROR "):
            try:
                value = json.loads(line.removeprefix("P221_SERVICE_SQL_ERROR "))
                if set(value) == {"exception", "chain", "sqlstate", "functions", "operations"}:
                    print("P221_SERVICE_SQL_ERROR " + json.dumps(value), flush=True)
            except (ValueError, TypeError):
                pass  # A partial child diagnostic cannot hide its actual failure.


@pytest.mark.parametrize("trusted_history_source", [JOB_SOURCE], indirect=True)
async def test_actual_analytics_worker_process_persistent_restart_duplicate_and_dirty_recovery(
    insight_ledger, trusted_history_source, analytics_service, migration_engine, tmp_path
):
    broker = os.environ.get("FINCOPILOT_WORKER_BROKER_URL")
    if not broker:
        pytest.skip("Requires the dedicated isolated verify-workers.py harness")
    ledger, service = insight_ledger, analytics_service
    selected, rows = await acquire_source(ledger, trusted_history_source)
    policy, config = job_policy(), worker_config(service, broker=broker)
    registry = {policy.key: policy}
    app = create_analytics_worker(config, registry)
    publisher = AnalyticsPublisher(app)
    processes, logs = [], []
    marker = tmp_path / "analytics-commit-before-ack.marker"

    def queue():
        with app.connection_for_read() as connection:
            return connection.channel().queue_declare(queue=QUEUE, passive=True)

    def persistent():
        with app.connection_for_read() as connection:
            message = app.amqp.queues[QUEUE].bind(connection.channel()).get(no_ack=False)
            assert message is not None and message.properties["delivery_mode"] == 2
            envelope = message.payload[1]["envelope"]
            assert set(envelope) == {"principal_id", "grant_id", "job_id", "claim_id"}
            message.reject(requeue=True)

    def start_process(*, crash=False):
        log = tmp_path / (uuid4().hex + ".analytics.log")
        descriptor = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            process = subprocess.Popen(
                [sys.executable, "-c", PROBE],
                env={
                    **os.environ,
                    "PYTHONPATH": os.pathsep.join(
                        filter(
                            None,
                            (str(Path(__file__).resolve().parent), os.environ.get("PYTHONPATH")),
                        )
                    ),
                    "FINCOPILOT_WORKER_BROKER_URL": config.broker_url,
                    "FINCOPILOT_ANALYTICS_DATABASE_URL": config.database_url,
                    "FINCOPILOT_ANALYTICS_PRINCIPAL_ID": str(service.principal_id),
                    "P221_ANALYTICS_MARKER": str(marker),
                    "P221_CRASH_AFTER_COMMIT": "1" if crash else "0",
                },
                stdout=output,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        logs.append(log)
        processes.append(process)
        try:
            until(lambda: process.poll() is None and queue().consumer_count == 1)
        except AssertionError:
            raw = log.read_text(encoding="utf-8", errors="replace")
            allowed = {
                "ModuleNotFoundError",
                "ImportError",
                "ValueError",
                "TypeError",
                "RuntimeError",
                "AttributeError",
                "OperationalError",
                "ProgrammingError",
                "TerminalFailure",
                "TransientFailure",
                "ValidationError",
                "ConnectionError",
                "PermissionError",
            }
            names = re.findall(r"^([A-Za-z_][A-Za-z0-9_]*):", raw, flags=re.MULTILINE)
            print(
                "P221_ANALYTICS_STARTUP "
                + json.dumps(
                    {"returncode": process.poll(), "exceptions": sorted(set(names) & allowed)}
                ),
                flush=True,
            )
            child_sql_diagnostics(raw)
            raise
        return process

    def stop(process):
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)

    def completed(identity):
        with migration_engine.begin() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            verify_target(db, ledger)
            return (
                db.scalar(
                    text(
                        "SELECT status FROM app.analytics_jobs WHERE tenant_id=:tenant AND id=:job"
                    ),
                    {"tenant": ledger[3].tenant_id, "job": identity},
                )
                == "completed"
            )

    def provenance_count():
        with migration_engine.begin() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            verify_target(db, ledger)
            return db.scalar(
                text(
                    "SELECT (SELECT count(*) FROM app.recurring_history WHERE tenant_id=:tenant AND executor_job_id IS NOT NULL)+(SELECT count(*) FROM app.insight_history WHERE tenant_id=:tenant AND executor_job_id IS NOT NULL)"
                ),
                {"tenant": ledger[3].tenant_id},
            )

    try:
        with app.connection_for_write() as connection:
            for item in app.conf.task_queues:
                item.bind(connection.channel()).declare()
        enrollment = await enroll(ledger, service, chosen=selected.query, policy=policy)
        first = await schedule_and_publish(config, enrollment.grant_id, policy, publisher)
        assert first.status == "claimed" and queue().message_count == 1
        persistent()
        first_process = start_process(crash=True)
        until(lambda: marker.exists() and "duplicate" in marker.read_text())
        assert "completed" in marker.read_text() and completed(first.job_id)
        count = provenance_count()
        assert count > 0
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            persisted = await insight_rules.list_insights(
                context, selected, evaluated_at=first.evaluated_at, profile=SOURCE_PROFILE
            )
            price = await committed_insight(
                context, selected, of_rule(persisted, "recurring_price_increase")
            )
        assert price.content["facts"]["old_amount_minor"] == "6000"
        assert price.content["facts"]["new_amount_minor"] == "7500"
        assert price.content["facts"]["change_minor"] == "1500"
        stop(first_process)
        until(lambda: queue().consumer_count == 0)
        latest = max(rows, key=lambda row: row.facts.transaction_date)
        await write(
            ledger,
            "job-price-2",
            -9000,
            target=trusted_history_source[2]["cash"],
            expected=latest.source_revision,
            transaction_date=latest.facts.transaction_date,
            merchant_name="Synthetic current job utility",
        )
        accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
        bank = await bank_digest(ledger, migration_engine, accounts, ids)

        class Capture:
            def __init__(self):
                self.hints = []

            async def publish(self, value):
                self.hints.append(value)
                await publisher.publish(value)

        captured = Capture()
        assert await reconcile_and_publish(config, registry, captured) == 1
        assert len(captured.hints) == 1
        second = captured.hints[0]
        persistent()
        second_process = start_process()
        until(lambda: completed(second.job_id))
        after = provenance_count()
        assert after > count
        await publisher.publish(second)
        await publisher.publish(hint(service, enrollment, first, first))
        until(lambda: queue().message_count == 0)
        stop(second_process)
        assert provenance_count() == after
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            actual = await insight_rules.get(context, selected, price.id)
        assert actual.state == "resolved"
        assert await bank_digest(ledger, migration_engine, accounts, ids) == bank
    finally:
        for process in processes:
            stop(process)
        for log in logs:
            child_sql_diagnostics(log.read_text(encoding="utf-8", errors="replace"))
        with app.connection_for_write() as connection:
            for item in app.conf.task_queues:
                item.bind(connection.channel()).purge()
        app.close()
        from urllib.parse import urlsplit

        forbidden = [
            (urlsplit(config.database_url).password or "").encode(),
            (urlsplit(config.broker_url).password or "").encode(),
        ]
        assert all(
            not secret or secret not in log.read_bytes() for log in logs for secret in forbidden
        ), "Analytics process credential diagnostic suppressed"
