"""Opt-in source-page transport; compose with trusted server-owned reader factories."""

import argparse
import asyncio
import os
import time
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid4

from celery import Celery  # type: ignore[import-untyped]
from celery.exceptions import Ignore, Reject  # type: ignore[import-untyped]
from pydantic import ValidationError
from sqlalchemy import text

from fincopilot_api.initial_sync import (
    CursorVault,
    ReaderFactory,
    SyncHint,
    SyncTemporaryFailure,
    _guard,
    execute_page,
)
from fincopilot_api.provider_usage import refresh_workloads
from fincopilot_api.telemetry.events import span
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.worker.app import make_exchange, make_queue, retry_delay
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.store import TransientFailure, database

TASK = "fincopilot.initial_history_page.v1"
INCREMENTAL_TASK = "fincopilot.incremental_page.v1"
QUEUES = {
    "initial": "fincopilot.initial_sync.v1",
    "historical": "fincopilot.history_backfill.v1",
    "incremental": "fincopilot.incremental_sync.v1",
}
FAILED = "fincopilot.initial_history.failed.v1"


def create_sync_worker(
    config: WorkerConfig,
    vault: CursorVault,
    readers: ReaderFactory,
    *,
    kind: Literal["initial", "historical", "incremental"],
    telemetry_runtime: bool = False,
) -> Celery:
    """One bounded consumer per kind; history cannot take initial/privacy slots."""
    if kind not in QUEUES:
        raise ValueError("Invalid sync queue")
    queue = QUEUES[kind]
    task_name = INCREMENTAL_TASK if kind == "incremental" else TASK
    exchange = make_exchange("fincopilot.initial_history", type="direct", durable=True)
    dead = make_exchange("fincopilot.initial_history.failed", type="direct", durable=True)
    app = Celery("fincopilot-initial-history", broker=config.broker_url, backend=None)
    app.conf.update(
        accept_content=["json"],
        task_serializer="json",
        result_serializer="json",
        task_protocol=2,
        task_ignore_result=True,
        task_store_errors_even_if_ignored=False,
        task_default_queue=queue,
        task_default_exchange=exchange.name,
        task_default_routing_key=queue,
        task_create_missing_queues=False,
        task_queues=(
            make_queue(
                queue,
                exchange,
                routing_key=queue,
                durable=True,
                queue_arguments={
                    "x-queue-type": "quorum",
                    "x-delivery-limit": 5,
                    "x-dead-letter-exchange": dead.name,
                    "x-dead-letter-routing-key": FAILED,
                },
            ),
        ),
        task_routes={task_name: {"queue": queue, "routing_key": queue}},
        task_default_delivery_mode="persistent",
        broker_transport_options={"confirm_publish": True},
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_acks_on_failure=True,
        task_acks_on_timeout=False,
        task_soft_time_limit=40,
        task_time_limit=45,
        worker_prefetch_multiplier=1,
        worker_concurrency=1,
        worker_max_tasks_per_child=100,
        worker_max_memory_per_child=180000,
        worker_enable_remote_control=False,
        worker_send_task_events=False,
        task_send_sent_event=False,
        broker_connection_retry_on_startup=True,
        broker_connection_max_retries=3,
        broker_connection_timeout=2,
        worker_hijack_root_logger=False,
        enable_utc=True,
        timezone="UTC",
    )
    failed = make_queue(
        FAILED, dead, routing_key=FAILED, durable=True, queue_arguments={"x-queue-type": "quorum"}
    )

    def publish(hint: SyncHint) -> None:
        if hint.kind != kind:
            raise ValueError("Wrong sync queue")
        with app.connection_for_write() as connection:
            channel = connection.channel()
            failed.bind(channel).declare()
            app.send_task(
                task_name,
                args=[hint.model_dump(mode="json")],
                connection=connection,
                queue=queue,
                routing_key=queue,
                delivery_mode=2,
                retry=False,
            )

    if telemetry_runtime:
        from fincopilot_api.telemetry.worker import attach

        telemetry, app._monitor, app._metrics_owner = attach(app)
    else:
        telemetry = Telemetry("worker")
    app._telemetry = telemetry

    @app.task(bind=True, name=task_name, max_retries=3, shared=False)  # type: ignore[untyped-decorator]
    def consume(task: Any, envelope: object) -> None:
        try:
            if type(envelope) is not dict or set(envelope) != {"tenant_id", "run_id", "kind"}:
                raise ValueError
            hint = SyncHint.model_validate(envelope)
            if hint.kind != kind:
                raise ValueError
        except (ValueError, TypeError, ValidationError):
            raise Ignore() from None
        try:
            with span(telemetry, uuid4()):
                result = asyncio.run(execute_page(config, hint, vault, readers))
            if result == "more":
                publish(hint)  # Confirm next wakeup before acknowledging this delivery.
        except TransientFailure as error:
            if task.request.retries >= 3:
                raise Reject("sync_unavailable", requeue=False) from None
            raise task.retry(
                exc=TransientFailure("sync_unavailable"),
                countdown=max(
                    retry_delay(task.request.retries),
                    error.delay if isinstance(error, SyncTemporaryFailure) else 5,
                ),
            ) from None
        except Exception:
            raise Reject("sync_denied", requeue=False) from None

    app.finalize()
    for name in tuple(app.tasks):
        if name != task_name:
            app.tasks.unregister(name)
    # A closed local callable, never a module path or broker-supplied factory.
    app.sync_publish = publish
    return app


