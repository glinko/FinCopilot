# P0-12 synthetic worker

P1-18 adds a separate opt-in `fincopilot_api.worker.events` entry point and
`EventDispatcher.dispatch_once` for protected operator configuration. See
[domain event contract](../architecture/DOMAIN_EVENTS.md). Existing worker URLs,
principal and synthetic environment guards apply. Queue `fincopilot.domain_events.v1`
is durable quorum JSON, with its own failed queue and receipt-only SQL function.
There is no enabled subscription, scheduler or live worker deployment by default.
Expired60s leases recover on the next bounded dispatch;10 failed claims become
dead_letter. Never repair by editing source authorization/proof or replaying a
payload from logs. Existing queues and demo/provider scopes remain separate.

`fincopilot_api.worker` uses the existing modular-monolith package, running in a
separate Celery 5.7.0 process/container. Only `fincopilot.synthetic_demo.v1` exists;
no financial job, user impersonation, bank synchronization or external AI call.

## Contract and service authority

JSON envelopes contain exactly six fields: integer `version=1`, `tenant_id`,
`scope_ref`, `scope_version`, `operation_id`, `correlation_id`. UUIDs are references,
not authority. Unknown/extra fields, bool versions and large inputs are discarded
without logging/storage of bodies. Producer validates before publishing. No
financial records, credentials, user roles or owner identity travel in messages.

Configuration requires a private RabbitMQ URL, worker-only DB URL, explicit service
principal and owned synthetic-development instance. Login must be `fincopilot_worker`,
never app/migrator/admin. Errors/reprs hide credentials; no production/review fallback.

Additive migration `p012_0009` follows immutable `review_0008`. Private FORCE-RLS
worker tables hold principals, scopes, completion/failure and fictional effects.
Worker/app have no direct table grants. Worker can call only two fixed definer
functions; no app schema, financial writer or SET ROLE app access. DB `session_user`
must match the approved service principal. No tenant/user GUC impersonation.

Server resolves active tenant/principal/source/captured owner/purpose/generation/
expiry. Owner's tenant and workspace memberships are independent checks. Tenant
admin is not service authority. Scope roots are immutable; status/expiry changes
must advance generation. Every delivery owns/disposes its own session. Authorization
share locks remain through atomic effect + completion, with a second scope check;
revocation serializes with commit. Idempotency key is tenant + scope + operation.
New generations cannot repurpose a completed operation. Only `synthetic_demo` is
allowed; P0-11/Phase 1 must finalize consent before financial jobs can be added.

P0-11 adds exact `consent_id` + `consent_revision` bindings to each scope, from
the actual Owner's explicit active `synthetic_demo` grant under phase0-synthetic-v1.
Both fields are immutable; use a new reviewed scope for a new grant. Old NULL
bindings fail closed; role configuration/enrollment never creates consent. The
worker holds matching consent SHARE locks through effect/completion. Revocation
updates only consent, so old queued scopes remain denied even after regrant.
This still permits no financial job. See [privacy setup/race semantics](PRIVACY.md).

## Delivery and recovery

Persistent JSON + publisher confirms use explicit durable quorum queues:
`fincopilot.synthetic.v1` and operator-only `fincopilot.synthetic.failed.v1`.
Producer declares both first. Only main is consumed. Automatic unknown queues,
pickle/YAML, remote control, task events and result backends are disabled. Prefetch
and concurrency are one; soft/hard limits are 20/25 seconds.

Late ACK follows atomic SQL commit. Crash after commit is redelivered and returns
`duplicate` without a second effect. This is at-least-once delivery with idempotent
effects, not exactly-once transport; the sample has no external side effect.

Only connection loss, serialization/deadlock, lock timeout and cancellation retry:
at most three application retries, exponential jitter capped at 30 seconds. Scope/
operation denial is terminal. Valid terminal/exhausted envelopes go to failed queue;
sanitized failure is durable when authorized DB access is available. Completion is
never overwritten. Malformed bodies are discarded rather than dead-lettered.
Static log formatting omits bodies/arguments/exception text/tracebacks, including
Celery/Kombu rejection logs. P0-13 owns reviewed structured lifecycle telemetry.

Worker loss/hard timeout requeues the original message; quorum delivery limit five
bounds crash loops and routes exhausted delivery to failed queue. Celery worker-loss
republish mode is disabled so the broker counter remains authoritative. Never
automatically replay failed messages or purge live queues to fix health. Inspect
scope/generation/expiry and completion first; preserve operation ID to determine
whether commit occurred. Failed state needs explicit operator reconciliation.
Check broker running/alarms, ready/unacknowledged/consumer counts AND reviewed
synthetic completion; process liveness or an empty queue alone proves little.

