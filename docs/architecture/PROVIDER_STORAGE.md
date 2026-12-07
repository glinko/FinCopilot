# Provider storage and privilege contract — P1-08

Storage revision `p108_0012`, parent `p011_0011`. This implements the persistent
substrate of accepted [ADR-016](../decisions/ADR-016-provider-composition.md).
It does not implement source cutover, provider provisioning, session issuance,
bank ingestion, delivery or priced routing. [Task evidence](../implementation/phase-01/reports/P1-08_REPORT.md)
defines the actually tested scope and source revision.

## Entity reconciliation

| Logical requirement | Actual store / owning task |
|---|---|
| Canonical connections/accounts/transactions and bank history | Reuse `connections`, `accounts`, `transactions`, `transaction_versions`; do not rename immutable Mock namespaces |
| Classifications, allocations, balances | Reuse `classifications`, `allocation_sets`, `transaction_allocations`, `balance_snapshots` and current exact-money writers |
| Tenant, workspace, ownership, consent, worker authorization | Reuse existing roots/membership/`consents`/`worker` tables; no implicit provider permission |
| Provider configuration | New `provider_configurations`: tenant/adapter/environment/protected configuration slug, disabled by default, lifecycle generation; no secret value |
| Provider authorization context | New `provider_profiles`: configuration, tenant-member authorizer and scoped external ID; not a workspace or token |
| Upstream source versus canonical connection | New `provider_source_bindings`: explicit workspace/connection/profile/external connection, optional actual connectivity origin, staged by default, verification digest and generation |
| Account/transaction identities at another source | New `account_external_refs`, `transaction_external_refs`: immutable proved compound source mappings; canonical IDs/history remain intact |
| Independent operation selection | New append-only `provider_route_revisions` per canonical account: separate banking bindings and enrichment configuration, optional actual enrichment binding, revision and explicit embedded/external processing state |
| Sync execution and retrieval state | New `sync_runs`, `sync_checkpoints`: source-bound idempotency, binding/profile/configuration generations, exact consent ID/revision, run and bounded sealed cursor |
| Verified event inbox | New `webhook_events`: deduplication key, type, receipt/verification time and digest only; provider-specific authentication/resolution belongs to P1-10 |
| Internal event publication | Existing `event_outbox` retains source/run-bound idempotent provider rows; P1-18 adds version1 financial envelopes and recoverable receipt delivery, see [DOMAIN_EVENTS](DOMAIN_EVENTS.md) |
| Independent versioned enrichment | New `transaction_enrichments`: canonical source revision, selected processor configuration/route revision, result revision, optional actual integration/category/merchant/confidence/schema/model/observation; no bank-fact writer |
| Coverage/readiness | New `source_readiness`: unknown by default, nullable coverage/freshness, reason/revision; P1-19 owns calculation/eligibility |
| Account grants, taxonomy/mappings, merchants, profile insights, quality findings, transfer candidates, deletion/usage events | Not speculative duplicate tables here. Their owning P1-06/15/16/17/19/21/22 tasks must add reviewed contracts where existing tables cannot satisfy them |

All relations include tenant and relevant workspace/account/connection/source keys.
Several external identities may point to one canonical account/transaction, but
one external identity within its binding/account scope cannot point to two facts.
No matching-by-name, amount/date or suffix creates a mapping. Proof digests identify
separately reviewed evidence, not a self-authorizing request or proof validator.
Current provisioning is trusted migration-role maintenance only.

Routes are historical proposals, without an active-route pointer or dispatcher.
Banking targets must have a proved mapping to the same canonical account. Embedded
enrichment must use the transaction binding and its actual configuration. External
enrichment can reference a processor configuration alone: it need not invent a
bank connection, account identity or Profile. If an actual binding exists, it must
match that processor configuration and workspace. External enrichment requires explicit
approval and a known-disabled upstream state. A stored approval boolean is not
consent, rights, quota, capability or budget evidence. P1-04/11/12/13/15/22 must
resolve all those independently before execution. Sandbox-only metadata cannot
enable a live environment; production is not an allowed value.

## Privileges and lifecycle

Every new table ENABLEs and FORCEs RLS; PUBLIC and runtime DML are revoked.
`fincopilot_migrator` has explicit maintenance policy. `fincopilot_app` has SELECT
only on source-scoped tables. Configuration/profile rows have no runtime SELECT
grant: a Profile can contain accounts with independent permissions.

