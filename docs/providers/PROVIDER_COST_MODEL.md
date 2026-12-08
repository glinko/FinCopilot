# Provider usage, estimates and scoped budgets — P1-22

Scope: synthetic development and explicitly configured Sandbox calls. This does
not activate a provider, paid refresh, collector, production data or price card.
Current quotes, invoices and commercial rights remain unknown unless supplied
and independently verified. The illustrative Phase1 dollar figures are not inputs.

## Three different quantities

1. A local transport attempt is a specific invocation of the fixed-host HTTP
   transport. Count each retry, environment/schema check, inventory read, bank
   page and enrichment read separately. A successful request is not a committed
   bank effect or a billable event. Replayed financial delivery can create further
   HTTP attempts while remaining financially idempotent.
2. An estimate is available only from an explicit versioned quote whose unit is
   compatible with the measured operation. The current estimator supports a
   quoted **per HTTP attempt** unit. A profile/month, connection/month, transaction,
   automatic enrichment or refresh fee cannot be inferred from this count.
3. An invoice is independent evidence. No invoices have been ingested or verified
   by this implementation; `invoiced_cost` remains null. Never relabel an estimate,
   connection count or Sandbox zero charge as an actual invoice.

Quiltt's acquisition chain can already perform embedded FinGoal processing.
Reading its result does not resubmit enrichment, but ignoring a result locally
does not stop upstream Environment-wide processing or its possible charges.
Local HTTP caps do not guarantee a ceiling on monthly vendor fees or automatic
upstream processing. There is no cheapest-provider routing or price-comparison
egress. Provider/data-use rights remain separate from cost configuration.

## Durable accounting and exact arithmetic

`app.provider_usage_events` records a conservative reservation before dispatch,
using a fresh server request UUID. The independent transaction survives caller
rollback and process loss. Initially the outcome is unknown; completion closes
it once with success/transient/denied/invalid/unknown and technical duration.
Missing finish evidence never refunds quota, proves provider receipt, records
success or retries a mutation. There is no atomic transaction with an external
HTTP server: a pre-call crash can leave a charged reservation without a network
request. Reports distinguish reservations from observed local transport metrics.

Money estimates use integer atoms with currency and exponent6 (one millionth of
the quoted currency), not float, cent rounding or a second bank ledger. Python's
Decimal tuple construction preserves every atom even under a caller's reduced
decimal precision. Exact quoted zero is distinct from unknown. Different
currencies are never added. A rate-card version's currency and provenance are
immutable across all operations, as well as its per-operation unit amount.

Private scoped storage:

| Table | Data | Privacy lifecycle |
|---|---|---|
| `provider_usage_events` | Local opaque tenant/workspace/config/binding/run/actor references, operation, reservation/outcome/time, optional quote/estimate | Export/erase only the authorized scope; no post-erasure retention right |
| `provider_usage_policies` | Explicit scope/window, caps, CAS revision and selected quote | Erase with scope |
| `provider_usage_rates` | Immutable operation unit, currency, version and bounded evidence reference | Erase with scope |

There are no bank amounts, merchants, account numbers, Profile IDs, upstream
transaction IDs, tokens, URLs, cursors or request/response bodies in these tables.
All are FORCE RLS with direct app/worker access revoked. Fixed Owner functions
return scoped metadata/aggregates; they grant no financial source access. Summary
groups include unpriced counts and estimate completeness; a partial known sum is
never represented as a complete price for all activity.

## Explicit policy, no hidden spend defaults

`provider_usage.configure` is an internal Owner-scoped service with CAS revision.
The caller supplies aware start/end times, optional integer attempt and estimated
atom caps, and any actual quote version/provenance/rates. No default monthly
period, dollar budget, quote or billable refresh is selected. The bounded policy
window is at most366 days; this is an implementation limit, not a retention term.
Unconfigured/expired policies retain measurement with no invented rate or cap.

Reservations serialize on the exact tenant/workspace/configuration scope. All
non-privacy reservations in the explicit window consume attempt capacity,
including retries and unknown outcomes. A monetary cap rejects an unpriced
operation, a currency mismatch or earlier unpriced/mismatched reservations in
that window; it never assumes those were free. Reusing a reservation UUID never
authorizes a second dispatch. Setting a new cap does not erase preceding usage.

Existing source cooldown, Retry-After, circuit and coalescing rules remain. A
local exhausted budget stops that run without inventing a provider429 or pausing
unrelated work through the provider-wide cooldown. The current fixed sync error
envelope is coarse; inspect the authorized usage policy and budget-denial metric
for the cause. A changed/expired policy does not automatically recreate a failed
run or authorize a new paid call; use the existing explicit Owner scheduling seam.
An accounting outage before financial dispatch fails closed. Enrichment does not
persist a fake provider-failure observation when local accounting denied dispatch.

## Actual runtime boundaries

Quiltt transports classify literal approved method/query/path combinations. The
caller cannot supply a URL, dynamic metric label or a `purpose=privacy` flag.
CONNECTOR inventory and ACCOUNTS balance reads have separate measured units.
Actual ProfileManager, Sandbox Connector start/completion, initial/incremental
page acquisition, balance and enrichment services install scoped meters. Every
worker reservation checks the actual restricted login, assigned principal/run,
nonnull current lease and source proof. Owner balance/enrichment reprepare the
captured source proof before every attempt. Existing metadata-only Profile/schema/
session checks do not acquire an extra financial_data consent requirement;
financial reads retain their existing independent consent and source guards.

Required revocation/deletion does not consume financial budget. Generic app and
sync-worker reservation functions explicitly reject privacy operation names.
Only a private no-EXECUTE seam can be called by an independently authorized
P1-21 job helper. Ordinary session-token cleanup also proceeds if accounting is
unavailable; that attempt is explicitly unscoped telemetry, not a fabricated
durable privacy receipt. No exemption authorizes financial synchronization.
After local erasure, P1-21 must use its own minimal authorized stage evidence
rather than recreating usage rows. Finishing a missing usage row never inserts it.

## Private operations and handoff

Use existing [telemetry privacy controls](../security/TELEMETRY.md) and the
[operations runbook](../development/OBSERVABILITY.md). Low-cardinality provider
labels contain only provider enum, operation, outcome and scoped/unscoped status.
No scoped ledger reference, quote reference or monetary value becomes a label.
Private dashboards show actual attempt rates/duration/denials, assigned queue
state and observed pending age. A workload sampler returns only counts and local
oldest timestamps for the authenticated worker principal; unknown is not zero.
Quality is an ephemeral qualified evaluation, not an invented durable backlog.

Future measured HIST-07 comparisons must run the same synthetic workloads, report
every ancillary call and retry, and compare exact canonical results. A faster
benchmark is not price evidence or approval of a provider's contractual retention.
P1-21 owns export/erasure/restore suppression; P1-24 owns fault/golden scenarios;
P1-25 owns final integrated evidence and P1-26 independent phase acceptance.
