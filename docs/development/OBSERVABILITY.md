# Private synthetic observability

## P1-22 source extension

Existing private metric listener, loopback view and monitoring definitions now
include provider local transport attempts/latency, explicit-budget denials and
technical webhook/sync/quality evaluations. The dashboard has12 panels and9
development investigation rules. This does not install or activate a collector,
Grafana, a worker, a provider, a new port or a public operations API. The original
P0-13 evidence and deployed-source descriptions below remain historical.

Read [the exact cost model](../providers/PROVIDER_COST_MODEL.md): reservations,
local HTTP attempts, exact quoted estimates and actual invoices are different.
No rates or monthly caps are selected by default. Unknown prices remain unknown;
quota denial prevents financial dispatch, while required privacy cleanup remains
independent. No quote or monetary amount is exposed through metric labels.

`Telemetry.workload(kind,count,oldest)` accepts closed aggregates only. The
restricted worker sampler returns its own assigned sync/webhook pending counts
and actual oldest local timestamps. Sync count includes all active assigned work;
its timestamp is the oldest persisted `sync_runs.started_at` only when every
active run has started. If any has not started, the oldest timestamp remains
unknown: the existing schema has no work-creation timestamp. Webhook age uses
the persisted event receipt time. Sync dispatch invokes that sampler; P1-21
owns the equivalent privacy-job sampler. An unavailable observation is -1, not
zero. Age describes local started work or event receipt, never source freshness, bank-delivery
latency or a promised deletion deadline. Quality evaluations are ephemeral:
their measured duration/error count does not invent a global quality backlog.

Source worker CLI may attach the existing private metrics monitor when explicitly
enabled. Each worker parent still needs a separate canonical metrics directory
and port; do not share one lease/port between demo, sync, privacy and other workers.
The monitor passively observes only the queues registered by its trusted factory.
Historical backfill consumes only its own queue with concurrency1/prefetch1;
P1-21 deletion/export uses independently configured consumers/capacity.
Queue names alone do not prove starvation protection: integrated actual broker
fault/pressure evidence is required after combining those tasks.

Additional alert meanings:

- Any configured-budget denial: inspect the authorized scoped policy/unknown
  quote evidence. Do not silently raise a cap, substitute zero or force refresh.
- Provider recurring-failure rule reuses the existing development technical rate
  threshold; it does not define a vendor SLA or trigger an automatic replay.
- Pending privacy queue with no consumer: investigate the private target and
  dedicated consumer; backfill must not take its slot.
- Unscoped financial attempt: investigate missing durable scope wiring. A
  required credential-revocation cleanup can be explicitly unscoped when its
  accounting store is unavailable; it is not a financial-budget exemption API.

No default spend alarm, new deletion duration or customer-facing latency guarantee
is adopted. Inspect known pending age in the private dashboard; a stronger
age-based alert needs its actual approved policy. Definition/unit validation is
distinct from a running Prometheus/Grafana or delivered alert notification.

The planned [system-administration console](../product/SYSTEM_ADMINISTRATION.md)
must reuse this private diagnostic substrate under its [separate delivery plan](../implementation/SYSTEM_ADMINISTRATION_PLAN.md).
It adds no current operator grant, collector, host route or mutation capability.
Do not expose the unauthenticated private scrape listener to implement a dashboard.
Technical event access remains minimum-field and environment-authorized; incident
workflow is not permission to execute a recovery command. P1-22's existing
diagnostic/usage task remains distinct from the conditional action gateway.

P0-13 adds structured API/worker events, bounded technical metrics and local
monitoring definitions. The separately authorized review API rollout is recorded
in the [publication receipt](../implementation/review-environment/P0-13_PUBLICATION_RECEIPT.md).
No production SLA, external telemetry or bank monitoring is enabled. Read the
[privacy/field contract](../security/TELEMETRY.md) before collecting or sharing logs.

## Runtime and private access

Native defaults: FINCOPILOT_METRICS_ENABLED=0,
FINCOPILOT_METRICS_BIND=127.0.0.1, FINCOPILOT_METRICS_PORT=9001. Enabled accepts only
0/1; bind permits loopback or0.0.0.0 for an isolated container. The API is the
existing single-process Uvicorn runtime. It refuses a worker multiprocess
directory. API port8000/OpenAPI/error response/client contracts stay unchanged;
GET /metrics on the API returns404.
Use the packaged fincopilot-api serve / python -m fincopilot_api.worker entrypoints:
they install the safe logging configuration. An alternate ASGI/Celery launcher
must install telemetry.events.configure_logging and disable access/payload logs
before processing requests; importing an application factory does not configure
another host process's logging handlers.

Compose API and opt-in worker enable9001 inside the private service network;
neither publishes it. Existing host/Caddy settings do not route this listener.
No local collector container was added or started. Deployment of any changed
service or collector remains a separate operator action. Do not expose9001 to
the LAN or internet. For a native local process choose separate API/worker
loopback ports19001/19002. For containers collect on their private network, or
use separately approved loopback forwarding plus SSH; no new shared port mapping
is assumed by this runbook.