## Opt-in setup and validation

Implementation does not deploy to the shared environment. On a separately approved
owned dev target, apply the approved migration and run
`uv run --frozen --no-sync python scripts/configure-worker.py`.
It verifies target/ownership, refuses an existing role/config, creates a separate
password and mode0600 ignored `.env.worker`, and grants only reviewed functions.
It does not start services or enroll a tenant/scope. Interrupted setup may leave a
role without configuration: reconcile explicitly, never blindly rotate/adopt it.

Operator explicitly enrolls `worker.principals` with reviewed tenant/DB role, then
`worker.scopes` with principal, same-tenant source, actual authorized owner, purpose
`synthetic_demo`, generation, bounded expiry and the Owner's explicit consent ID/
revision described above. Unbound legacy scopes remain denied. Add its principal UUID to private
`FINCOPILOT_WORKER_PRINCIPAL_ID`. No default tenant, email matching or bank key.
Re-enabling authority requires explicit generation/scope review before replay.

P0-11 reproduced a startup race in the disposable broker: a root health CLI could
create an Erlang cookie unreadable by the non-root server. Its test overlay waits
for the server cookie and runs both health checks as rabbitmq. Shared opt-in
Compose retains its inherited root-CLI pattern; the infrastructure/maintainer
owner must review/fix it before shared RabbitMQ/worker enablement. No shared
startup/rollout was verified or changed by this task; see RISK-13.

Build exact approved source with the API Dockerfile runtime target, tag
`fincopilot-worker:dev`, and explicitly start Compose profile `worker` under its
deployment authorization. Default `make up` does not start it. No host port/result
store. Shared migration/role/cutover operations retain approval/recovery gates.

The P0-14 Debian/system-Psycopg candidate therefore applies to worker runtime and
disposable worker test images as well: C-only driver and Debian libpq/OpenSSL,
with `PSYCOPG_IMPL=c` and no operator binary profile. See the
[backend dependency contract](BACKEND.md). A passing local candidate does not
replace any existing worker image or authorize enabling the shared profile.

```sh
uv run --frozen --no-sync pytest -q tests/backend/unit/test_worker.py
uv run --frozen --no-sync ruff check apps/api/src packages/financial-domain/src tests/backend
uv run --frozen --no-sync mypy
uv run --frozen --no-sync python scripts/verify-workers.py
uv run --frozen --no-sync python scripts/verify-backend.py --isolated-only
```

Worker harness tests actual PG/RabbitMQ/processes with per-run generated secrets,
nonce labels, serialization lock, internal network, resource caps and tmpfs DB/
broker. No host ports or persistent volumes. Test-only crash injection is in
`tests/backend/integration/worker_probe.py`, copied only to test images. Runtime
has no failure flags. Baseline harness adds clean install, recovery and DB-loss
checks. Isolated harnesses never read live `.env` or replace shared images/data.

P0-14's candidate shared Compose healthcheck runs as the broker identity after
checking that its server-owned cookie exists and is readable. All three shared
diagnostics remain required. `python scripts/verify-rabbitmq-health.py` proves
absent-cookie refusal and cold-start readiness using only nonce-owned tmpfs/no
host ports. The logical3GiB tmpfs ceiling accommodates the existing2GiB disk
alarm; actual broker memory remains capped at512MiB. Existing shared volumes are
never repaired, chowned or reset by this test. No new credential is needed;
independent source review and a separately scoped shared rollout precede enabling
the currently disabled review RabbitMQ/worker. See RISK-13 and the P0-14 report.

P0-13 adds [private metrics and safe trace linkage](OBSERVABILITY.md). Runtime
metrics are opt-in, aggregate actual prefork attempts through a private tmpfs
directory and never replace durable execution/effect evidence. The isolated
worker harness enables them on process loopback only; Compose has no host
metrics port. Review the [telemetry privacy contract](../security/TELEMETRY.md).

