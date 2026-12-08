# Technical telemetry privacy contract — P0-13

P1-22 source addendum: preserve the exact log fields and private network boundary.
Closed technical operations additionally include webhook/sync/quality. Provider
metrics additionally use fixed provider={quiltt,mock}, scope={scoped,unscoped},
and workload kind={webhook,sync,enrichment,quality,privacy_export,privacy_delete};
none is a customer selector. Dependency enum additionally includes privacy.
Queue labels extend to initial/historical/incremental/sync_failed/events/
events_failed/privacy_delete/privacy_export/privacy_delete_failed/
privacy_export_failed. Unknown remains -1; a queue is observed passively only by
its configured worker, never created or consumed merely for monitoring.

No account/user/tenant/configuration/binding/run/quote ID, merchant, monetary
amount, upstream URL/cursor/token or arbitrary error becomes a metric label.
The separate FORCE-RLS usage ledger contains minimal scoped references for
authorized accounting; it is neither log output nor a new operator financial
access grant. Direct app/worker table access is revoked. See
[provider cost and lifecycle contract](../providers/PROVIDER_COST_MODEL.md).
P1-21 export/erase includes all three usage tables; no usage receipt retention
after erasure or automatic external telemetry collection is approved.

## Planned system-administration console boundary

The 2026-12-08 [system administration record](../product/SYSTEM_ADMINISTRATION.md)
and [draft plan](../implementation/SYSTEM_ADMINISTRATION_PLAN.md) reuse this closed
technical contract. They do not expose the private metrics listener, add identifier
labels, collect raw logs/payloads or grant financial access. A future authenticated
console needs its own current operator/environment grants and bounded projection.
Tenant operations metadata, if authorized, comes from a separate minimum-field
registry; it is not a tenant/user/source dimension in technical events or metrics.
Incident notes and actions must preserve this privacy boundary, not become an
alternative raw-payload store. Existing operator-only telemetry below is unchanged.

## Current technical contract

This is operator-only technical telemetry for synthetic development. It grants no
tenant, workspace, source or financial-data access. The application has no user
log/search/metrics API. Access to the host, private collector or exported log
files requires separate operator authorization; do not put them in the customer
portal or attach them to public issues. Tenant membership, attribution and
consent remain independent of monitoring access (ADR-014 / WL-25).

## Allowlist and linkage

API/worker JSON events contain exactly timestamp, service, severity, operation,
error_code, outcome, request_id, correlation_id and span_id. Service is api/worker;
operations, outcomes and codes come from closed enums in telemetry/events.py.
Unknown library warnings/errors become a constant internal_event. Formatting
never reads raw message/args, logger name, arbitrary extras or traceback. Library
INFO messages and access logs are disabled; exceptions are not serialized.
This configuration is installed by the packaged runtime entrypoints. Alternate
host launchers must apply it before processing; importing create_app alone does
not replace an embedding host's logging configuration.
No bodies, headers, cookies, query strings, paths, bank facts, credentials, tokens,
user/tenant/source identifiers, email, merchant or amounts are captured.

Each API request receives a fresh server UUID (existing X-Request-ID contract).
Caller correlation headers are ignored. An active API publish places that UUID
in the existing typed worker envelope; it changes no identity, tenant, scope,
purpose or authorization field. Logs link API and worker through a namespaced
SHA256 prefix of the envelope correlation UUID; spans are fresh per execution.
The worker does not log the raw broker correlation UUID. ContextVar state resets
on completion/error/retry so one task cannot inherit another task's context.
These are technical linkage identifiers, not anonymization, identity or access
tokens. Do not derive them from customer identifiers or expose an operator trace
to another tenant. Broker contents and scoped durable execution rows retain the
existing worker access/retention controls; this task adds no financial store.

## Metrics and storage

Only a custom Prometheus registry is served. No default process, PID, Python,
hostname or environment collector, exemplars, automatic instrumentation, payload
capture, SaaS SDK or external exporter. Operation/outcome/dependency/queue/service
labels have fixed enumerations; histogram le has fixed buckets. No identifiers,
including hashed identifiers, paths or error text may become labels. Prometheus
may add its fixed operator-configured target/job labels. External OTEL variables
do not enable an exporter in this implementation.

The separate metrics listener is disabled by default and binds loopback by
default. Compose enables port9001 only inside the existing private network; no
host port or Caddy route is added. There is no main API /metrics route. The
listener has no tenant authentication and therefore must stay private. Its GET
accepts exactly /metrics; query variants fail closed. Failure responses/logs
contain fixed codes. Collection is bounded to1MiB and socket reads to2 seconds.

Worker prefork counters/histograms aggregate through prometheus-client mmap
files; mostrecent gauges avoid PID labels. One parent holds an exclusive file
lease for its canonical owned0700 directory under /tmp. Startup refuses links,
unexpected files, wrong ownership/mode or a concurrent parent before removing
only known owned regular metric .db files. No recursive cleanup, financial data
or persistent database reset. Keep this ephemeral directory on private tmpfs;
metrics reset on restart and are not a financial audit trail. Dead-child attempt
counters remain until the next parent start; queue/health gauges describe the
latest actual parent observation.

## Health and failure meaning

Health -1 means unknown,0 observed unavailable,1 observed ready. Actual check
timestamps allow stale observations to be detected. Readiness probes observe
database/cache/identity concurrently under the existing deadline; cancelled
checks remain unknown. Scraping alone does not perform those dependency checks.
Worker polling observes the actual broker, ready main/failed message counts and
consumer count; broker failure makes counts unknown, never zero. Ready counts
exclude unacknowledged messages. Target loss is measured by scrape failure/up=0;
a killed worker cannot reliably emit its own final health event. A process
heartbeat is not evidence of source consent, worker authority or financial-data
freshness. Counters measure attempts, including duplicates/retries, not effects.

## Threat-model handoff

P0-11 must integrate T-016/log leakage, technical-ID linkage, tenant-separated
operator access, cardinality abuse, private-network misuse, metric-file ownership,
stale health and collection failure into its final threat model. This contract
and redaction/integration tests are current mitigations, not P0-11 acceptance.
No complete THREAT_MODEL.md is invented here. See the
[observability runbook](../development/OBSERVABILITY.md) and
[P0-13 evidence](../implementation/phase-00/reports/P0-13_REPORT.md).
