# Trusted analytics readiness and source coverage — P2-13

P2-15 now provides the [browser API and typed delivery contract](ANALYTICS_API.md)
for these established internal services. The producer scope below remains
transport-independent; no numeric policy default or new provider entitlement is implied.

## P2-12 consumer boundary

The internal [liquidity collector](BASELINE_LIQUIDITY.md) reuses actual P2-08
selected balance observations and its internal typed `metric_windows`. It assesses
`safe_to_spend_estimate` or `business_unallocated_cash` under that metric's own
explicit origin/age row and the catalogue's `cash_movement` basis. An observed-
balance rule cannot qualify planning; a planning-only profile does not require
an unrelated observed-metric clock. No operational age default is introduced.

`MetricWindow.planning_report` accepts only the actual typed pure liquidity
producer result, not a caller ready boolean. A missing report retains the P2-13
planning_inputs_unavailable prerequisite; wrong metric/horizon/currency or missing
critical actual plan inputs withhold readiness. Actual eligible ownership, source
available/hold/restriction semantics, calendar, coverage/reserves and reflection
are checked by P2-12 in addition to the current balance/authority inputs. History
alone remains explicitly noncritical for a confirmed near-term plan. A temporary
internal mathematical result never reaches delivery until its own metric clock
and current source/Owner/consent checks qualify it. Public/API callers cannot inject
this internal proof. Primary excludes all future income; conditional stays separate.

Status: P2-13 verified; see its source-bound report. Internal explicit-profile contract is
authorized by the accepted versioned Policy/no-default design. No operational
numeric policy is activated, and no new HTTP route is introduced.
Existing ready / ready_with_warnings / not_ready / unknown remain the response
states; partial, stale and blocked describe evidence/reasons.

## Typed source contract

`fincopilot_financial_domain.history_coverage.HistoryAttestation` is an immutable
server-side carrier with origin=`mock-bounded-snapshot-v1`, snapshot/manifest
SHA256 digests, date-only start/end_exclusive, actual source observed_at and
tuple of HistoryAccountCount(external_id, records). There is no complete boolean,
local write clock or caller-supplied authorization. Its interval is bounded and
its finite source manifest contains at most100 rows and100 distinct accounts.

`BankPage.history_attestation` defaults toNone. Existing two-argument readers and
normalization retain their old contract. Only present typed metadata is added to
the worker payload. Actual worker/source/lease and all page/position/checkpoint
rules remain authoritative; metadata alone cannot publish complete evidence.

`providers.mock_history.MockHistoryReader(provider, context, connection_id,
profile_id, page_limit=50)` is explicitly composed by trusted server/test code.
It accepts the exact existing MockProvider, validates actual profile connection
and account inventory against the current claim, and obtains the actual bounded
source SyncBatch, including declared interval and source clock. It hashes the
finite source records and per-account counts; every real fetched page must match
that source manifest. Unknown/inconsistent metadata yields no attestation.
It never imports the independently stored test oracle. The one-day default Mock
snapshot proves only its advertised one-day interval, not multi-month bank data.

P2-09/P2-10 add an explicit immutable `MockDataset` server/test configuration to
the same exact MockProvider: at most100 unique fixed-inventory source records,
validated date interval and aware source clock, content-bound snapshot identity.
Default data remains the same one-day snapshot. This is actual synthetic source
input, not a declaration about local database contents or a test oracle imported
by the reader. The unchanged reader verifies full source/page/inventory and the
existing producer revalidates every generation/checkpoint/current source. No new
history origin, hosted capability or complete flag is accepted. Multi-period and
recurrence positive fixtures must execute that full acquisition path.

Quiltt/Scenario subclasses, bare empty BankPage, local completion, min/max
transaction dates and ingestion timestamps cannot acquire this origin. Existing
hosted source bounds are not accepted automatically; P2-25/29 require actual
adapter capability/evidence before extending the closed origin contract.

## Atomic producer/read contract

Additive0035 follows P2-04's0034. A fixed outer worker.sync_commit wrapper does
preserve the original signature/private ACL and every existing lease, source,
reconciliation, budget, normalization and checkpoint gate. A current head per
binding resets on every new relevant run before any new page completes.
Stable attestation on all pages, complete inventory, zero issues and exact
accepted/current canonical membership are prerequisites for a complete interval.
Source/reconciliation mutations invalidate the derived head. No missing source
fact is deleted to make a manifest reconcile.

`app.analytics_history_evidence(account_uuid)` is Owner/consent-only and
derives the selected source from actual current routes/bindings, never request
flags. It compares current mapping/config/profile/consent/lifecycle proofs
against captured acquisition. Missing, partial, unsupported or changed evidence
remain qualified; authorization loss denies reads. Actual PostgreSQL/broker proof is recorded in the P2-13 report; this
contract never substitutes for current task evidence.