Checked official references: [Celery ACK/retry settings](https://docs.celeryq.dev/en/stable/userguide/configuration.html),
[Celery tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html),
[RabbitMQ poison-message handling](https://www.rabbitmq.com/docs/quorum-queues#poison-message-handling).

## P1-10 separate opt-in notification worker

The P0-12 demo worker and its two fixed demo functions remain unchanged. A separate
`python -m fincopilot_api.worker.webhooks` factory/entrypoint consumes only
fincopilot.provider_notification.v1 on its own persistent quorum queue. The worker
role gains only worker.webhook_consume for an active, explicitly assigned tenant-
scoped principal/subscription/claim, with current source/consent proof checks.
No app-table read/write, impersonation or financial importer is added. Ready means
durable notification wakeup only. Publisher/consumer are not started automatically.
See [setup and recovery](../architecture/WEBHOOK_INBOX.md). The strict worker test
profile now requires the new real notification case; backend-current permits its
single enumerated broker-only omission, while workers permits no omissions.

The274-case full isolated worker profile has a900-second aggregate execution
budget after a600-second run timed out. Per-SQL/task/retry limits and strict
zero-skip worker evidence remain unchanged; this does not relax application SLOs.

## P2-21 opaque analytics invalidation

The event entry point now calls the fixed
`worker.analytics_invalidation_consume` wrapper. It delegates original delivery
validation to the unchanged `worker.event_consume`, then records one private
current-generation notice. Four-reference messages, principal/claim checks,
queues, retries and existing transport limits remain. This gives the receipt
worker no financial SELECT/DML or Owner impersonation. No subscription, scheduler
or deployed process is enabled automatically.

Actual Owner-context rebuilds reuse canonical recurring/insight producers under
current source/consent checks and an atomic generation checkpoint. Autonomous
background financial access is separately authorized by accepted ADR-028 and
implemented by the separate analytics job factory, never by this metadata wrapper. See the
[current contract](../architecture/ANALYTICS_INVALIDATION_AND_REBUILD.md) and
[source-bound task evidence](../implementation/phase-02/reports/P2-21_REPORT.md).

The original demo-only `configure-worker.py` intentionally grants only its fixed
demo functions. Creating that optional role after later schema migrations does
not enroll an event subscription or enable this consumer. A separately authorized
event setup must verify the current schema, explicitly grant the fixed wrapper
to its restricted role when needed, and enroll its current principal/subscription.
No generic configurator, migration or application startup enables it by default.


## Limited Sandbox analytics execution

See the [service job contract](../architecture/ANALYTICS_SERVICE_JOBS.md). The
separate `fincopilot_api.worker.analytics` factory requires an explicitly supplied
`AnalyticsWorkerConfig` and trusted `AnalyticsJobPolicy` registry. Its database
login is `fincopilot_analytics`, not the receipt worker or application/migrator.
No import, application startup or migration enrolls accounts or starts a worker.
Hosted activation remains a separate authorized operation.

An authenticated Owner application adapter calls `analytics_job_authority.authorize`
with explicit accounts, report/support dates, policy key and
`policy.enrollment_bounds(query, supporting_plan_ids=...)`. The adapter must obtain
actual current Owner authorization; it must not manufacture a Principal or set
Owner identity from a queued message. Required supporting plans are explicit.

Trusted server startup supplies `{policy.key: policy}` to
`create_analytics_worker(config, policies)`. `AnalyticsPublisher` publishes only
four UUID references. `reconcile_and_publish` performs a bounded metadata pass;
repeated passes converge through stable generation-bound attempts and persisted
claims. It does not scan a second ledger. A trusted runtime may invoke the pass
periodically; this change does not add or activate a scheduler.

Private rotating cursors keep unknown-policy grants from starving later grants.
Scope denial and exhausted retries retire only the exact claim/current generation
with a closed failure reason; they do not create a successful result. Inspect the
sanitized failure disposition before changing the trusted registry or renewing
explicit Owner enrollment. Corrected inputs create a new eligible generation.
Do not bypass the bounded retry policy by continuously publishing a failed claim.

The isolated harness provides `FINCOPILOT_SCENARIO_ANALYTICS_DATABASE_URL` for
DB-only tests and `FINCOPILOT_ANALYTICS_DATABASE_URL` for broker tests. Fresh
credentials stay in private temporary configuration. The clean-migration profile
also verifies installation without the optional analytics login. Worker tests
require real persistent delivery, child loss after commit/before acknowledgement,
replacement processing and zero permitted skips. SQL/task/retry deadlines retain
their existing limits. Load/1M remains deferred, not a passing result.

The expanded scoped regression contains464 real DB/broker scenarios, including
all61 rebuild diagnostics. Its aggregate test-command budget is1800s and the
owned disposable runner lives at most2100s for startup/cleanup. These process
budgets do not change statement1500ms, lock1000ms, individual job15/20s or bounded
retry limits. Closed failure summaries retain exception classes, SQLSTATE,
function names and fixed-table count metadata without financial payloads.
