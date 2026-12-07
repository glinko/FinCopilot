# Initial/history synchronization â€” P1-11

P1-18 retains the original page/run outbox rows and adds separate version1
financial envelopes in the same outbox, transactionally emitted at source writes.
See [domain event and replay contract](DOMAIN_EVENTS.md). An event/receipt does
not establish complete provider history or authorize a new financial reader.

Implementation verified at1518d2e; actual results/revision are recorded in
the [task report](../implementation/phase-01/reports/P1-11_REPORT.md). This is a
bounded source importer, not incremental reconciliation or activation of a vendor.

## Durable authority and work

Reuse canonical accounts, transactions, immutable source versions, independent
classifications/allocations, provider mappings and sync_runs/checkpoints/outbox.
Append p111_0019 after0018; no predecessor is edited. sync_work pins actor,
assigned tenant worker principal and the actual source proof: tenant/member/
workspace/Owner membership, current exact consent, namespace, binding/Profile/
configuration/lifecycle generations, single owned Profile context and mapped
inventory digest. These authority fields cannot be rewritten, even by maintenance;
a closed job cannot be reactivated. Regranting consent does not revive old work.

Owner-only `initial_sync.schedule` invokes a fixed database function using an
idempotency UUID. One active run per canonical connection serializes bindings,
initial/history runs and concurrent requests. Same intent returns the existing
run only while its authority matches. No name/amount/date/suffix establishes a
source or transaction mapping. No financial administrator bypass is introduced.

An explicitly assigned notification principal can seed initial/history work from
P1-10 **ready** notifications of exactly connection.synced.successful.initial or
connection.synced.successful.historical. It rechecks the original subscription/
generation/proof and all current source rights. Generic successful/syncing/removal
events are not initial/history commands. The internal event UUID is the scheduling
key; duplicates cannot schedule another run. Stale notifications are suppressed,
not converted into financial revisions. P1-12 owns other change wakeups.

## Acquisition and page transaction

The restricted worker gets one120s claim and at most100 normalized input slots
(Quiltt selects25). No database lock is held across a provider request. Acquisition
revalidates current rights; commit repeats them under conflicting root locks and
checks the exact lease, source proof and page revision. A dead process is recovered
after expiry; an old claimant cannot write after another delivery acquires work.
Source lifecycle uses its existing connection lock; SQL/task deadlines are bounded.

Partition through proved external account references before the existing exact
normalizer. Persist valid canonical facts, scoped external references, separate
source-schema/rule/time/description provenance, minimal issue positions/reasons,
page receipt, sealed checkpoint and metadata-only source.page_committed.v1 outbox
record in **one transaction**. sync_pages.event_key joins the outbox idempotency
key to the exact page; each observation distinguishes created from unchanged for
P1-18 without reconstructing effects from timestamps. Any late failure rolls everything back. Missing/
unsupported currency, invalid amount/date/status, duplicates or unknown accounts
create explicit gaps; valid records remain usable. Issues contain no rejected
values, bank text or raw provider payload. Enrichment never supplies bank facts.

The latest explicit transactions_binding_id is checked before acquisition and
commit; an unselected binding cannot bypass the banking route. Route inserts use
the same connection lock, so changing a selection serializes with a page commit.
The proof hashes the effective banking selection, not enrichment attributes or its
global route revision; unrelated enrichment changes do not cancel valid banking.
Automatic source selection/cutover UI is not implemented here.

Existing proved transaction references resolve canonical identity before writing.
Otherwise the original scoped bank key is usable only when the verified upstream
connection and account references exactly match the canonical source location.
P1-06 connections store a Profile-context key; their original upstream location
is resolved through the verified Connector receipt and binding proof, not by
treating that context key as a bank connection ID.
This preserves idempotence with the existing Mock gateway and all legacy IDs.
A changed source location without a proved transaction reference produces
source_mapping_requires_reconciliation until actual continuity mappings exist.
Unrelated legacy records do not prevent new records from the original source.
Equal money/date/text cannot create a cross-source alias or a duplicate effect.
Identical facts are idempotent. A conflicting already-known source record becomes
source_revision_requires_reconciliation; initial/history traversal has no reliable
ordering proof and cannot overwrite it. Preserve user-confirmed classifications,
allocation state/history and the previous canonical source. P1-13 owns authoritative
corrections, pending-to-posted identity/order and proved removals. This importer
never removes a transaction because it disappeared from a page or empty snapshot.