Source freshness and completeness are independent. A proof will retain the
source's observed clock; local run/update times remain technical fields only.
Future timestamps are unknown at evaluation. A query outside the declared
interval cannot become comparable merely because all available pages finished.

## Metric policy contract and optional operational configuration

Audit found no adopted numeric metric ages. Existing domain Policy validates a
version and explicit positive balance/history ages<=366days. Proposed policy is a
trusted server-owned per-metric registry with explicit origins/applicability;
unconfigured metrics remain unknown/withheld, without falling back to a global
age. Named synthetic policies may test precise boundaries without becoming
product defaults or provider update SLAs. The internal contract needs no new approval under the
already accepted Policy design. Actual product ages remain unset; the open
question is an optional later Sandbox configuration choice, not a code gate.

All21 metric definitions retain their own source/decision evidence requirements.
Observed subsets can remain available with warnings. Unknown available cash and
unknown essential planning inputs withhold estimates; current cash never fills
available cash and reliable zero stays zero. P2-12 calculation/recurrence claims
are outside this task's prerequisite evaluation.

## Lifecycle and independent evidence

Proof is derived scoped metadata, not another financial store or bearer grant.
0035 includes first-consumer export/erasure/restore handling, nesting the
actual0034 privacy wrapper rather than copying applied predecessor code. Private
canonical/source proofs do not enter recipient fields or logs. Current authority
is rechecked on each use; no cache may serve a formerly ready report after loss.
Actual bounded PG/broker/race, migration/recovery and unit checks passed at
bdec9b2; see the source-bound P2-13 report for exact commands, fixtures and limits.
Local checks or source review alone never substitute for these results.

The SQL reader returns only closed state/reason, generation/revision and source
origin/interval/observed clock. Binding/run IDs, manifests and generation proofs
remain private. `analytics_history.current` parses that fixed result. Internal
`data_quality.evaluate(..., trusted_history=True)` fetches this actual SQL proof
while retaining its original per-record evidence collector; defaultFalse keeps
accepted P1 behavior. No HTTP option or client proof injection is introduced.

Heads have one-to-one current run association and follow existing bounded run
erasure by ON DELETE CASCADE. Section0 privacy export augments existing account
rows with minimal captured metadata without changing keys/cursors; all remaining
sections delegate to the immediate0034 wrapper. Captured metadata is explicitly
not a reusable current-authority proof.

## Source mutation and acquisition lock order

The fixed outer commit first validates the registered worker, then takes the
existing tenant reconciliation mutex before work/head/source rows. Its immediate
predecessor retains every current run/lease/source/CAS check. Direct Mock import
(including explicit source correction/removal), initial/history schedule, webhook
seed, incremental poll, demo reset and verified privacy erasure use same-signature
outer wrappers to take that mutex before source/head mutations. Reconciliation
already takes it before source rows. Owner evidence keeps the current head FOR
SHARE until transaction end. This prevents a source-row -> head versus head ->
source-row inversion and makes new-run invalidation serialize with retained reads.
Private old aliases are revoked; no financial consent is added to privacy erasure
and no SQL timeout is changed. Manual CSV remains isolated provider=manual with
immutable imports and cannot acquire the Mock-only history origin.

## Explicit metric profile — implemented contract, no operational ages

The internal profile/readiness contract below implements the already accepted
explicit versioned Policy/no-default design. It is not an activated operational
policy. No maintainer answer or new policy approval is claimed. No production or
Sandbox product age has been selected; choosing operational ages remains an
optional later configuration decision. Named synthetic test profiles provide
repeatable test boundaries, without establishing defaults or provider SLAs.

A profile has `profile_id`, immutable `version`, a canonical-content
`revision` digest and an explicit entry for each catalog metric/version. Each
entry declares each clock's applicability, allowed evidence origins and its own
`max_age_seconds`. Applicable configured ages must be positive and at most366days
(the existing domain Policy constraint, not a new wider range). A not-applicable
clock has an explicit null age; it must not be implemented by a fabricated dummy
age. An applicable null age means unconfigured/unknown. There is no inheritance,
profile-wide age, fallback24hours, or inference from a provider refresh schedule.
An absent/invalid profile or missing applicable entry cannot make a metric ready.
A changed entry requires a new immutable version/revision, never in-place mutation.
Only trusted server configuration selects the profile; client query flags,
account metadata and provider response fields cannot select or edit it.

For example, the following is an intentionally inactive entry, not a runnable
configuration or chosen age:

```json
{
  "profile_id": "sandbox-explicit-metric-policy",
  "version": "1",
  "configuration_state": "unconfigured",
  "metric_id": "gross_spending",
  "definition_version": "1",
  "balance": {"applicability": "not_applicable", "max_age_seconds": null, "origins": []},
  "history": {"applicability": "required_for_complete_period", "max_age_seconds": null, "origins": ["mock-bounded-snapshot-v1"]}
}
```

