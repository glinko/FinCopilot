import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import pytest
from fincopilot_api.settings import load_settings
from fincopilot_api.worker.app import FAILED, QUEUE, TASK, create_worker, publish
from fincopilot_api.worker.contracts import Envelope, WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, database, execute
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration


def until(condition, timeout=25):
    deadline = time.monotonic()+timeout
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.15)
    raise AssertionError("Bounded worker test condition not reached")


@pytest.fixture
def service(ledger, migration_engine, tmp_path):
    if not os.environ.get("FINCOPILOT_WORKER_DATABASE_URL"):
        pytest.skip("Requires the dedicated isolated verify-workers.py harness")
    principal, scope = uuid4(), uuid4()
    workspace = ledger[3]
    config = WorkerConfig(os.environ["FINCOPILOT_WORKER_BROKER_URL"],
        os.environ["FINCOPILOT_WORKER_DATABASE_URL"], principal, load_settings().instance_id)
    envelope = Envelope(version=1, tenant_id=workspace.tenant_id, scope_ref=scope,
                        scope_version=1, operation_id=uuid4(), correlation_id=uuid4())
    with migration_engine.begin() as db:
        db.execute(text("INSERT INTO worker.principals(id,tenant_id,db_role) VALUES (:id,:tenant,'fincopilot_worker')"),
                   {"id": principal, "tenant": workspace.tenant_id})
        db.execute(text("INSERT INTO worker.scopes(id,tenant_id,principal_id,source_workspace_id,owner_user_id,purpose,expires_at,consent_id,consent_revision) VALUES (:id,:tenant,:principal,:workspace,:owner,'synthetic_demo',clock_timestamp()+interval '1 hour',:consent,:revision)"),
                   {"id": scope, "tenant": workspace.tenant_id, "principal": principal, "workspace": workspace.id, "owner": ledger[1].id,
                    "consent": ledger[0].kw['info']['worker_consent_id'], "revision": ledger[0].kw['info']['worker_consent_revision']})
    app = create_worker(config)
    with app.connection_for_write() as connection:
        for queue in app.conf.task_queues:
            queue.bind(connection.channel()).declare()
    processes = []
    log_paths = []

    def queue_count(name=QUEUE, consumers=False):
        with app.connection_for_read() as connection:
            result = connection.channel().queue_declare(queue=name, passive=True)
            return result.consumer_count if consumers else result.message_count

    def start(mode="normal"):
        marker = tmp_path/(uuid4().hex+'.marker')
        command = ([sys.executable, '-m', 'fincopilot_api.worker'] if mode == 'runtime'
                   else [sys.executable, str(Path(__file__).with_name('worker_probe.py'))])
        log_path = marker.with_suffix('.log')
        descriptor = os.open(log_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(descriptor, 'wb') as output:
            process = subprocess.Popen(command,
                env={**os.environ, "FINCOPILOT_WORKER_PRINCIPAL_ID": str(principal),
                     "FINCOPILOT_WORKER_INSTANCE_ID": config.instance_id,
                     "FINCOPILOT_METRICS_ENABLED": "1", "FINCOPILOT_METRICS_BIND": "127.0.0.1",
                     "FINCOPILOT_METRICS_PORT": "9101",
                     "PROMETHEUS_MULTIPROC_DIR": str(marker.with_suffix('.metrics')),
                     "P012_TEST_MARKER": str(marker), "P012_TEST_MODE": mode},
                stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
        processes.append(process)
        log_paths.append(log_path)
        until(lambda: process.poll() is None and queue_count(consumers=True) > 0)
        return process, marker

    def stop(process):
        if process.poll() is None:
            # Let Celery finish/ACK in-flight work during warm shutdown. Sending
            # TERM to the entire group kills the child between DB commit and ACK
            # and tests crash redelivery instead of an ordinary runtime stop.
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)

    def count(table='effects'):
        with migration_engine.connect() as db:
            return db.execute(text(f"SELECT count(*) FROM worker.{table} WHERE tenant_id=:tenant AND scope_ref=:scope"),
                              {"tenant": envelope.tenant_id, "scope": scope}).scalar_one()

    try:
        yield config, envelope, app, start, stop, count, queue_count
    finally:
        for process in processes:
            stop(process)
        with app.connection_for_write() as connection:
            for queue in app.conf.task_queues:
                queue.bind(connection.channel()).purge()
        with migration_engine.begin() as db:
            for table in ['effects','executions','scopes','principals']:
                db.execute(text(f"DELETE FROM worker.{table} WHERE tenant_id=:tenant"), {"tenant": envelope.tenant_id})
        app.close()
        forbidden = [(urlsplit(config.broker_url).password or '').encode(),
                     (urlsplit(config.database_url).password or '').encode(),
                     b'synthetic-invalid']
        if any(value and value in path.read_bytes() for path in log_paths for value in forbidden):
            pytest.fail('Worker process leaked a credential or rejected payload; details suppressed', pytrace=False)


def test_durable_duplicate_and_scoped_worker_privileges(service):
    config, envelope, _, _, _, count, _ = service
    assert execute(config, envelope) == "completed"
    assert execute(config, envelope) == "duplicate"
    assert count() == 1 and count('executions') == 1
    engine = database(config)
    try:
        with engine.connect() as db:
            role = db.execute(text("SELECT current_user,rolsuper,rolbypassrls,rolcreaterole FROM pg_roles WHERE rolname=current_user")).one()
            assert tuple(role) == ('fincopilot_worker', False, False, False)
        for query in ["SELECT * FROM app.transactions", "SELECT * FROM worker.effects",
                      "SET ROLE fincopilot_app", "SELECT worker.require_scope(NULL,NULL,NULL,1)"]:
            with engine.begin() as db, pytest.raises(DBAPIError):
                db.execute(text(query))
    finally:
        engine.dispose()
    for change in [{'tenant_id': uuid4()}, {'scope_ref': uuid4()}, {'scope_version': 2}]:
        with pytest.raises(TerminalFailure):
            execute(config, envelope.model_copy(update=change))


def test_real_broker_duplicate_delivery(service):
    _, envelope, app, start, _, count, _ = service
    _, marker = start()
    publish(app, envelope)
    publish(app, envelope)
    until(lambda: marker.with_suffix('.duplicate').exists())
    assert count() == 1 and count('executions') == 1


def test_actual_runtime_entrypoint_completes_authorized_demo(service):
    _, envelope, app, start, stop, count, queue_count = service
    process, _ = start('runtime')
    publish(app, envelope)
    until(lambda: count() == 1)
    stop(process)
    assert count('executions') == 1 and queue_count() == 0


def test_crash_after_commit_before_ack_is_redelivered_without_second_effect(service):
    _, envelope, app, start, _, count, _ = service
    _, marker = start('crash')
    publish(app, envelope)
    until(lambda: marker.exists() and marker.with_suffix('.duplicate').exists())
    assert count() == 1 and count('executions') == 1


def test_worker_restart_processes_queued_persistent_task(service):
    _, envelope, app, start, stop, count, queue_count = service
    process, _ = start()
    stop(process)
    until(lambda: queue_count(consumers=True) == 0)
    publish(app, envelope)
    assert queue_count() == 1
    start()
    until(lambda: count() == 1)
    assert count('executions') == 1


def test_real_transient_lock_retries_then_commits_once(service, migration_engine):
    _, envelope, app, start, _, count, _ = service
    _, marker = start()
    with migration_engine.begin() as db:
        db.execute(text("SELECT id FROM worker.scopes WHERE id=:id FOR UPDATE"), {'id': envelope.scope_ref})
        publish(app, envelope)
        until(lambda: marker.with_suffix('.retry').exists())
        assert count() == 0
    until(lambda: count() == 1)
    assert count('executions') == 1


def test_retry_exhaustion_goes_to_failed_queue_with_no_effect(service, migration_engine):
    _, envelope, app, start, _, count, queue_count = service
    start()
    with migration_engine.begin() as db:
        db.execute(text("SELECT id FROM worker.scopes WHERE id=:id FOR UPDATE"), {'id': envelope.scope_ref})
        publish(app, envelope)
        until(lambda: queue_count(FAILED) == 1, timeout=35)
        assert count() == 0


@pytest.mark.parametrize('revocation', ['scope', 'principal', 'tenant', 'owner'])
def test_revocation_denies_queued_task_without_effect(service, ledger, migration_engine, revocation):
    _, envelope, app, start, _, count, queue_count = service
    table, selector = {
        'scope': ('worker.scopes', envelope.scope_ref),
        'principal': ('worker.principals', service[0].principal_id),
        'tenant': ('app.tenants', envelope.tenant_id),
        'owner': ('app.tenant_memberships', ledger[1].id),
    }[revocation]
    key = 'user_id' if revocation == 'owner' else 'id'
    status = 'suspended' if revocation == 'tenant' else 'revoked'
    with migration_engine.begin() as db:
        advance = ',version=version+1' if revocation == 'scope' else ''
        db.execute(text(f"UPDATE {table} SET status=:status{advance} WHERE {key}=:id"), {'status': status, 'id': selector})
    try:
        publish(app, envelope)
        start()
        until(lambda: queue_count(FAILED) == 1)
        assert count() == 0
    finally:
        with migration_engine.begin() as db:
            db.execute(text(f"UPDATE {table} SET status='active'{advance} WHERE {key}=:id"), {'id': selector})


def test_scope_roots_are_immutable_and_revocation_serializes_with_commit(service, migration_engine):
    config, envelope, _, _, _, count, _ = service
    engine = database(config)
    try:
        with engine.begin() as worker:
            worker.execute(text('SELECT worker.run_demo(:principal,:tenant,:scope,:operation,1,:correlation)'),
                {'principal': config.principal_id, 'tenant': envelope.tenant_id,
                 'scope': envelope.scope_ref, 'operation': envelope.operation_id,
                 'correlation': envelope.correlation_id})
            with pytest.raises(DBAPIError) as error:
                with migration_engine.begin() as operator:
                    operator.execute(text("SET LOCAL lock_timeout='200ms'"))
                    operator.execute(text("UPDATE worker.scopes SET status='revoked',version=version+1 WHERE id=:id"), {'id': envelope.scope_ref})
            assert error.value.orig.sqlstate == '55P03'
        assert count() == 1
        with pytest.raises(DBAPIError):
            with migration_engine.begin() as operator:
                operator.execute(text("UPDATE worker.scopes SET owner_user_id=:owner WHERE id=:id"),
                                 {'owner': uuid4(), 'id': envelope.scope_ref})
        with migration_engine.begin() as operator:
            operator.execute(text("UPDATE worker.scopes SET status='revoked',version=version+1 WHERE id=:id"), {'id': envelope.scope_ref})
        with pytest.raises(TerminalFailure):
            execute(config, envelope)
    finally:
        engine.dispose()


def test_malformed_payload_does_not_reach_storage_or_failed_queue(service):
    _, _, app, start, _, count, queue_count = service
    start()
    app.send_task(TASK, kwargs={'envelope': {'raw_financial_payload': 'synthetic-invalid'}},
                  queue=QUEUE, routing_key=QUEUE)
    until(lambda: queue_count() == 0)
    time.sleep(0.3)
    assert count() == 0 and count('executions') == 0 and queue_count(FAILED) == 0
