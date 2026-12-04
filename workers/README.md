# Worker boundary

P0-12 owns background execution after its hard dependencies are accepted.
P0-12 implements `fincopilot_api.worker` in the existing API package with a separate
Celery process, RabbitMQ and private synthetic-only scopes. Compose is opt-in;
no shared deployment is claimed. See the [runbook](../docs/development/WORKERS.md)
and [report](../docs/implementation/phase-00/reports/P0-12_REPORT.md).
