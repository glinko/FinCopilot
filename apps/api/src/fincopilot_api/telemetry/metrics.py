import logging
import math
import time
from typing import Literal

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest

from fincopilot_api.telemetry.events import OPERATIONS, OUTCOMES, emit

DEPENDENCIES = frozenset({"database", "cache", "identity", "broker", "worker"})
QUEUES = frozenset({"main", "failed"})


class Telemetry:
    def __init__(self, service: Literal["api", "worker"]):
        self.service = service
        self.registry = CollectorRegistry()
        self.operations = Counter("fincopilot_operations_total", "Observed technical attempts, not financial effects",
            ("service", "operation", "outcome"), registry=self.registry)
        self.duration = Histogram("fincopilot_operation_duration_seconds", "Observed technical attempt duration",
            ("service", "operation", "outcome"), buckets=(.005, .025, .1, .25, 1, 5, 20, 60), registry=self.registry)
        self.dependencies = Gauge("fincopilot_dependency_state", "Last observed health: -1 unknown, 0 unavailable, 1 ready",
            ("service", "dependency"), registry=self.registry, multiprocess_mode="mostrecent")
        self.checked = Gauge("fincopilot_dependency_checked_timestamp_seconds", "Actual health observation time",
            ("service", "dependency"), registry=self.registry, multiprocess_mode="mostrecent")
        self.heartbeat = Gauge("fincopilot_heartbeat_timestamp_seconds", "Collector parent heartbeat time",
            ("service",), registry=self.registry, multiprocess_mode="mostrecent")
        self.queues = Gauge("fincopilot_queue_messages", "Ready messages, -1 unknown; excludes unacknowledged",
            ("queue",), registry=self.registry, multiprocess_mode="mostrecent")
        self.consumers = Gauge("fincopilot_queue_consumers", "Main queue consumer count, -1 unknown",
            ("service",), registry=self.registry, multiprocess_mode="mostrecent")
        for dependency in ({"database", "cache", "identity"} if service == "api" else {"broker", "worker"}):
            self.dependencies.labels(service, dependency).set(-1)
        if service == "worker":
            self.consumers.labels(service).set(-1)
            for queue in QUEUES:
                self.queues.labels(queue).set(-1)

    def observe(self, operation: str, outcome: str, duration: float) -> None:
        if operation not in OPERATIONS or outcome not in OUTCOMES or not math.isfinite(duration) or duration < 0:
            raise ValueError("Unsupported telemetry measurement")
        try:
            self.operations.labels(self.service, operation, outcome).inc()
            self.duration.labels(self.service, operation, outcome).observe(duration)
        except Exception:
            # Best-effort technical telemetry never changes a committed business
            # effect, authorization decision or request result.
            emit(self.service, "collector", "collector_unavailable", "server_error", logging.ERROR)

    def health(self, dependency: str, state: int) -> None:
        if dependency not in DEPENDENCIES or type(state) is not int or state not in {-1, 0, 1}:
            raise ValueError("Unsupported dependency health")
        try:
            self.dependencies.labels(self.service, dependency).set(state)
            self.checked.labels(self.service, dependency).set(time.time())
        except Exception:
            emit(self.service, "collector", "collector_unavailable", "server_error", logging.ERROR)

    def queue(self, name: str, count: int) -> None:
        if name not in QUEUES or type(count) is not int or count < -1:
            raise ValueError("Unsupported queue observation")
        self.queues.labels(name).set(count)

    def render(self) -> bytes:
        return generate_latest(self.registry)
