# Canonical financial domain — P0-07

The pure `fincopilot_financial_domain` package owns exact values and typed entities.
`fincopilot_api.finance` owns scoped repositories; applied `p007_0004` plus additive `p0cr_0007` own the
PostgreSQL integrity boundary. [ADR-007](../decisions/ADR-007-financial-domain.md)
is proposed for independent review. Only synthetic `mock` ingestion exists.

```mermaid
erDiagram
  tenants ||--o{ workspaces : isolates
  tenants ||--o{ provider_namespaces : configures
  provider_namespaces ||--o{ connections : namespaces
  tenants ||--o{ transactions : tenant_root
  workspaces ||--o{ connections : authorizes
  connections ||--o{ accounts : scopes
  workspaces ||--o{ accounts : source
  accounts ||--o{ transactions : identifies
  transactions ||--|{ transaction_versions : versions
  transactions ||--o{ allocation_sets : decisions
  allocation_sets ||--|{ transaction_allocations : conserves
  workspaces ||--o{ transaction_allocations : destination
  transactions ||--o{ classifications : interprets
  accounts ||--o{ balance_snapshots : observes
```

## Identity and immutable history

All canonical records use UUIDs. Unique keys are connection
`(tenant_id, provider_namespace_id, provider, actor_namespace, external_id)`, account
`(provider, connection_id, external_id)` and transaction
`(provider, account_id, external_id)`. The preserved actor namespace is the global authenticated user UUID. The explicit
provider_namespaces row additionally verifies tenant, mock provider, synthetic
environment and opaque configuration reference; no profile is inferred from that
actor UUID. External IDs are bounded text, never authorization.
Equal amount/date/merchant is not a deduplication key. Account metadata is immutable
in this foundation; conflicting reuse requires a reviewed revision workflow.

Source import compares normalized facts under a transaction row lock. Equal current
facts return the existing UUID/revision. Creation requires expected revision 0;
different corrections require the current `expected_source_revision`. Old retries
and competing corrections conflict, rather than reverting newer data. This local
optimistic token does not claim upstream event ordering; P0-08/Phase1 must supply
verified provider sequencing. No pending-to-posted identity matching is implemented.

Versions preserve input amount/sign and normalized debit-negative amount, bank date,
status and optional merchant/provider category. Recording time is the database clock,
not a fabricated provider timestamp. Revisions are append-only through runtime APIs.
Classifications and allocations cannot change these fields. Removed records retain
history and cannot receive new finalized allocations; list APIs expose status so
future consumers must explicitly exclude removed facts from calculations.

## Exact amounts and independent concepts

Amounts span `-9223372036854775808` through `9223372036854775807` minor units.
Supported pairs are **USD/2 and EUR/2 only**, not the full ISO currency catalogue.
Reject floats, bools, overflow, fractional minor units, unsupported pairs and mixed
currency arithmetic. There is no default rounding, FX or JavaScript number math.
Exact decimal parsing is independent of the ambient Decimal precision context.
`0.10 + 0.20 = 30` minor units. All JSON minor values are canonical decimal strings,
including values beyond JavaScript's safe integer range. Normalizing a positive-debit
source whose negation cannot fit int64 fails rather than overflowing.

Ownership, usage, permission, transaction purpose and tax review are separate.
Economic types distinguish income/expense/transfer/refund/financing/repayment/
owner-related/unknown; no matching or reporting engine infers those decisions.
Classification history records source revision, actor, provenance, optional exact
confidence and model version. User-confirmed decisions have no model score and
remain effective over later suggestions; every suggestion remains in history.
Source corrections do not silently reconfirm decisions: their pinned source revision
remains visible. `accountant_reviewed` is reserved in storage, unavailable to writers.

Balance snapshots use unique `(account_id,snapshot_ref)`; equal retries are idempotent,
different facts under one reference conflict. `observed_at` stays null when unknown;
`recorded_at` records actual local receipt. Current/available remain independently
nullable. Credit-card/loan available cash must be null; limit/available-credit are
separate fields and cash accounts cannot carry those fields. No total cash, liquidity
or net-worth calculation is implied. Freshness/history coverage remains future work.

## Atomic allocations and access

Finalization locks the source row and requires expected source/allocation generations.
One to 100 entries must have the source currency/exponent, compatible sign and exact
sum; a zero source has one zero entry. Example `-120000 USD = -90000 + -30000`;
`-90000 + -40000` fails with no partial write. Source and every destination require
independent Owner permission. Header/entries/active pointer commit in one transaction.
The eight financial tables have ENABLE/FORCE RLS. Runtime is non-superuser/non-bypass,
has SELECT plus six fixed writer functions, and no direct financial INSERT/UPDATE/
DELETE. Functions use hardened search paths, static SQL, explicit actor/source/target
checks and revoked PUBLIC execution. Deferred FK/constraint triggers independently
check set sums, history lineage and active-source consistency. Trusted migration-owner
maintenance remains an administrative boundary, not an application permission.

Material amount/removal corrections clear the active split, increment its generation
and move an existing decision to `needs_review`. Exact prior sets remain as history.
Metadata-only corrections retain a valid split and its original pinned version.
Two competing finalizations can commit at most one matching generation. The detail
API uses a single PostgreSQL statement snapshot, preventing mixed source/decision
versions during concurrent changes.

