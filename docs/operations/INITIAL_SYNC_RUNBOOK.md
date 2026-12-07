# Initial/history worker — synthetic recovery and opt-in operation

See the [contract](../architecture/INITIAL_HISTORY_SYNC.md) and actual
[P1-11 report](../implementation/phase-01/reports/P1-11_REPORT.md). Default API,
Compose and review deployment enable no importer. Code verification is separate
from provider-hosted validation and environment enablement. Use existing isolated
development/synthetic resources and test institutions only; never customer data.

## Explicit preparation

Verify the actual tenant Owner, current financial consent, independently verified
source/accounts, active original namespace, Profile/configuration/context and
acquisition lifecycle. Unknown/expanded Profile inventory must be reconciled
through the existing connection/account setup first. Merely knowing a Profile ID,
being a tenant administrator, or having an allocation grants no source access.

Assign an existing active least-privileged worker principal to the exact tenant.
For notification-driven starts, independently enable a generation-matched P1-10
subscription assigned to that principal and verify its signed Sandbox delivery.
The dispatcher does not enable/create subscriptions or bootstrap consent. Direct
server scheduling uses initial_sync.schedule inside an actual verified Owner
transaction; it cannot be driven by an arbitrary broker payload.

Prepare a Linux-owned0600 JSON file outside Git with only cursor_key (dedicated
random32-byte key encoded as64 lowercase hex) and sources (at most16 descriptors).
Each source has tenant_id, binding_id, expected environment_id and provider:
reference, api_key, environment=sandbox, api_version=2026-04-01. Use existing
approved Sandbox secret custody; never print/dump the model or place values in
dotenv, an example, shell arguments or queue message. The actual API-key mode/
Environment is introspected before reading. File/key possession grants no source
authority. Preserve the dedicated cursor key until its authorized runs are closed;
an unmatched key fails closed and cannot silently reset a checkpoint.

Set FINCOPILOT_SYNC_CONFIG_FILE to that absolute protected path and use the
existing private WorkerConfig environment (broker URL, restricted worker DB URL,
principal UUID, instance guard). Containers need a separately configured read-only
secret mount; none is added to deployed Compose. Actual target guard must be
development/synthetic/fincopilot-dev and the selected instance. Review/production
databases, arbitrary hosts/URLs/modules and production provider keys are rejected.

## Explicit commands

From the verified source environment, independently run the needed consumer:

```text
python -m fincopilot_api.worker.initial_sync worker --kind initial
python -m fincopilot_api.worker.initial_sync worker --kind historical
```

These consume separate queues at concurrency1/prefetch1, with no result backend,
remote control or raw-data task arguments. Reserve capacity for existing privacy/
initial consumers; do not enable unbounded history processes. One bounded
notification/recovery dispatch, substituting the actual authorized local UUID:

```text
python -m fincopilot_api.worker.initial_sync dispatch --kind initial --tenant <UUID>
python -m fincopilot_api.worker.initial_sync dispatch --kind historical --tenant <UUID>
```

No polling service/timer is installed. Each call respects the current principal,
source, active lease and persisted retry deadline; it does not replay terminal
work. A caller-managed trusted Mock reader can use create_sync_worker directly;
the CLI has no arbitrary fixture/module loader or production fallback.

## Recovery and interpretation

Read authorized status/protected minimized metadata. Display stage/pages/accepted
observations/created records/issues and actual observed dates. Keep total and
percentage unknown. A completed traversal does not prove complete history, fresh
bank data, removal, balance or enrichment. Do not erase older records to make a
snapshot reconcile; P1-13 owns evidence-based reconciliation.

After worker/process/broker loss, preserve checkpoint/ciphertext and allow the
120s lease to expire, then republish eligible work through the bounded dispatcher.
A duplicate after a committed page resumes its next cursor or finishes idle;
never manually advance/reset a checkpoint, reuse a stale claim or rewrite pinned
authority. Transient failures have persisted cooldown and at most5 claims per
page, plus bounded broker retries; valid Retry-After is not shortened by a poll.
After terminal/exhausted failure, inspect only static reason/generation metadata,
correct the actual condition and schedule a new explicit intent. Closed work
cannot be reactivated. A new run starts a fresh authorized traversal.

Consent/source/tenant/Owner loss stops new acquisition and persistence. Regrant or
repair does not reauthorize an old captured proof. Unknown inventory requires
account setup and a new proof, not a Profile-wide read on partial authorization.
Conflicting source facts become minimal reconciliation issues while existing
canonical facts/user decisions remain. Enrichment failures cannot block valid
source persistence because enrichment is absent from this read projection.

Rollback stops only these opt-in consumers/dispatchers and removes their protected
configuration from runtime. Preserve financial history, issues, receipts, cursor
keys and the original data. Schema0019 refuses destructive downgrade; use a
reviewed additive forward repair or protected isolated restore. P1-21 must handle
ordered authorized erasure/export and restore suppression for all new derivatives;
no duration, deletion completion or customer-data readiness is promised here.

## Incremental polling — P1-12

See [request/cooldown contract](../architecture/INCREMENTAL_SYNC.md). Explicit
Owner enrollment through incremental_sync.enroll binds a current source, assigned
tenant worker principal, idempotency UUID and interval (default900 seconds).
It neither starts a service nor enables a provider. A local incremental_sync.request
rereads available data; it does not call unsupported Quiltt refresh mutations.

Using the same protected registry and development/synthetic instance guard:

```text
python -m fincopilot_api.worker.initial_sync worker --kind incremental
python -m fincopilot_api.worker.initial_sync dispatch --kind incremental --tenant <UUID>
python -m fincopilot_api.worker.initial_sync poll --kind incremental --tenant <UUID>
```

The optional poll process dispatches bounded due/recovery work every30 seconds;
terminate it to stop recurrence. An error exits with sanitized diagnostics and
durable state remains for the next authorized invocation. No process/timer is
installed here. Keep incremental and privacy capacity separate from history.

Status shows requested/completed barriers, active/last runs, next due, shared
cooldown and static error. Later requests need another pass. A completed traversal
with normalization/revision issues is not complete/reconciled history. Check both
policy and authorized run status; P1-13 owns unresolved changed-source facts.

Retry-After applies across bindings using the same tenant/provider configuration,
including initial/history work. Do not manually reset cooldown or cursor state.
Exhausted/terminal policies need investigation, current-owner stop/cancel of prior
work if necessary, then a fresh enrollment UUID. Explicit stop fences the active
pass; retry a concurrent-state conflict instead of guessing another run. Regrant
never rebinds an old proof. None of these actions deletes financial history.

The new Finicity/MX Dashboard Connector remains a separate Sandbox test capability;
its configuration is not proof that this app's Mock-only linking contract accepts
either upstream. Verify that extension independently before app use. Live banking,
production data, external paid processing and deployed worker activation remain
outside these commands' authorization.


## P1-13 explicit reconciliation

After applying0021, page transactions also retain minimal normalized bank
observations. `reconciliation.candidates` is a bounded internal Owner query;
`apply` selects an observed version with expected source revision and request UUID.
No amount parameter exists. `link_accounts` and `choose_source` require independently
authorized scopes and explicit identity/cutover intent. See the
[lifecycle contract](../architecture/TRANSACTION_LIFECYCLE.md). No HTTP action or
scheduled repair is activated. Stop consumers for rollback; preserve evidence and
use forward repair/protected isolated restore. Never infer deletion from absence.
