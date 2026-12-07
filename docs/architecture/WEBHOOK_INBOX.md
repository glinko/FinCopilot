# Durable provider inbox and notification handoff — P1-10

`p110_0018` appends to `p107_0017`; all17 earlier migration bytes are preserved.
Reuse append-only `app.webhook_events`, exact source bindings and existing roles.
No bank table, source writer, namespace identity, consent purpose or financial
revision semantics changes. [Security contract](../security/WEBHOOK_SECURITY.md).

## Receipt

The API verifies raw bytes before selecting minimal notices. A single PostgreSQL
transaction resolves and locks each source and inserts inbox+delivery metadata.
An error anywhere rolls back the entire batch. A204 follows commit, without a
broker operation in the request. The minimized semantic digest distinguishes a
conflicting reused event ID from the same event retried in another batch or JSON
format. Deduplication is `(tenant,binding,external_event_id)`; different source
namespaces remain independent. Never match events by amount, date or merchant.

`webhook_subscriptions` is operator-maintained only, disabled by default, scoped
to an exact configuration generation and SANDBOX Environment. It contains no
signing secret. Changing enabled state/worker assignment increments its generation;
identity/configuration/Environment are immutable. Key rotation is an independent
protected-file operation with bounded overlap.

`webhook_deliveries` holds the inbox FK, subscription generation, captured source
proof, actual occurrence timestamp, optional date range, delivery state/attempts,
opaque claim UUID, lease and completion time. No raw payload, provider token,
financial amount, balance, merchant or arbitrary metadata is retained. Source
proof contains only local references and current generation/revision evidence.
These are private operational records, not a new financial data store.

## Dispatch and recovery

`WebhookGateway.dispatch_once` claims a bounded batch under SKIP LOCKED, commits
leases, then publishes outside database locks. The Celery publisher uses a
separate persistent quorum queue and confirms publication. Connect/read/write and
confirm waits have explicit2-second limits, below the outer5-second publish
deadline; cancellation does not rely on terminating an unbounded thread. Its envelope contains
only tenant, subscription, inbox event and claim UUIDs. A successful send is marked
published only for the current claim; worker completion may race publication and
must never be rolled back by the publisher's receipt.

Claims expire after60 seconds. Pending or expired claimed/published rows are
recovered by a later invocation; a successful broker send followed by a crash
can produce a duplicate. Old claim ACKs cannot acknowledge a replacement lease.
After10 claims the durable state is dead_letter for scoped investigation; do not
blindly reset counters or reuse another source's checkpoint. Publication failure
keeps the claim until expiry. Unconsumed published hints are recoverable too.
Changed or revoked source proof suppresses the old delivery rather than silently
rebinding it to a fresh consent. No default scheduler or live service is started.

The separate opt-in `fincopilot.provider_notification.v1` worker has JSON-only
bounded envelopes, late ACKs, persistent transport, bounded retries and no remote
control or task events. It verifies environment guard, restricted worker role,
active assigned principal/subscription, current proof and claim before recording
the idempotent `ready` wakeup. Duplicate delivery produces no second wakeup.
Malformed messages are discarded without retaining attacker-controlled bodies;
valid terminal messages can reach the bounded transport's failed queue. Durable
inbox state remains the recovery authority, not Celery task results.

## Consumer boundary

`ready` means notification handoff completed. It does not mean transactions were
imported, connection status changed, coverage completed, removal confirmed or a
checkpoint advanced. P1-11/12 must consume wakeups with current authorization and
source generation checks, fetch authoritative scoped data, and commit normalized
facts/provenance/issues/coverage/checkpoints/outbox atomically. P1-13 owns ordering
and identity/removal reconciliation; P1-18 owns financial domain-event dispatch.
Do not reuse the synthetic demo worker or turn a webhook record into a financial
revision. Delayed/reordered events can request a fresh read without overwriting
newer state. Unknown or missing date ranges do not prove no changes occurred.

## Explicit local operation

