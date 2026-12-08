from typing import Any

from celery.signals import worker_ready, worker_shutdown  # type: ignore[import-untyped]

from fincopilot_api.telemetry.events import emit
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.telemetry.server import MetricsConfig, MetricsServer, MultiprocessOwner


class WorkerMonitor:
    def __init__(self, app: Any, config: MetricsConfig, telemetry: Telemetry):
        self.app, self.config, self.telemetry = app, config, telemetry
        self.server = MetricsServer(telemetry, config, self.poll)

    def poll(self) -> None:
        t = self.telemetry
        try:
            with self.app.connection_for_read(
                connect_timeout=1,
                transport_options={"confirm_publish": True, "read_timeout": 1, "write_timeout": 1},
            ) as connection:
                connection.ensure_connection(max_retries=0, timeout=1)
                with connection.channel() as channel:
                    known = {
                        "fincopilot.synthetic.v1": "main",
                        "fincopilot.synthetic.failed.v1": "failed",
                        "fincopilot.initial_sync.v1": "initial",
                        "fincopilot.history_backfill.v1": "historical",
                        "fincopilot.incremental_sync.v1": "incremental",
                        "fincopilot.initial_history.failed.v1": "sync_failed",
                        "fincopilot.domain_events.v1": "events",
                        "fincopilot.domain_events.failed.v1": "events_failed",
                        "fincopilot.privacy_delete.v1": "privacy_delete",
                        "fincopilot.privacy_export.v1": "privacy_export",
                        "fincopilot.privacy_delete.failed.v1": "privacy_delete_failed",
                        "fincopilot.privacy_export.failed.v1": "privacy_export_failed",
                    }
                    consumers = 0
                    for queue in self.app.conf.task_queues:
                        if queue.name not in known:
                            raise ValueError("Unknown telemetry queue")
                        # Do not create/consume another service's queue merely to
                        # measure it. Observe only this trusted worker's routes.
                        observed = channel.queue_declare(queue=queue.name, passive=True)
                        t.queue(known[queue.name], observed.message_count)
                        if queue.name == self.app.conf.task_default_queue:
                            consumers = observed.consumer_count
                    t.consumers.labels("worker").set(consumers)
                    t.health("broker", 1)
        except Exception:
            from fincopilot_api.telemetry.metrics import QUEUES

            for queue in QUEUES:
                t.queue(queue, -1)
            t.consumers.labels("worker").set(-1)
            t.health("broker", 0)

    def connect(self) -> None:
        def ready(sender: Any, **kwargs: object) -> None:
            if getattr(sender, "app", None) is self.app:
                self.telemetry.health("worker", 1)
                self.server.start()
                emit("worker", "collector", "worker_ready")

        def shutdown(sender: Any, **kwargs: object) -> None:
            if getattr(sender, "app", None) is self.app:
                self.telemetry.health("worker", 0)
                self.server.close()
                emit("worker", "collector", "worker_stopped")

        worker_ready.connect(ready, weak=False)
        worker_shutdown.connect(shutdown, weak=False)


def attach(app: Any) -> tuple[Telemetry, WorkerMonitor | None, MultiprocessOwner | None]:
    config = MetricsConfig.environment()
    owner = None
    if config.enabled:
        if config.directory is None:
            raise ValueError("Worker metrics require a private multiprocess directory")
        owner = MultiprocessOwner(config.directory)
    t = Telemetry("worker")
    monitor = WorkerMonitor(app, config, t) if config.enabled else None
    if monitor:
        monitor.connect()
    return t, monitor, owner