The explicit applicability entries below cover all21 current catalog metrics. `unset`
means that metric's applicable age is still unconfigured, not that another row's
age can be reused. Applicability describes qualified whole-period conclusions;
authorized source facts and explicitly labeled observed subsets remain readable.
The metric catalog's other financial/evidence requirements remain in force.

| Metric ID, definition1 | Balance age entry | History age entry | Additional critical evidence |
|---|---|---|---|
| observed_cash_current | Required, unset | Not applicable | Cash semantics; current observation per unique account |
| observed_cash_available | Required, unset | Not applicable | Reliable reported available cash; null stays unknown |
| observed_liabilities | Required, unset | Not applicable | Verified debt/sign semantics; no credit-limit substitution |
| observed_net_position | Required, unset | Not applicable | Known scoped asset/debt coverage; no full-net-worth claim |
| economic_income | Not applicable | Required for complete period, unset | Current recognized economic type and purpose evidence |
| gross_spending | Not applicable | Required for complete period, unset | Current expense recognition and canonical identity |
| spending_refunds | Not applicable | Required for complete period, unset | Current supported refund relationship/recognition |
| net_spending | Not applicable | Required for complete period, unset | Same-scope/version gross and refund inputs |
| economic_surplus | Not applicable | Required for complete period, unset | Same-scope/version income and net spending |
| cash_inflows | Not applicable | Required for complete period, unset | Current verified cash-asset account semantics |
| cash_outflows | Not applicable | Required for complete period, unset | Current verified cash-asset account semantics |
| net_cash_movement | Not applicable | Required for complete period, unset | Same-scope/version inflow and outflow evidence |
| financing_inflows | Not applicable | Required for complete period, unset | Supported financing recognition; no income relabeling |
| financing_outflows | Not applicable | Required for complete period, unset | Supported principal treatment; no inferred interest split |
| cross_context_transfers | Not applicable | Required for complete period, unset | Current verified relationship; no inferred hidden leg |
| unresolved_activity | Not applicable | Required for complete period, unset | Explicit unresolved direction/category, never forced income/expense |
| pending_activity | Not applicable | Required for complete period, unset | Active canonical pending revision; posted replacement excluded |
| recurring_commitments | Not applicable | Required for relevant pattern interval, unset | P2-11 occurrence/settlement methodology and sufficient observations |
| safe_to_spend_estimate | Required, unset | Explicitly noncritical for a confirmed short-horizon plan | Eligible context, known available cash, confirmed required outflows, reserve/date/overlap proof |
| business_unallocated_cash | Required, unset | Explicitly noncritical for a confirmed short-horizon plan | Eligible operating context and same strict planning proof; no distributable-cash claim |
| granted_business_expenses | Not applicable | Not applicable | Actual current eight-field recipient grants and private contribution deduplication; selected contributions only |

For history clocks, the only implemented completeness origin is the bounded
actual Mock origin above; its one-day default interval cannot qualify a longer
period. Future hosted origins need their actual P2-25/29 acquisition proof and a
separately explicit allowed-origin entry. Balance-clock origins reuse the
existing trusted P1 provenance (`provider_record` with `instant` precision, or an
existing explicit synthetic Mock balance observation). Local ingestion, last
transaction date, unbound source_readiness and run completion remain excluded.
A clock-origin entry does not grant access, invent a timestamp or establish
complete account/source coverage. Recurrence/planning prerequisite entries do
not implement their future algorithms or make unknown obligations zero.

Raw completeness is the bounded acquisition's current-generation interval and
membership proof. Freshness is a separate comparison of its actual source clock
against trusted server evaluation time and that metric's configured maximum age. A
complete but stale interval cannot support a definitive current comparison;
unknown/future/untrusted clocks remain unknown. Unknown available cash withholds
planning even when current cash is known. Known available0 remains a real zero.

The existing statuses remain `ready`, `ready_with_warnings`, `not_ready` and
`unknown`. Proven critical missing/stale evidence is not_ready; unconfigured or
unproven critical evidence is unknown. Both withhold an unsupported estimate or
comparison with value=null. Ready_with_warnings may describe an explicitly
qualified observed subset, and must not downgrade a critical planning blocker.
Partial, stale and blocked are dimensions/reasons, not extra top-level statuses.
Stored facts remain accessible under current rights regardless of profile
configuration; no profile retroactively revokes an already authorized fact read.

Any future cache key must bind exact profile ID/version/content revision,
metric-definition version, basis/period/currency and current scope/authority and
source-generation evidence revisions. Evaluation time and the first applicable
age-expiry boundary must also be honored; a cache hit never extends freshness.
Each use revalidates current authority and evidence. Replacing/removing the active
profile makes older ready entries unusable. This proposal adds no cache now.