Default is disabled. After separate environment/receiver enablement approval:

1. Verify an owned synthetic Quiltt Sandbox configuration, complete Profile/source
   mappings and current owner consent. Provision a disabled local subscription
   row through trusted maintenance; verify its exact configuration generation.
2. Place independent subscription keys and matching endpoint/configuration/
   Environment references in an owned0600 operator JSON file, using the fields
   in `WebhookConfig`. Set `FINCOPILOT_WEBHOOK_CONFIG_FILE` in the process environment to its absolute
   path. Containers additionally need a separately reviewed read-only secret mount
   and environment injection; the current Compose files are not silently enabled.
   At most16 endpoints; no dotenv or arbitrary host/module configuration.
3. Assign an active tenant-scoped `worker.principals` record, enable the subscription
   with a generation advance, and use that generation in the protected file.
   Keep consumer and publisher on the existing isolated development/synthetic
   instance. Existing WorkerConfig variables supply private broker/worker access.
4. Explicit one-shot publication: `python -m fincopilot_api.webhook_dispatcher`.
   Explicit consumer: `python -m fincopilot_api.worker.webhooks`. These commands
   do not run by default. Scheduling, subscription creation, proxy exposure and
   deployment are separate operator actions; none was performed in P1-10.
5. Validate actual provider signatures, scoped delivery, retry, rotation and
   revocation before external use. Current tests use independent static Node/
   OpenSSL-compatible vectors and synthetic HTTP/PG/broker records only.

The one-shot dispatcher requires the original development/synthetic guard; review
deployment is not silently enabled. API registry configuration alone does not
activate an importer or broker consumer. Stop processing on suspicious signatures,
scope conflicts, missing mappings or exhausted delivery; inspect only minimized
metadata via authorized maintenance. Never print keys/body/SQL parameters.

## Privacy, recovery and rollback

No production retention duration is established. P1-21 must implement authorized
ordered export/deletion of inbox+delivery and failed/queued hints, retention and
restore suppression; an FK/cascade is not proof of erasure. Current no-customer-data
boundary remains. P1-22 owns operational metrics, lag/capacity and safe replay UI.

Fresh migration, supported nonempty upgrade and protected restore must preserve
existing financial IDs/history/amounts/nulls/ACL/RLS. Downgrade refuses destructive
history loss. Roll back enablement by disabling subscriptions with a generation
advance and removing opt-in consumers/configuration; preserve durable receipts.
Use a reviewed additive forward fix or protected isolated recovery. Never reset
a shared database or infer upstream disconnection/deletion from a disabled inbox.

P1-10 validation also exposed repeated57014 inside the existing initial
`sandbox_connect_valid` predicate. The additive migration replaces only its
ten-way SQL join with sequential indexed protected checks, preserving every
Owner/tenant/member/consent/generation/expiry/empty-Profile condition, STABLE
snapshot and private ACL. No previous migration byte or SQL/task deadline changes;
populated-Profile repair and token/consent contracts remain unchanged.

## P1-11 initial/history consumer

The opt-in restricted dispatcher can seed source-bound work from ready, assigned,
generation-matched initial/historical successful notifications. Current rights
and the original proof are rechecked. Event UUID scheduling is idempotent; other
notification types are not reinterpreted as initial/history commands. The actual
import independently fetches bank-only pages and commits through the atomic
[sync boundary](INITIAL_HISTORY_SYNC.md). Notification time is never source order,
a removal or completeness proof. No receiver/worker is enabled by this handoff.
## P1-12 generic-notification consumer

An opt-in polling policy can consume ready connection.synced.successful notices
assigned to its actual worker principal, with current subscription/source proof.
Event UUID deduplicates a minimal refresh intent. Late/duplicate timestamps do
not order financial facts; a periodic overlapping snapshot also runs without
notifications. Initial/history notifications keep their separate consumer.
See [incremental contract](INCREMENTAL_SYNC.md); no subscription is enabled here.
