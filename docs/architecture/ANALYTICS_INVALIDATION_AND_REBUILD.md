# Analytics invalidation and rebuild

P2-21 implementation contract. Verification remains in its
[task report](../implementation/phase-02/reports/P2-21_REPORT.md). This document
does not establish a completed task, deployed service or approved service grant.

Additive46 consolidates repeated Owner/consent checks inside the same existing
authority function. Its explicit current predicates, row locks, proof fields,
digest, role and ACL remain; no cached or caller-supplied authorization is added.
It addresses an observed100-source SQL deadline without increasing that deadline
or removing the independent legacy/reference comparison. Exact old/new guard and
financial evidence remain required in the task report.

Additive47 avoids hydrating discarded economic-snapshot fields in the private
contribution-source helper. It locks the selected source header, uses the same
attribution snapshot and checks its exact scope plus canonical-alias refusal.
The public100-source reference and25-source batch functions, raw facts, financial
formulas, privileges and SQL deadlines remain unchanged. Exact old/current raw
frame, result revision and negative-access proof remain required.

## Authority and data boundaries

An outbox notification is a work hint, never financial authorization. The
existing receipt worker retains its no-financial-read/write boundary. Its fixed
consumer records opaque invalidation notices after the original current-proof,
claim and delivery checks. Broker messages still carry only four opaque UUIDs.

Canonical analytics remain query-first. `analytics_rebuild` requires an actual
authenticated, current Owner transaction, explicit selected accounts/workspaces,
period and currency. Current consent, source and financial access guards remain
in the existing collectors and protected writers. No recipient/staff scope is
promoted to Owner authority, and no cached receipt authorizes a read.

The maintainer has accepted the limited Sandbox service contract in
[ADR-028](../decisions/ADR-028-sandbox-analytics-job-authority.md). Its separate
[service-job implementation](ANALYTICS_SERVICE_JOBS.md) uses a distinct context,
closed readers and executor provenance. The pre-service metadata checkpoint is
not service evidence. The registry and enrollment remain opt-in; no shared
service, scheduler or external processing is activated by these source changes.

## Atomic generations

Additive migration `p221_0045` introduces private, FORCE-RLS metadata:

- Per-tenant configuration/restore generation.
- Per-workspace input generation.
- Per-Owner, per-request scoped completion receipts.
- Per-delivery opaque worker notices.

Actual source, classification/allocation, enrichment, coverage, source-route,
planning/occurrence, consent/grant/staff and lifecycle writers invalidate their
affected workspace generations in the same database transaction. Relevant old
and new scopes both participate. Conservative workspace invalidation covers
every registered period when a transaction moves between dates; dates and bank
amounts never enter broker messages or these metadata stores.

Financial changes in an unrelated workspace do not increment a tenant-wide
financial counter. Current tenant/settings and operator presentation availability
have a separate configuration fence. CLASSIC/MODERN user preference is preserved.
Automatic recurring/insight upserts and histories are outputs, not invalidation
inputs. Explicit manual command receipts are inputs. This avoids refresh loops.

The full P2-49 publication/preset/enrollment interface is not implemented here.
Its eventual real producers must join the configuration fence and supply their
own actual L1 evidence; current hooks do not prove a future producer exists.

## Current Owner rebuild

`prepare` captures an optimistic current authority and input generation.
`rebuild` selects the same bounded account-activity scope again, checks those
versions and uses the existing canonical insight producer. That producer already
refreshes recurring evidence, so a second independent recurrence pass is avoided.
Manual confirmations, overrides and dismissals retain their existing protection.

Trusted policy inputs include a server-issued aware evaluation clock and explicit
metric/rule revisions. No reporting timezone, freshness age or product SLA is
invented. One retry reuses its original clock and policy. A later HTTP or job
adapter must persist those server-issued attempt coordinates rather than accept
a client-issued clock or generate a new clock on every retry.

Only after current derived effects succeed can a completion be published using
the current authority and generation. A savepoint covers all derived writes and
the receipt, so late conflicts roll them back together. Each checkpoint covers
its query and policy; completion of one period never marks all periods clean.
Receipts contain no monetary result or source snapshot.

An exact duplicate returns metadata only, after current authorization and
generation checks. It does not return a previously captured financial response
as fresh or repeat an expensive producer pass. A changed request identity/query
is a conflict. A new current request can reconcile from canonical source facts;
there are no financial deltas to replay or a second calculation engine.

## Revocation, erasure and restore

Revocation and deletion invalidate at the mutation boundary even when the
original delivery-proof rules suppress their asynchronous event. Existing
recipient/staff readers and financial collectors must still reject revoked
rights immediately, before a worker runs. Invalidation is not a replacement for
those guards. Membership changes invalidate the recipient business context;
projection readers independently recheck current membership and grant versions.
An Owner account-activity checkpoint does not authorize a recipient read and
need not become a source-financial change merely because recipient membership
changed.

The new opaque derivatives participate in source/workspace/tenant erasure and
do not keep a copied ledger. Protected restore runs analytics quarantine before
serving or worker resumption, even when the external suppression journal head
matches. It rotates the restore generation and clears old completions/notices;
pre-restore events cannot be repinned as current notices. Existing suppression
replay and staff quarantine remain in force.

Metadata migration45 requires forward repair or the protected restore procedure;
it deliberately offers no destructive downgrade. Migrations46/47 support exact
function-body rollback to the sealed predecessor definitions, preserving private
OID/ACL and source data. Synthetic clean, upgrade/recovery, erasure and restore
evidence must be current before closure.

## Verification and limits

Actual tests must observe dirty/rebuild/publication transitions and persisted
recurring/insight effects, then compare exact Money and evidence with canonical
full recomputation. Duplicate/reordered delivery, crash/ACK replay, source
correction/removal, date movement, coverage loss, manual protection, permissions
and late publication races require real PostgreSQL/broker checks where relevant.

`verify-backend.py --isolated-only --rebuild-checks` is a strict diagnostic subset,
not full task acceptance. The full scoped backend/worker profiles retain their
existing cases and include the new event/rebuild cases. Load/1M remains explicitly
maintainer-deferred, never reported as passing. No rollout/deployment follows
from this contract.