Actual numeric per-metric operational ages remain unset until explicitly
configured and justified for the intended environment and proven origins. The
optional open question concerns that later Sandbox configuration, not permission
to implement this existing contract. Clearly named synthetic profiles supply
only test ages and exact boundary/future/expiry oracles; those values are never
copied into product defaults or provider claims.

The evaluation clock comes from trusted backend composition, not an HTTP
claim that can backdate a current estimate. Explicit historical as-of analysis
must remain labeled separately from current readiness; deterministic fixture
clocks and ages establish tests only.

## Internal implementation and current evidence availability

`metric_readiness.MetricProfile(profile_id, version, rules)` is frozen; rules are
an immutable tuple of unique MetricRule entries, with closed origins in frozen
sets. ClockRule carries an explicit max_age orNone; applicable absent entries
stay unknown. Non-applicable clocks must remainNone. The profile content revision
hash includes exact age microseconds and sorted origin sets, so different content
cannot share a readiness fingerprint merely by repeating the version label.

`assess_metric(MetricWindow, MetricRequest, profile)` inspects only applicable
inputs and returns four-status prerequisites, missing reasons, warnings, observed
subset availability and comparison eligibility. It computes no money: value is
alwaysNone. Balance-only readiness does not depend on historical record count or
age; historical readiness does not require an unrelated balance. Available cash
uses its known-presence proof independently of current balance; zero is present.
Partial/stale required history prevents comparison while stored facts stay readable.

The existing data-quality retrieval is shared through private `_collect`, retaining
its actual per-record flags and authorization locks. Its accepted evaluate(...,
Request, Policy) output/default remains unchanged. Internal analytics_readiness
.evaluate_owner revalidates the current P2-02 OwnerSelection first, even without a
profile, then filters the exact selected account IDs/currency before bounded
collection and grouping. Period and basis come from that current selection.
No caller supplies a completeness flag, raw trusted evidence or a client policy
selector. The read-result revision binds exact policy content, scope/authority,
request/evaluation time, selected source/classification/allocation revisions,
trusted history head revisions and actual balance observation identity. There is
no active cache or reusable authority token.

The P1 collector's categorization/purpose flags are not effective economic
interpretation/relationship evidence. Without an actual P206 result tuple,
economic metrics retain economic_interpretation_unavailable. P207's internal
spending producer now composes current P206 Contributions with this SAME current
selected source window/tenant transaction. MetricWindow.economic_contributions
defaults toNone for existing callers; a present tuple requires unique actual
posted IDs, currency/period alignment, exact posted count and no unresolved
parts before it can discharge that one prerequisite. Actual P213 history,
explicit policy ages and all truncation/purpose gates remain independent. It is
not a client proof field or grant. See SPENDING_ANALYTICS.md. Recurrence and
planning producers remain unavailable until their assigned tasks. The private collector includes current pending evidence only when the current
Owner query explicitly selected pending and the requested metric needs it. Posted
records remain separate and accepted P1 evaluation stays posted-only. An actual
bounded pending tuple (including a genuinely empty tuple) replaces the unknown
uncollected state; current history clocks/generations, dates and truncation still
gate a complete pending conclusion. A query that did not select pending is
not_ready/pending_not_selected. No pending amount calculation or broader account
selection is introduced. Restricted recipient analytics keeps its existing
P2-02 service; Owner collection does not impersonate that audience or invent its
projection proof. These prerequisite results are not claims that future metric
calculators, recurrence or planning algorithms have been implemented.


## Current recipient readiness producer

`evaluate_recipient(context, RecipientSelection, evaluated_at, profile=...)` calls
P2-02 recipient_summary first on every invocation, including profileNone. It uses
that existing actual eight-field grant producer's current scope/evidence revision
and ready/withheld outcome; it never invokes Owner collection or substitutes the
grantor. With an explicit granted_business_expenses profile entry (both clocks
not applicable), a verified selected summary yields ready_with_warnings and
selected_grants_only. An unconfigured entry or actual withheld/unproven overlap
remains unknown. Per-currency readiness groups contain valueNone and no items,
projection IDs, source fields, totals or new financial calculation. Comparison
eligibility is false: selected grants do not establish complete business finances.
The result revision binds actual recipient scope/summary revisions, exact profile
content and evaluation time. Old saved selections and revoked rights retain the
existing P2-02 denial/conflict behavior. Owner readiness explicitly rejects this
metric. Pure account-window assessment has no recipient proof and cannot invent
one; the actual service, rather than a caller boolean, supplies this boundary.


## P2-08 consumer handoff

P208 now consumes the same typed current economic producer for income/surplus and actual cash-account-only coverage; unrelated proven nonincome purpose is not an income prerequisite. Snapshot readiness uses current selected balance source metadata independently of transaction history.
