# Internal domain events — P1-18

`fincopilot_api.domain_events`, `worker.events`, additive `p118_0026` extend the
existing provider outbox and restricted Celery seam. Synthetic source work only;
no application deployment, recurring dispatcher, subscription enrollment or
provider activation is implied. No analytics, AI or external consumers.

## Persistence and envelope

Version1 rows live in the existing `app.event_outbox`; legacy provider rows
retain binding/run/idempotency keys, constraints and policies. Their
`event_version=NULL` is not silently republished under the new schema. Manual
Mock sources legitimately have no provider run/binding. Version1 instead uses
tenant/workspace/connection/aggregate references. No historical backfill.

Database descriptor (`DomainEnvelope`): event UUID/type/version1; tenant/source
workspace/connection UUIDs; aggregate type/UUID/monotonic revision; correlation
UUID; purpose=`financial_data`; authorization-generation digest; recorded UTC
occurrence timestamp. Unknown versions/types/purposes and extra payload fields
are rejected. Occurrence means the source mutation, not a fabricated provider
observation timestamp. Every event has a correlation UUID; no unsupported
external request correlation is inferred.

Transactional stream revisions order all mutations of one aggregate,
independently of canonical bank `source_revision`, which retains its meaning.
Authorization proof also binds the current bank revision. Rollback advances
neither event nor stream. No amount, merchant, category, external account/profile
ID, token or bank history enters an envelope. Private metadata has FORCE RLS;
there is no generic app financial event reader or public event producer.

## Catalog and actual source boundaries

| Events | Existing transactional producer |
|---|---|
| connection.created/status_changed/disconnected | Connection insert/update/delete and lifecycle mutation |
| account.discovered/updated/usage_changed | Authorized account insert/update |
| balance.updated | Persisted balance observation; account aggregate |
| transaction.created/updated/posted/removed | Initial bank-version insert and subsequent head switch; posted requires previous pending version |
| transaction.enriched | Persisted enrichment revision; bank facts unchanged |
| transaction.classified/allocated | Classification/allocation head change; category/purpose review receipts |
| transaction.review_requested | Existing allocation state transitions to needs_review |
| consent.revoked | Existing financial_data consent revocation |
| sync.completed/failed | Persisted terminal sync-run transition |
| data_quality.issue_detected | Existing bounded sync issue insert; run aggregate |
| financial_data.deleted | Exact removed canonical identities captured by an atomic statement transition table |

Triggers run inside the existing financial transaction. Invalid allocations,
failed pages/reviews and rollback also remove events, increments and deliveries.
Identical source retries do not emit another mutation. Legitimate multiple
mutations can emit several ordered events. This is an invalidation/current-state
stream: superseded revisions are skipped. A future consumer requiring every
historical effect needs a separate reviewed contract.

Revocation/deletion controls are durably recorded; absent current authorization
suppresses consumption. This receipt consumer cannot recreate financial data.
Physical deletion captures all removed IDs with one statement transition table;
its new receipt deliveries are suppressed at creation because no current source
proof remains. It does not perform an authorization query per removed bank row.
Production deletion stages, retention of opaque identifiers, exports, restore
suppression and cache invalidation remain P1-21/P1-25 work. This event proves no
broader deletion promise. Limited business grants stay independently scoped
under ADR-021 and [ATTRIBUTION_DISCLOSURE](ATTRIBUTION_DISCLOSURE.md); Owner
routing never grants Accountant projection access.

## Authorization and delivery

Operator-only, default-disabled subscriptions bind tenant, one source workspace,
one existing worker principal, purpose and fixed `receipt.v1` consumer. No HTTP
enrollment/new role. Identity is immutable; every reconfiguration advances a
generation. Only subscriptions enabled at source emission receive a delivery:
enrollment never backfills events or gives new authority to old consent.

Dispatch/consumption lock and recheck active tenant, source Owner and tenant/
workspace memberships, financial_data consent UUID/revision, source identity/
bank revision, namespace generation and applicable provider configuration,
profile, binding, context/scope and lifecycle generations. Restoring a status
or regranting consent never revives an old proof. Worker principal revoke/restore
also changes a monotonic generation. Workspace generation advances even on an
operator owner change/restore; the existing optimistic API version alone does
not track that path. Private proof functions never set actor/
tenant GUCs, impersonate an Owner or grant financial table access.

