"""Opt-in notification transport; durable wakeup only, never an importer."""

import asyncio
import os
from typing import Any
from uuid import UUID

from celery import Celery  # type: ignore[import-untyped]
from celery.exceptions import Ignore, Reject  # type: ignore[import-untyped]
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.providers.webhooks import Hint
from fincopilot_api.worker.app import make_exchange, make_queue, retry_delay
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, TransientFailure, database

TASK = "fincopilot.provider_notification.v1"
QUEUE = "fincopilot.provider_notifications.v1"
FAILED = "fincopilot.provider_notifications.failed.v1"


def execute_hint(config: WorkerConfig, hint: Hint) -> str:
    engine = database(config)
    try:
        with engine.begin() as db:
            guard = db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
            if tuple(guard) != ("development", "synthetic", "fincopilot-dev", config.instance_id):
                raise TerminalFailure("target_denied")
            value = db.execute(
                text(
                    "SELECT worker.webhook_consume(:principal,:tenant,:subscription,:event,:claim)"
                ),
                {
                    "principal": config.principal_id,
                    "tenant": hint.tenant_id,
                    "subscription": hint.subscription_id,
                    "event": hint.event_id,
                    "claim": hint.claim_id,
                },
            ).scalar_one()
            if value not in {"ready", "duplicate", "suppressed"}:
                raise TerminalFailure("notification_denied")
            return str(value)
    except DBAPIError as error:
        code = getattr(error.orig, "sqlstate", None)
        if (
            code is None
            or code.startswith("08")
            or code in {"40001", "40P01", "55P03", "57014", "57P01"}
        ):
            raise TransientFailure("temporarily_unavailable") from None
        raise TerminalFailure("notification_denied") from None
    finally:
        engine.dispose()


def create_notification_worker(config: WorkerConfig) -> Celery:
    app = Celery("fincopilot-notifications", broker=config.broker_url, backend=None)
    exchange = make_exchange("fincopilot.provider_notifications", type="direct", durable=True)
    dead = make_exchange("fincopilot.provider_notifications.failed", type="direct", durable=True)
    app.conf.update(
        accept_content=["json"],
        task_serializer="json",
        result_serializer="json",
        task_protocol=2,
        task_ignore_result=True,
        task_store_errors_even_if_ignored=False,
        task_default_queue=QUEUE,
        task_default_exchange=exchange.name,
        task_default_routing_key=QUEUE,
        task_create_missing_queues=False,
        task_queues=(
            make_queue(
                QUEUE,
                exchange,
                routing_key=QUEUE,
                durable=True,
                queue_arguments={
                    "x-queue-type": "quorum",
                    "x-delivery-limit": 5,
                    "x-dead-letter-exchange": dead.name,
                    "x-dead-letter-routing-key": FAILED,
                },
            ),
            make_queue(
                FAILED,
                dead,
                routing_key=FAILED,
                durable=True,
                queue_arguments={"x-queue-type": "quorum"},
            ),
        ),
        task_routes={TASK: {"queue": QUEUE, "routing_key": QUEUE}},
        task_default_delivery_mode="persistent",
        broker_transport_options={"confirm_publish": True},
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_acks_on_failure=True,
        task_acks_on_timeout=False,
        task_soft_time_limit=15,
        task_time_limit=20,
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

    @app.task(bind=True, name=TASK, max_retries=3, shared=False)  # type: ignore[untyped-decorator]
    def consume(task: Any, envelope: object) -> None:
        try:
            if not isinstance(envelope, dict) or len(envelope) != 4:
                raise ValueError
            hint = Hint.model_validate(envelope)
        except (ValueError, TypeError, ValidationError):
            raise Ignore() from None
        retries = task.request.retries
        if type(retries) is not int or not 0 <= retries <= 3:
            raise Ignore() from None
        try:
            execute_hint(config, hint)
        except TransientFailure:
            if retries >= 3:
                raise Reject("notification_unavailable", requeue=False) from None
            raise task.retry(
                exc=TransientFailure("temporarily_unavailable"), countdown=retry_delay(retries)
            ) from None
        except Exception:
            raise Reject("notification_denied", requeue=False) from None

    app.finalize()
    for name in tuple(app.tasks):
        if name != TASK:
            app.tasks.unregister(name)
    return app


class NotificationPublisher:
    def __init__(self, app: Celery):
        self.app = app

    def _send(self, hint: Hint) -> None:
        with self.app.connection_for_write(
            connect_timeout=2,
            transport_options={"confirm_publish": True, "read_timeout": 2, "write_timeout": 2},
        ) as connection:
            with connection.channel() as channel:
                for queue in self.app.conf.task_queues:
                    queue.bind(channel).declare()
            self.app.send_task(
                TASK,
                kwargs={"envelope": hint.model_dump(mode="json")},
                argsrepr="()",
                kwargsrepr="[notification hint]",
                queue=QUEUE,
                routing_key=QUEUE,
                retry=False,
                timeout=2,
                confirm_timeout=2,
                connection=connection,
            )

    async def publish(self, hint: Hint) -> None:
        # Bounded network connection; cancellation can race broker success.
        # A later duplicate is safe because the database claim is fenced.
        await asyncio.to_thread(self._send, hint)


def load_worker_config() -> WorkerConfig:
    try:
        return WorkerConfig(
            os.environ["FINCOPILOT_WORKER_BROKER_URL"],
            os.environ["FINCOPILOT_WORKER_DATABASE_URL"],
            UUID(os.environ["FINCOPILOT_WORKER_PRINCIPAL_ID"]),
            os.environ["FINCOPILOT_WORKER_INSTANCE_ID"],
        )
    except (KeyError, ValueError):
        raise SystemExit("Notification configuration invalid; values suppressed") from None


def main() -> None:
    app = create_notification_worker(load_worker_config())
    app.start(
        [
            "--quiet",
            "worker",
            "--loglevel=WARNING",
            "--queues=" + QUEUE,
            "--concurrency=1",
            "--without-gossip",
            "--without-mingle",
            "--without-heartbeat",
        ]
    )


if __name__ == "__main__":
    main()
