# Incremental reads and recovery — P1-12

Implementation under verification; [source-bound report](../implementation/phase-01/reports/P1-12_REPORT.md).
Reuse the [atomic page writer](INITIAL_HISTORY_SYNC.md), not a second financial
store. Add0020 after0019, preserving all19 predecessor bytes and canonical IDs.

## Scheduling authority and durable intent

`incremental_sync.enroll` requires current tenant/Profile-authorizer/Owner consent,
verified complete source inventory and an active assigned worker principal. A
server-selected interval60..86400 seconds (default900) is explicit enrollment,
not automatic permission to poll all tenants or enable a provider. The policy
pins immutable actor/principal/source proof. Same enrollment UUID is idempotent
only while all authority/configuration matches; closed policies cannot reactivate.

Local refresh adds a minimal idempotent UUID/sequence/reason receipt. It means
read currently available data, never an on-demand provider update. Quiltt refresh
entitlement remains unsupported and no undocumented mutation is attempted.
Ready generic connection.synced.successful notifications assigned to the same
principal may add requests after current subscription/generation/source proof
verification. Event IDs deduplicate; occurrence/arrival times do not order facts.
Initial/historical notifications retain their existing separate paths.

Each poll visits at most20 applicable policies/notifications. A due policy records
a periodic request even without a webhook, so loss/reordering does not silently
stop synchronization. An active initial/history run delays incremental work while
preserving its request. Overlapping requests coalesce into the next pass's pinned
target sequence. Requests arriving during acquisition stay beyond that barrier
and require another pass. Periodic requests keep at most one follow-up beyond an
active pass; repeated dispatch is financially idempotent.

## Snapshots, checkpoint and acknowledgement

No verified change feed/date filter exists in the selected client. Every new
incremental pass rereads all available mapped bank pages from the beginning.
This is a deliberately explicit overlapping snapshot, not invented incremental
offset semantics. A same-run retry resumes only its sealed committed page cursor.
The stream is authenticated as incremental, so an initial/history cursor cannot
be reused. Bounds, inventory/consent checks, source serialization and lease fencing
apply to every acquisition and protected persistence.

Valid new facts, unchanged observations, minimal issues, cursor checkpoint and
joined outbox commit atomically through P1-11. Conflicting known facts stay
source_revision_requires_reconciliation gaps until P1-13 supplies identity/order/
removal evidence. No uncertain merge, snapshot deletion, changed money or user
classification overwrite. Traversal may be complete while history remains unknown
or partial; issues are not successful source revisions.

Only a complete, exhausted, durably committed run acknowledges its captured
request barrier. A crash before acknowledgement causes safe replay/poll recovery;
it cannot acknowledge later requests or unpersisted pages. Queue publication is
recoverable from durable work if the dispatcher dies before send. Failure leaves
the last valid page checkpoint and request receipts intact. Outbox delivery is
P1-18; polling metadata is not its delivery acknowledgement.

## Shared cooldown, breaker and stopping

Fixed worker failure/claim seams retain original validation and add source plus
tenant/configuration-wide cooldown. All initial/history/incremental claims obey
the shared deadline; another binding or policy cannot bypass valid Retry-After.
Deadlines never shorten. Five consecutive transient failures open a300-second
breaker, with bounded growth to3600 seconds; a longer provider Retry-After wins.
A valid committed page resets failure counters, not an unexpired cooldown.

Per-page attempts remain at most5; broker retries remain bounded. An exhausted/
terminal active pass disables its polling policy for explicit Owner attention.
Fresh enrollment cannot erase shared cooldown. Principal/consent/tenant/source
loss denies pending claims/commits and old captured proof cannot be rebound.
Statuses expose static reason, request counts, run references and timing only.

`incremental_sync.stop` cancels the captured active pass and closes the policy
under work→source→policy locks, preserving facts and unfinished receipts. A
concurrent active-run change raises a retryable conflict, never cancels a different
pass. Explicit new enrollment requires a fresh UUID/current proof; old authority
is never resurrected. Stale-source work can still be delivered solely to fail its
current proof; an unusable prior principal may require Owner cancellation before
new same-connection work. No direct runtime table DML/maintenance access is added.

## Operation and downstream work

The incremental queue has its own concurrency1/prefetch1 consumer and task name;
history cannot occupy it or privacy slots. Optional `poll` invokes bounded dispatch
every30 seconds for one configured tenant; errors stop it rather than retry forever.
No polling process/timer/worker/source registry is installed by this change.
Actual provider budgets/prices, wider cadence optimization and API filter contracts
remain P1-22/provider follow-ups; customer/live/paid use stays separately gated.

New request/policy/cooldown metadata adds no retention duration. P1-21 must include
it in authorized export/ordered erasure and restore suppression. No account/user
access is inferred from polling metadata. Stop opt-in consumers/polling to roll
back; use additive forward repair or protected restore, not destructive downgrade.
