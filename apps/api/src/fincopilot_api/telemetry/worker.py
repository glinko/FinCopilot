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
            with self.app.connection_for_read(connect_timeout=1,
                    transport_options={'confirm_publish': True, 'read_timeout': 1, 'write_timeout': 1}) as connection:
                connection.ensure_connection(max_retries=0, timeout=1)
                with connection.channel() as channel:
                    from fincopilot_api.worker.app import FAILED, QUEUE
                    for queue in self.app.conf.task_queues:
                        queue.bind(channel).declare()
                    main = channel.queue_declare(queue=QUEUE, passive=True)
                    failed = channel.queue_declare(queue=FAILED, passive=True)
                    t.queue('main', main.message_count)
                    t.queue('failed', failed.message_count)
                    t.consumers.labels('worker').set(main.consumer_count)
                    t.health('broker', 1)
        except Exception:
            t.queue('main', -1)
            t.queue('failed', -1)
            t.consumers.labels('worker').set(-1)
            t.health('broker', 0)

    def connect(self) -> None:
        def ready(sender: Any, **kwargs: object) -> None:
            if getattr(sender, 'app', None) is self.app:
                self.telemetry.health('worker', 1)
                self.server.start()
                emit('worker', 'collector', 'worker_ready')

        def shutdown(sender: Any, **kwargs: object) -> None:
            if getattr(sender, 'app', None) is self.app:
                self.telemetry.health('worker', 0)
                self.server.close()
                emit('worker', 'collector', 'worker_stopped')

        worker_ready.connect(ready, weak=False)
        worker_shutdown.connect(shutdown, weak=False)


def attach(app: Any) -> tuple[Telemetry, WorkerMonitor | None, MultiprocessOwner | None]:
    config = MetricsConfig.environment()
    owner = None
    if config.enabled:
        if config.directory is None:
            raise ValueError('Worker metrics require a private multiprocess directory')
        owner = MultiprocessOwner(config.directory)
    t = Telemetry('worker')
    monitor = WorkerMonitor(app, config, t) if config.enabled else None
    if monitor:
        monitor.connect()
    return t, monitor, owner
