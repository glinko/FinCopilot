"""Label-free elapsed times for analytical projections, never source timestamps."""

import logging

from prometheus_client import CollectorRegistry, Histogram

from fincopilot_api.telemetry.events import emit


class ProjectionMetrics:
    def __init__(self, registry: CollectorRegistry):
        self.age = Histogram(
            "fincopilot_analytics_projection_age_seconds",
            "Age of revalidated captured quality insights at read evaluation",
            buckets=(1, 10, 60, 300, 900, 3600, 21600, 86400, 604800),
            registry=registry,
        )
        self.lag = Histogram(
            "fincopilot_analytics_rebuild_lag_seconds",
            "Elapsed time from job evaluation to completion on committed rebuilds",
            buckets=(0.1, 0.5, 1, 5, 10, 30, 60, 300, 900, 3600),
            registry=registry,
        )

    def observe_age(self, seconds: float) -> None:
        try:
            self.age.observe(seconds)
        except Exception:
            emit("api", "collector", "collector_unavailable", "server_error", logging.ERROR)
