# Observed recurring-series evidence — P2-10

P2-15 now provides the [browser API and typed delivery contract](ANALYTICS_API.md)
for these established internal services. The producer scope below remains
transport-independent; no numeric policy default or new provider entitlement is implied.

The pure `recurring_series.detect` consumes bounded current canonical economic
`Contributions`, an explicit date-only `DetectionRequest` and per-account
`SeriesCoverage` produced from actual history/readiness. None is an access grant.
The current Owner/source/consent repository must supply and revalidate these inputs.
No HTTP field, provider call, source rewrite or external confidence model is added.

## Identity, streams and exact amounts

At most100 current sources are grouped by canonical account, source workspace,
currency/exponent, signed direction, supported whole-record economic kind and
normalized merchant. Normalization is case-folding and whitespace only; missing
or generic unknown merchants do not establish identity. Pending, removed,
unresolved, partial-meaning and refund streams do not become subscription expense.
Identical canonical delivery counts once; conflicting repeated payloads fail.
Card repayment, transfer and financing have distinct labeled streams and cannot
inflate subscription costs or inferred income. No account migration or owner link
is inferred from equal merchant/date/amounts.

Positive magnitude Money plus explicit direction represents each candidate amount;
it never replaces signed bank facts. Minimum/maximum are actual observations, and
typical amount is the **lower observed median**. This preserves exact integer minor
units without guessing fractional cents. Variation is explicit; an observed range
is not a guaranteed future bill. A signed source magnitude outside positive Money
bounds is rejected rather than clipped or converted through floating point.

Same-merchant overlapping repeated exact-amount streams with compatible individual
cadences produce separate candidate
keys and a multiple-stream warning, rather than one automatically merged series.
This partition is a review hint, not proof of two contracts. Same-amount expense
records compatible with a semimonthly schedule remain ambiguous: they may be two
monthly subscriptions. Same-day collisions are also explicitly ambiguous. A price
change without overlapping lanes remains a variable candidate for review. Repeated
alternating utility amounts are kept in their observed variable monthly series
when the price partitions have no supported cadence; repeated prices alone are
not evidence of independent schedules.

## Versioned deterministic calendar methodology

`recurring-series-v1` evaluates weekly/biweekly fixed intervals and semimonthly,
monthly, quarterly and annual calendar schedules. Semimonthly means two distinct
calendar anchors per month; it is never defined as fourteen days. Calendar anchors
clip to actual month ends, including February/leap years. Three calendar days is
the explicit matching tolerance, allowing observed weekend shifts without claiming
an adopted banking-holiday calendar. Current source dates are never rewritten or
converted into assumed midnight UTC timestamps.

Matching minimizes total absolute calendar-day displacement over consecutive
observed slots. Equally supported cadences remain ambiguous. Competing compatible
cadences retain a warning even when one has the smaller displacement. This is a
transparent deterministic methodology, not a calibrated probability. The next
range is the selected next nominal slot plus/minus the three-day tolerance,
qualified as an estimate. Ambiguous or unrepresentable date ranges remain absent.
The detector does not fill gaps with invented transactions.

At least three compatible observations plus current applicable history readiness
are required for moderate inferred evidence. Two are low-evidence review candidates.
Annual recurrence stays tentative even with three observations until a separate
user confirmation. No candidate is automatically confirmed or a planning obligation.

The optional `hints=` input accepts bounded `RecurringHint(transaction_id,
source_revision,provider,rule_version,reference_revision)` carriers. The collector
must derive a **positive** indicator from actual permitted current stored P1
enrichment, with current canonical source, selected route and lifecycle checked;
this is not a request to fetch enrichment or an HTTP attestation. The reference
revision binds actual provenance. A current hint can create a one-observation
low-evidence `needs_review` candidate with ambiguous cadence and no next date.
Stale or unselected hints cannot promote data, and hints never override economic
meaning, confirm a series, or prove a future obligation. Repeated identical hint
delivery is idempotent; conflicting current provenance is rejected. Providers'
verified complete recurring-series objects remain unsupported rather than being
fabricated from a boolean indicator.

## Completeness, missing observations and revisions