Source metadata RLS requires selected active tenant/member, actual source workspace
Owner membership, the authorizing user, verified active binding/profile/config,
active original namespace and current financial consent. Tenant administrator
status alone grants none of these. Derived business allocations grant no source
metadata access. No new HTTP endpoint or broader BFF response exposes these tables.

Fixed `provider_lock_source(binding,binding_generation,profile_generation,configuration_generation)` verifies the existing tenant/
Owner/consent/namespace gates, locks connection/profile/config/binding through
transaction end, rechecks active state and exact binding generation. It permits
Mock/synthetic only. It cannot write metadata or issue a token. Existing consent
is `phase0-synthetic-v1`; real Sandbox persistence needs the separately reviewed
P1-04/21 purposes and writers. Runtime direct writes remain denied even after
a successful lock call. There is no generic JSON writer, arbitrary SQL, dynamic
adapter loader or security bypass.

Lock order: tenant verification → workspace/Owner membership → consent → original
namespace → canonical connection → profile → configuration → source binding.
Lifecycle changes use conflicting row locks and increment generation exactly once;
revoked configuration/profile/binding cannot be resurrected. A staged source may
receive its first proof when independently verified. Identity and existing proof
are immutable. Routes/references/enrichments/inbox/outbox reject UPDATE even for
maintenance; scoped authorized deletion remains possible for retention/repair.

Configuration/profile/binding mutations emit minimal existing-format operator
audit events in the same transaction. Failed mutations roll back their audit.
Audit stores no provider IDs, configuration values, cursors, tokens or financial
payload. Runtime audit RLS is unchanged; no new operator financial bypass.

P1-11/12 must advance facts, checkpoint and outbox atomically through reviewed
fixed writers. Schema references bind run/source/generation/consent together, but
do not themselves validate current consent or decrypt a cursor. P1-10/18 need
delivery/replay/claim state and provider verification; a digest is not a verifier.
P1-15 owns minimal permitted enrichment mapping, tags and effective projection.
No result replaces user-confirmed classification or rewrites bank facts.

## Migration, compatibility and recovery

Append only: all previous migration bytes and existing API/domain contracts are
preserved. Added UNIQUE source keys support compound FKs; no canonical data or
automatic external mapping is created. Existing Mock writers and namespace
constraints retain their prior scope. New tables begin empty.

Fresh installation, nonempty historical upgrade, runtime role/RLS and protected
synthetic restore must pass in the isolated nonce-owned harness. It verifies exact
financial IDs, non-USD facts, source revisions, allocations/classifications,
large-integer balances/nulls and owner lineage. Test fixtures create no provider
resources. There is no shared database reset or application deployment.

Downgrade intentionally fails closed. Before adoption, a protected predecessor
snapshot may be restored in an isolated, reviewed recovery process. After new
history exists, prefer an additive forward fix; reverting application code does
not justify dropping new source/enrichment history. Exclude new consumers until
compatible; preserve references and source-specific checkpoints for review.

No production retention duration, legal basis or completed erasure is established.
FKs deliberately prevent silently deleting a parent with retained descendants.
P1-21 must implement scoped ordered deletion/export, revocation suppression after
restore and external processor obligations before any customer data is used.

## P1-04 consumer extension

P1-08 is accepted at f7dd34e. P1-04 appends p104_0013 and
[explicit lifecycle contexts/scopes/leases](PROVIDER_PROFILES.md), reusing the
configuration/Profile substrate and extending fixed-writer privileges only for
synthetic metadata management. Historical P1-08 statements about no such writer
describe that checkpoint. No financial ingestion, Connector or raw client token
is enabled; existing bank/source/consent writers remain unchanged.


## P1-06 metadata writer

The narrow [account discovery contract](ACCOUNT_DISCOVERY.md) now consumes verified
P1-05 inventories, revalidates their source and writes bindings/account refs and
canonical metadata atomically. Quiltt/sandbox is permitted only at this metadata
boundary. Existing provider_lock_source, transaction and balance ingestion paths
are not generalized here. Designation history is independent of original source
usage, legal ownership, grants and route/enrichment selection.
## P1-07 source acquisition consumer

Lifecycle state is separate from provider route revisions, canonical bank facts
and immutable external refs. p107_0017 adds source-scoped control/action/repair
metadata and acquisition wrappers without rewriting those identities. Repair
pins the existing verified binding, exact account inventory and all relevant
generations. New provider identities require explicit future reconciliation,
not an automatic source switch. See [lifecycle contract](CONNECTION_LIFECYCLE.md).
## P1-09 normalization handoff