def dispatch_pending(
    app: Celery,
    config: WorkerConfig,
    tenant_id: UUID,
    kind: Literal["initial", "historical", "incremental"],
) -> int:
    """Explicit bounded recovery poll; DB leases/proofs decide whether work can run."""
    engine = database(config)
    try:
        _guard(engine, config)
        with engine.begin() as db:
            if kind == "incremental":
                db.execute(
                    text("SELECT worker.incremental_poll(:principal,:tenant)"),
                    {"principal": config.principal_id, "tenant": tenant_id},
                )
            else:
                db.execute(
                    text("SELECT worker.sync_seed(:principal,:tenant,:kind)"),
                    {"principal": config.principal_id, "tenant": tenant_id, "kind": kind},
                )
            runs = (
                db.execute(
                    text("SELECT worker.sync_pending(:principal,:tenant,:kind)"),
                    {"principal": config.principal_id, "tenant": tenant_id, "kind": kind},
                )
                .scalars()
                .all()
            )
        refresh_workloads(config, tenant_id, app._telemetry)
        for run in runs:
            app.sync_publish(SyncHint(tenant_id=tenant_id, run_id=run, kind=kind))
        return len(runs)
    finally:
        engine.dispose()


def main() -> None:
    from fincopilot_api.providers.sync_runtime import load_sync_runtime
    from fincopilot_api.worker.webhooks import load_worker_config

    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["worker", "dispatch", "poll"])
    parser.add_argument("--kind", choices=list(QUEUES), required=True)
    parser.add_argument("--tenant", type=UUID)
    args = parser.parse_args()
    try:
        runtime = load_sync_runtime(Path(os.environ["FINCOPILOT_SYNC_CONFIG_FILE"]))
        config = load_worker_config()
        app = create_sync_worker(
            config,
            runtime.vault(),
            runtime.reader,
            kind=args.kind,
            telemetry_runtime=args.action == "worker",
        )
        if args.action in {"dispatch", "poll"}:
            if args.tenant is None:
                raise ValueError
            if args.action == "poll":
                if args.kind != "incremental":
                    raise ValueError
                while True:
                    dispatch_pending(app, config, args.tenant, args.kind)
                    time.sleep(30)
            else:
                dispatch_pending(app, config, args.tenant, args.kind)
        else:
            app.start(
                [
                    "--quiet",
                    "worker",
                    "--loglevel=WARNING",
                    "--queues=" + QUEUES[args.kind],
                    "--concurrency=1",
                    "--without-gossip",
                    "--without-mingle",
                    "--without-heartbeat",
                ]
            )
    except Exception:
        raise SystemExit("Sync operation failed; private values suppressed") from None


if __name__ == "__main__":
    main()