Worker metrics additionally require PROMETHEUS_MULTIPROC_DIR set **before Python
starts**, to a unique private canonical0700 directory under /tmp with an existing
parent. Compose uses /tmp/fincopilot-metrics on its existing tmpfs. One worker
parent per directory/port; the exclusive lease rejects a second parent. Startup
cleans only recognized owned metric files after validating the whole directory.
Do not share it with API, other workers or arbitrary files. Counters reset on
parent restart; no durable exactly-once metric accounting is claimed. Worker
authority, queue/retry configuration and durable effects are unchanged.

## Reproducible views

With the normal workspace dependencies installed, the one-shot local view is:

```sh
uv run --frozen --no-sync python scripts/telemetry-view.py \
  --api http://127.0.0.1:19001/metrics \
  --worker http://127.0.0.1:19002/metrics
```

It prints fixed service summaries: reachability, observed attempts, mean technical
duration (null with no observations), latest dependency states and ready message
counts. Only explicit HTTP loopback /metrics URLs without credentials/query/
fragment are accepted; proxies and redirects are disabled. Unreachable, invalid
or oversized responses produce reachable:false and null values, never fake zero
or exception content. It creates no persistent metrics database or external call.
The real API/private-worker integration test executes this view.

[Prometheus configuration](../../infrastructure/monitoring/prometheus.yaml) and
[alert rules](../../infrastructure/monitoring/alerts.yaml) use fixed private
api:9001/worker:9001 targets. Run an already approved local Prometheus on that
network with both files mounted together; never use an external SaaS target.
[Grafana dashboard definition](../../infrastructure/monitoring/grafana-dashboard.json)
is importable with that local Prometheus as the default datasource. Six panels
show target health, dependency states, attempt rates, p95 technical duration,
ready backlog and consumers. These are reproducible definitions, not a claim
that Prometheus/Grafana are installed or that a hosted dashboard was tested.

Counters/histograms use service/operation/outcome; other metrics use fixed
dependency/queue labels. There are no customer filters or free-text variables.
Mean/p95 are technical timing only. Retries/duplicate delivery count as attempts;
inspect the authorized durable ledger for the actual single effect.

## Investigating failure

The server-generated response X-Request-ID is the API request_id. Compute
trace_key(UUID(request_id)) with telemetry/events.py to locate its opaque
correlation_id in private API and worker JSON events. Each event has a separate
span_id for a request/task attempt; this is lightweight internal trace context,
not a distributed tracing backend. No raw exception details or financial payload
can be recovered from telemetry. Inspect only authorized synthetic scoped records.

Liveness /health is independent of dependency readiness. Call /ready through the
existing private API path to refresh actual database/cache/identity observations;
scrapes retain the last state/check time. Unknown=-1, down=0, ready=1. An expired
check time is stale; it is not a current health claim. Worker broker polling runs
about every5 seconds with bounded connection/socket waits. Broker loss records0
and unknown queue/consumer counts. Shutdown or SIGKILL makes its private target
unreachable; use Prometheus up=0, not a stale worker-ready gauge. A running
collector/consumer cannot prove authority/consent or successful durable progress.

Development alert targets: target/dependency unknown or unavailable15s; readiness
observations older than300s for15s; ready backlog>100 for30s; retry/terminal/error
rate>0.1/s across5m for30s. Tune only against reviewed synthetic workloads. These
are operator investigation thresholds, not contractual SLAs or production paging.

## Checks and limitations

```sh
uv run --frozen --no-sync pytest -q tests/backend/unit/test_telemetry.py
uv run --frozen --no-sync python scripts/verify-workers.py
uv run --frozen --no-sync python scripts/verify-backend.py --isolated-only
```

Linux tests cover actual prefork aggregation/directory lease. The isolated worker
harness verifies installed worker+telemetry source hashes, real PG/RabbitMQ
correlation, duplicate attempts, private local view and stopped-worker loss.
It uses generated test credentials, the existing resource lock and nonce-owned
temporary containers. It never reads live .env or changes the review stack.
Full redaction/health/cardinality/API regressions and exact results are in the
[task report](../implementation/phase-00/reports/P0-13_REPORT.md).

Telemetry starts no exporters from OTEL variables and stores no logs outside
normal operator-controlled process output. Future retention/collection/export
changes and tenant-visible logs need their own privacy/security review. P0-11
must consolidate this contract into its threat model; P0-15/16 must validate the
actual approved deployment. No additional service credential is needed here.

References checked for the pinned prometheus-client0.26.0:
[multiprocess lifecycle](https://prometheus.github.io/client_python/multiprocess/),
[HTTP exposition](https://prometheus.github.io/client_python/exporting/http/),
[bounded metric labels](https://prometheus.io/docs/practices/naming/).