## Checkpoint and coverage semantics

Checkpoint stream is initial or historical, not a change-feed offset. AES-GCM
uses a dedicated protected key, random nonce and tenant/binding/run/kind/page
revision as authenticated context. Only ciphertext is stored; queue/log/status
contain no cursor. A new run starts at the first page, even when an older run has
a checkpoint in that stream. Recovery of the same run decrypts only its committed
next cursor. Cursor repetition/cycles, oversized pages and non-advancing empty
pages fail without advancing the last good checkpoint.

`complete` and available_pages_exhausted mean all currently available pages of
the selected traversal were read. They **never prove complete bank history**,
stable snapshots, no removals, bank freshness or completed enrichment. Scope is
explicitly all_available; observed_from/through are actual accepted transaction
dates, not certified coverage boundaries. Known gaps/incomplete traversal remain
partial; otherwise history remains unknown. Missing dates/balances stay missing.

Progress separates pages, accepted observations, newly created canonical records,
issues, last actual commit and stage/error code. Repeated unchanged source records
can produce observations without another financial effect. Total and percentage
remain null; the unstable Profile list count is not a reliable progress total.
Quarantined/conflicting records can be traversed only with a durable coverage gap.

## Transport, Sandbox boundary and recovery

Separate initial/history quorum queues have dedicated concurrency1/prefetch1
consumers and bounded resource/task limits; history takes no initial/privacy
consumer slots. Messages contain tenant UUID, run UUID and kind only. Durable
publication confirms the next wakeup before ACK; page state controls redelivery.
An explicit bounded dispatcher seeds at most20 notifications and republishes up
to20 eligible runs of the requested kind. No scheduler/timer/worker is installed
by this task. Terminal failures stop; transient failures have bounded retries,
persisted cooldown (including valid Retry-After), then fail for operator review.

The provider-neutral executor accepts trusted reader factories. Mock uses the
existing ProviderTransaction/normalizer port; the opt-in CLI registry accepts only
explicit Quiltt Sandbox source descriptors. Actual key introspection must match
the configured Environment and SANDBOX mode. The bank-only GraphQL query selects
no remoteData/FinGoal fields; malformed enrichment cannot reject valid bank facts.
Before each bank page the Profile inventory must exactly match verified mappings,
with no unknown extra accounts/connections. A mismatch stops acquisition.

The new server-only ServerProfile uses Basic Auth for the two closed read queries
(inventory and bank page). [Official authentication](https://www.quiltt.dev/authentication)
and [GraphQL reference](https://www.quiltt.dev/api-reference/graphql) document
Base64(profileId:API_KEY_SECRET) for server-to-server Profile access. The existing
fixed host, API version, exact JSON parser, byte/page/time bounds and no-redirect
transport remain. No Session is issued/persisted or browser token contract changed.
Existing browser/metadata lease flows and accepted ADR-017/018/019 remain intact.
No mutation, refresh, new provider, external enrichment or production mode exists.

All new tables FORCE RLS and expose no runtime table grants. Fixed app functions
require Owner/source rights; fixed worker functions require its actual least-
privileged login and assigned tenant principal. Status is source-authorized;
direct app/worker DML and arbitrary financial reads remain denied. P1-18 owns
outbox delivery, P1-19 readiness, P1-20 UI and P1-21 retention/export/erasure/
restore suppression. No new retention period or deletion guarantee is claimed.
See the [recovery runbook](../operations/INITIAL_SYNC_RUNBOOK.md).

## P1-15 independent enrichment consumer

Bank-only acquisition remains unchanged. A separate explicit bounded service
reads permitted existing FinGoal results after import and stores immutable
source/route/canonical-version observations. Outage/schema/partial states do not
roll back a bank page. The fixed Basic allowlist additionally permits that selected
transaction read after schema/inventory verification. No arbitrary queries,
browser scope change, duplicate direct submission or worker activation. See
[contract](../providers/FINGOAL_ENRICHMENT.md).