Ordinary reads require a fresh verified scope and source workspace predicate in
addition to RLS. Business attribution, Accountant membership and Unified selection
never grant personal-source access, including lists and aggregate probes. Source
sharing/partial financial grants are intentionally absent.

See [future contracts](FUTURE_FINANCIAL_CONTRACTS.md),
[API](../api/FINANCIAL_DOMAIN.md), [migration/testing](../development/FINANCIAL_DOMAIN.md)
and [dictionary](../product/GLOSSARY.md).


## P0-07 CR-0001 namespace work in progress

The new provider_namespace.py contract validates operator-reviewed legacy connection
mapping against authoritative workspace tenant roots. It accepts only mock/synthetic
metadata and a bounded opaque configuration reference; no URL, credential, provider
SDK, inferred default or tenant enrollment. Namespace UUIDs cannot alias tenants or
configuration identities. This pure input validator does not grant access and is
now integrated with0007 migration. Financial services require verified tenant
transactions; old unscoped overloads are removed. Current source passes the required integration/recovery checks; independent07
acceptance remains pending. Shared runtime
remains original07; no partial cutover is permitted. See the current07 remediation report.

The paragraph above preserves its historical checkpoint. Subsequent independent
P0-07 acceptance/foundational gate closure is recorded in
[CR-0001 closure](../implementation/phase-00/CR-0001_CLOSURE.md); publication has
its own source-bound receipts and is never inferred from this architecture file.

## P0-11 processing and bounded reads

Current Owner/source authority and active tenant membership remain independent
from an explicit versioned `financial_data` consent. All financial SELECT policies
and fixed source writers enforce it. Creating an account binding also requires
consent for the referenced Connection workspace; allocation targets retain their
separate Owner permission. Owned demo cleanup is independent from processing use.
No migration backfills an active grant. See [privacy](../development/PRIVACY.md).

Transaction lists materialize the authorized UUID-ordered header page before an
indexed inner current-version lookup, in one SQL statement with both RLS policies.
Current-version/source/tenant constraints ensure exactly one equally visible
version per header. Final UUID ordering and existing limit/offset bounds remain;
no missing version is fabricated. Detail/get statement snapshots remain unchanged.
The bounded shape avoids the measured cancellation of the ordinary join after
consent RLS, without altering SQL timeouts, role privilege or JIT configuration.
Full-page ordering/completeness and revoked-source filtering are real-PG tests.
## P1-09 normalization consumer

The pure [normalization contract](TRANSACTION_NORMALIZATION.md) reuses these exact
Money/SourceFacts types without changing currency support, rounding, SQL writers
or API. Bank amount/sign is applied once; date-only and actual UTC timestamps,
schema/rule metadata and scoped identities stay separate. Invalid records return
minimal quarantine decisions and a gap; history remains unknown. Normalized values
grant no access. P1-11/12/13 must preserve metadata and durable issue/coverage state
atomically at authorized persistence; no facts-only Quiltt importer is enabled.

## P1-11 source identity adapter

Legacy financial IDs/keys are preserved. Initial/history records retain the
original scoped bank key when the verified upstream connection/account references
exactly match the canonical source location. A changed source location requires
an explicit transaction continuity reference before writing. Canonical UUIDs and
proved mappings remain authoritative; no amount/date/text-based cross-source
merge or silent duplicate effect is allowed. Public Mock-only imports
retain their original contract; Sandbox facts enter only through the guarded
atomic [page writer](INITIAL_HISTORY_SYNC.md).

## P1-16 category-only decisions

[Taxonomy](FINANCIAL_TAXONOMY.md) adds stable category identities without changing
Money, bank facts, purpose, economic type, allocations or tax state. Manual category
decisions have independent CAS/history. Existing confirmed free text is protected;
conflict requires explicit Owner correction under ADR-020. Source correction marks
the category for re-review; category confirmation cannot reconfirm other dimensions.

## P1-17 independent purpose review

[Attribution/disclosure](ATTRIBUTION_DISCLOSURE.md) adds source/version-bound Owner
purpose receipts and uncertain transfer reviews. Explicit splits call the existing
atomic signed writer; no category/economic/tax reconfirmation or bank mutation.
Candidate confirmation is relationship evidence, never canonical identity merge or
reporting exclusion. Disclosure is a separate ADR-021 grant, not an allocation effect.

## P1-23 explicit manual source

Manual accounts and CSV use the same exact canonical accounts, transactions and
source-version model with a distinct `manual` namespace/provider and minimal
`manual_csv` import provenance. A narrow current Owner/consent writer reuses the
private provider-neutral insert; public Mock and upstream bank writers retain
their own fences. Preview/confirmation never relabels or overwrites provider facts.
Stable-ID conflicts remain explicit; uncertain amount/date/text duplicates are
reviewed without implicit merging. Manual source events keep the complete current
Owner/consent proof without inventing external Profile authority. Local manual
history does not prove a balance, bank coverage, enrichment or tax treatment.
See [the bounded contract](../development/MANUAL_CSV.md).