Broker transport contains only four opaque UUIDs: tenant, subscription, event,
claim. A hint is untrusted; trusted scope is derived from immutable DB rows and
the worker's own principal. Worker has no financial SELECT/DML, enrollment or
arbitrary callback capability. Future consumers must retrieve data through
independently authorized repositories for their actual recipient/purpose and
recheck rights before persistence. A receipt never grants data access.

1. Dispatcher claims at most20 rows with SKIP LOCKED, commits a60s lease/fresh
   claim UUID and releases DB locks before broker I/O.
2. Persistent quorum JSON queue uses publisher confirms, late ACK, bounded
   connection/task timeouts/retries and a failed queue. No result payloads,
   remote control or task argument logging. Ambiguous publication retains its
   lease; an attempted publish is not reported as successful.
3. Worker rechecks proof/latest aggregate revision under locks, then commits a
   unique `(subscription,event)` receipt and completion together. Duplicates
   return duplicate; old order/source returns suppressed/superseded. No amount
   is reapplied.
4. Crash before publish, after broker acceptance, before/after receipt commit or
   before ACK recovers by lease expiry/redelivery. A reclaimed claim fences the
   previous token. Attempts stop at10; no unbounded poison loop.
5. Revoked, removed, wrong-tenant/principal, stale-generation and forged claims
   cannot create a receipt or resurrect source facts. Suppression is terminal;
   repair never rewrites historical proof or consent.

Replay uses original immutable events and the same subscription scope. Never
construct events from client input or rewrite proof/generation/claim to make
stale work valid. Expired claims recover on the next authorized dispatcher pass.
Dead-letter investigation requires a separate operator decision/current
authorization; no automatic reset or historical replay endpoint exists.

## Migration and handoff

All25 accepted migrations stay immutable.0026 adds metadata/columns/triggers,
without bank rewrite, historical backfill or provider call. Indexed tenant/event
references avoid extra FK fanout on every bank row. Deployment remains separate.
Roll forward with a reviewed repair or use protected restore; downgrade raises.
P1-19/20 can use this seam for database-first quality/freshness invalidation
under their own contracts. It establishes no provider history rights/cadence,
extra enrichment usage or next-phase implementation approval.

## 0028 synthetic reset performance follow-up

Only the authenticated synthetic reset caller changes: fixed128-record deletion
statements inside the same transaction and existing finalizer. Original0026
event/proof/delete functions are unchanged. Each removed record keeps its exact
next aggregate revision and minimal tombstone; active deliveries remain suppressed.
No event is skipped/coalesced or emitted outside the financial transaction.
Rollback of any batch/finalization restores source records, outbox and streams.
A deferred private completion constraint also rejects direct partial batch COMMIT.
See the [synthetic reset contract](../development/SYNTHETIC_DATA.md) and
[repair evidence](../implementation/phase-01/reports/P1-18_DEMO_RESET_REPAIR.md).

## P2-21 invalidation integration

The additive [analytics invalidation/rebuild contract](ANALYTICS_INVALIDATION_AND_REBUILD.md)
adds private generation metadata and a fixed consumer wrapper after the original
delivery checks. The original receipt function, source proofs and four-reference
broker envelope remain unchanged. The wrapper records opaque current notices;
it does not grant the receipt worker financial access. Atomic source/control
hooks invalidate even when a revocation event cannot pass its old source proof.
Current Owner rebuilds reuse canonical recurring/insight producers and publish
generation-bound metadata only after committed effects. Accepted ADR-028 defines
the separate limited Sandbox financial service, implemented under native
verification in P2-21. Its [closed job contract](ANALYTICS_SERVICE_JOBS.md) uses a
different login, explicit Owner enrollment and genuine service context; the
receipt worker still receives no financial grant. No shared runtime is activated.
See P2-21's report for actual current evidence and unfinished scope.
