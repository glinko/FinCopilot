"""Celery is transport; durable effects/completion live in guarded PostgreSQL."""
import logging
import random
from collections.abc import Callable
from typing import Any

from celery import Celery  # type: ignore[import-untyped]
from celery.exceptions import Ignore, Reject, SoftTimeLimitExceeded  # type: ignore[import-untyped]
from celery.signals import setup_logging  # type: ignore[import-untyped]
from kombu.entity import Exchange, Queue

from fincopilot_api.worker.contracts import Envelope, InvalidEnvelope, WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, TransientFailure, execute

TASK = "fincopilot.synthetic_demo.v1"
QUEUE = "fincopilot.synthetic.v1"
FAILED = "fincopilot.synthetic.failed.v1"
# Upstream Celery/Kombu constructors/decorators lack typing; keep this small
# transport adapter dynamic while envelope/config/storage remain strictly typed.
make_exchange: Callable[..., Any] = Exchange
make_queue: Callable[..., Any] = Queue


class SafeFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return record.levelname + " worker event"


@setup_logging.connect  # type: ignore[untyped-decorator]
def safe_logging(**kwargs: object) -> None:
    handler = logging.StreamHandler()
    # Celery/Kombu can log rejected untrusted message bodies/args. Never render
    # their messages or exceptions. P0-13 can add reviewed structured events.
    handler.setFormatter(SafeFormatter())
    logging.getLogger().handlers = [handler]
    logging.getLogger().setLevel(logging.WARNING)


def retry_delay(retries: int) -> float:
    return random.uniform(0, min(2 ** min(max(retries, 0), 5), 30))


def create_worker(config: WorkerConfig) -> Celery:
    app = Celery("fincopilot", broker=config.broker_url, backend=None)
    exchange = make_exchange("fincopilot.synthetic", type="direct", durable=True)
    dead = make_exchange("fincopilot.synthetic.failed", type="direct", durable=True)
    app.conf.update(
        accept_content=["json"], task_serializer="json", result_serializer="json",
        task_protocol=2, task_ignore_result=True, task_store_errors_even_if_ignored=False,
        task_default_queue=QUEUE, task_default_exchange=exchange.name,
        task_default_routing_key=QUEUE, task_create_missing_queues=False,
        task_queues=(make_queue(QUEUE, exchange, routing_key=QUEUE, durable=True,
            queue_arguments={"x-queue-type": "quorum", "x-delivery-limit": 5,
                "x-dead-letter-exchange": dead.name, "x-dead-letter-routing-key": FAILED}),
            make_queue(FAILED, dead, routing_key=FAILED, durable=True,
                  queue_arguments={"x-queue-type": "quorum"})),
        task_routes={TASK: {"queue": QUEUE, "routing_key": QUEUE}},
        task_default_delivery_mode="persistent", broker_transport_options={"confirm_publish": True},
        task_acks_late=True, task_reject_on_worker_lost=True, task_retry_on_worker_lost=False,
        task_acks_on_failure=True, task_acks_on_timeout=False,
        task_soft_time_limit=20, task_time_limit=25, worker_prefetch_multiplier=1,
        worker_concurrency=1, worker_max_tasks_per_child=100, worker_max_memory_per_child=180000,
        worker_cancel_long_running_tasks_on_connection_loss=True,
        worker_enable_remote_control=False, worker_send_task_events=False,
        task_send_sent_event=False, broker_connection_retry_on_startup=True,
        broker_connection_max_retries=3, broker_connection_timeout=3,
        worker_hijack_root_logger=False, enable_utc=True, timezone="UTC",
    )

    @app.task(bind=True, name=TASK, max_retries=3, default_retry_delay=2, shared=False)  # type: ignore[untyped-decorator]
    def demo(task: Any, envelope: object) -> None:
        try:
            value = Envelope.parse(envelope)
        except InvalidEnvelope:
            # Discard malformed bodies; do not retain arbitrary attacker-supplied
            # data in a dead-letter queue or log validation payloads.
            raise Ignore() from None
        retries = task.request.retries
        if type(retries) is not int or not 0 <= retries <= task.max_retries:
            raise Ignore() from None
        try:
            execute(config, value)
        except (TransientFailure, SoftTimeLimitExceeded):
            if retries >= task.max_retries:
                try:
                    execute(config, value, "retry_exhausted")
                except (TransientFailure, TerminalFailure):
                    pass  # DB unavailable: safe envelope remains in failed queue.
                raise Reject("retry_exhausted", requeue=False) from None
            raise task.retry(exc=TransientFailure("temporarily_unavailable"),
                             countdown=retry_delay(retries)) from None
        except Exception:
            try:
                execute(config, value, "terminal")
            except (TransientFailure, TerminalFailure):
                pass
            raise Reject("terminal", requeue=False) from None

    # Celery installs workflow/cleanup built-ins on finalization. This service is
    # a single-purpose demo, not a generic workflow executor.
    app.finalize()
    for name in tuple(app.tasks):
        if name != TASK:
            app.tasks.unregister(name)
    return app


def publish(app: Celery, envelope: Envelope) -> None:
    with app.connection_for_write() as connection:
        with connection.channel() as channel:
            for queue in app.conf.task_queues:
                queue.bind(channel).declare()
        app.send_task(TASK, kwargs={"envelope": envelope.model_dump(mode="json")},
                      argsrepr="()", kwargsrepr="[scoped envelope]", queue=QUEUE,
                      routing_key=QUEUE, retry=True, connection=connection,
                      retry_policy={"max_retries": 3, "interval_start": 0,
                                    "interval_step": 1, "interval_max": 3})