Internal normalized values now carry source/rule versions and separate temporal
metadata; no table or storage permission changes. Quarantine decisions are in
memory only and do not certify durable issue handling or history completeness.
P1-11/12/13 must persist minimal authorized issues, metadata and coverage with
facts/checkpoints/outbox atomically under current source generations. Existing
restricted writers remain mandatory; references in a normalized result are not
proof of ownership/consent. See [contract](TRANSACTION_NORMALIZATION.md).

## P1-10 verified-notification consumer

P1-10 appends subscription/delivery state and fixed restricted receipt/claim/consume
functions in p110_0018, reusing immutable webhook_events and scoped source mappings.
It stores no raw financial payload and grants no financial DML or new consent.
Current authorization proof is locked at receipt and rechecked by dispatcher and
notification worker. A ready notification is only a durable wakeup, not imported
facts or complete history. See [inbox contract](WEBHOOK_INBOX.md) and
[verification/enablement](../security/WEBHOOK_SECURITY.md). Existing P1-08 statements
about missing delivery state describe its historical checkpoint.

## P1-11 initial/history writer

Append0019 adds private forced-RLS work/page/observation/issue tables, retaining
existing sync_runs/checkpoints/outbox and canonical facts. Work authority is
immutable; generation/consent/lease checks repeat before network and at commit.
The canonical transaction provider constraint now includes Quiltt, with unchanged
account/provider lineage FKs. Public finance_import remains Mock-only; only the
restricted source-bound page writer may use the existing private canonical core
for Sandbox facts, atomically with provenance/issues/checkpoint/outbox. No generic
Sandbox financial-DML grant or key/worker activation. See the
[sync contract](INITIAL_HISTORY_SYNC.md); P1-13/18/19/21/22 handoffs remain separate.
## P1-12 polling handoff

Additive0020 stores owner-enrolled immutable polling proof, minimal idempotent
refresh request barriers and source/configuration-wide cooldown counters. These
are FORCE-RLS, fixed-function-only records. P1-11 page/cursor/observation/outbox
storage is reused; a request barrier is not a provider change cursor or outbox
delivery acknowledgement. See [incremental contract](INCREMENTAL_SYNC.md).


## P1-13 reconciliation evidence

Additive0021 stores immutable normalized bank observations, explicit canonical
account/transaction identity decisions and versioned source choices. Original refs
and bank versions remain; only confirmed aliases are excluded from current lists.
Fixed Owner selection rechecks both source scopes and never accepts arbitrary
amounts. [Lifecycle contract](TRANSACTION_LIFECYCLE.md) defines CAS, cutover/rollback,
partial capture/absence limits and privacy handoff. No new provider wire field.

## P1-15 enrichment observations

Additive0023 reuses routes/results/runs/outbox. Nine nullable columns bind original
and canonical bank versions, replay identity, recurring/tags, retrieval time,
closed reason and scoped proof; no backfill. Private forced-RLS request receipts
support explicit CAS/idempotent local embedded-route selection, preserving bank
binding fields and upstream Environment settings. Fixed Owner/consent functions
recheck both alias source authorities. No direct DML, Profile Insights or external
submission. See [contract](../providers/FINGOAL_ENRICHMENT.md).

## P1-16 taxonomy storage

Additive0024 adds private forced-RLS catalogue, mapping releases/entries and manual
category decisions. Fixed functions expose only scoped reads and Owner/consent
CAS writes; no direct app DML. Existing enrichment observations remain immutable.
Reconciliation refuses to hide a shadow with protected category history. See
[taxonomy](FINANCIAL_TAXONOMY.md) for exact matching, unknown/conflict states and
source-version/synthetic-reset lifecycle. No provider acquisition is added.

## P1-17 private attribution derivatives

Additive0025 stores append-only purpose/transfer reviews, explicit minimal business
projections and revocations through a sparse indexed source-version parent; all
five tables have forced RLS and fixed functions
only. A membership disclosure generation prevents role-loss/return resurrection.
No provider binding, raw remote payload, source RLS or bank writer is widened.
Source-version cascades support owned synthetic reset; see
[lifecycle/access contract](ATTRIBUTION_DISCLOSURE.md).