`SeriesCoverage(account_id,start,end_exclusive,readiness)` carries the actual
per-account interval and existing `MetricReadiness`: gross spending or economic
income under account activity, or literal net cash movement for settlement streams.
The source-backed collector, not a caller boolean, establishes the proof. It must
match currency/basis and the detection interval, have an explicit policy revision,
current comparable status and no missing requirements. Unconfigured numeric ages,
stale/partial/unknown source history or a source switch cannot prove completeness.
The detector has no default freshness age. Coverage-free observations remain useful
low-evidence candidates, with missing requirements.

A missed estimated observation can become `possibly_inactive` only with enough
evidence and actual complete coverage through the evaluation date. Otherwise it is
an explicit unknown; neither result claims cancellation or termination. Pure states
are `inferred`, `needs_review`, `possibly_inactive`. Manual confirmation, correction,
dismissal, pause and end decisions are the separately protected durable lifecycle
implemented by the internal service; those decisions must not be overwritten by
automatic detection. Underlying incompatible evidence must trigger review.

Stable keys bind grouping identity/method and an amount lane only where explicitly
split. Evidence revisions bind the current source snapshots, classifications,
allocations, contribution parts, request and actual per-account policy/readiness.
Source/meaning changes invalidate evidence even when a displayed amount is equal.
Current authority is separate and must be rechecked at every read/review. Future
commitments, caches, exports and UI reuse these boundaries and their own approved
scope. This document does not claim hosted-provider recurrence or production access.

Actual execution and lifecycle/privacy evidence belongs in
[P2-10 report](../implementation/phase-02/reports/P2-10_REPORT.md).

## Durable internal Owner lifecycle

`fincopilot_api.recurring_series.refresh` obtains current canonical economic
contributions and actual per-account history/readiness under the same verified
tenant transaction. At most25 accounts/100 records/75 metric proofs; truncation
withholds complete inference. Explicit trusted MetricProfile remains optional;
absence yields qualified low evidence, not a chosen production age.

An optional trusted server `reporting_date` controls elapsed-time assessment. No
workspace timezone is silently adopted from a datetime's offset. Without that
input use only an observed historical anchor and warn reporting_date_unconfigured /
inactive_assessment_withheld. This cannot label a missing payment inactive.

Current stored P1 hints are read through a fixed Owner/consent function: latest
immutable observation, current canonical source revision and exact current
`enrichment_prepare` proof/selected route must agree. A false/null/new incompatible
observation never falls back to an older true hint. No provider is contacted.
One valid hint can persist only low/ambiguous/needs_review evidence without a next
date; it is not income, an obligation or proof of a recurring subscription.

Additive0038 stores recurring_series, immutable recurring_history and idempotent
recurring_requests, all FORCE RLS and denied to direct application DML. Fixed
functions revalidate current Owner, consent, selected canonical account and source
facts/meanings/taxonomy/history/inventory before read or mutation. Stable keys do
not bind the observation period or authorization token. Current source proof is
separate from the detector's method/evidence hash. Repeated identical detection
has no second effect; explicit review uses revision+current proof+one request UUID.

Confirm/edit/pause/dismiss/end preserves manual amount/date/cadence overrides.
Automatic refresh never changes a terminal/suppression decision or silently
overwrites confirmation. Incompatible existing source meaning/cadence marks the
effective result needs_review while preserving manual state/override/history.
Candidate detection is not a confirmed planning occurrence; P2-11 owns those.

`get/list_series` deliver captured evidence, not a fresh automatic inference:
inferred/possibly_inactive has effective_state=needs_review and
captured_requires_refresh until a fresh evaluated `refresh` response. Stored
confirmation is an explicit user decision, not current bank completeness. A
source correction qualifies the captured result; removed/superseded evidence
returns only minimal incompatible/requires_refresh metadata after current account
Owner/consent checks, preserving overrides. No old source fields or historical
payload are disclosed through this incompatible path. History reports
source_incompatible instead of claiming a complete empty history. Owner can
explicitly dismiss/end; confirmation requires refreshed compatible evidence.
Revoked/foreign account, Owner, tenant or source authority still denies reads.

The first consumer includes section7 paged privacy export of all scoped review
revisions, bounded child-first erasure and atomic guarded demo reset. Suppression
replay before restored access invokes the same erasure wrapper; no erased series
is recreated. There is no new retention duration, share grant, external flow,
public endpoint, poller or scheduled activation. Existing manual external/backup
completion requirements remain. Forward repair/protected restore preserve user
history; no destructive downgrade of explicit decisions is provided.
