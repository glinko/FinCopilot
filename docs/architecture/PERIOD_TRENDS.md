# Comparable periods and observed contributors — P2-09

P2-15 now provides the [browser API and typed delivery contract](ANALYTICS_API.md)
for these established internal services. The producer scope below remains
transport-independent; no numeric policy default or new provider entitlement is implied.

Internal `period_trends.owner(context, selection, periods, evaluated_at, profile=...)`
revalidates current Owner/tenant/consent/source scope, then pins the identical
canonical account inventory for both periods. Both current selections and results
are created in the same verified tenant transaction under existing reconciliation
and source/consent fences. A saved report is not an access grant. No new HTTP,
client, persistent cache, provider call, source writer, role or migration.

## Reporting dates and explicit windows

`DateWindow(start,end_exclusive)` preserves canonical date-only facts. There is no
conversion to midnight UTC and no implicit operational reporting timezone. The
trusted caller supplies the reporting date/window established by its context.
Windows are bounded to3660days and nonoverlapping. `previous_period` gives the
immediately preceding equally long interval (including7/30days and custom ranges).

`month_to_date(as_of)` compares the same number of elapsed days in this and the
previous calendar month. If the previous month is shorter, BOTH compared windows
use its available days. `requested_as_of` retains the requested date and the
`current_window_clipped_to_comparable_elapsed_days` warning makes the shorter
current comparison explicit: March31 vs nonleap February compares March1–28 and
February1–28, not March1–31 vs February1–28. The returned boundaries are mandatory
display context; this result never claims to include the rest of the current month.

`full_months(year,month)` compares complete calendar months and discloses different
lengths. Unequal explicit `custom` windows retain observed deltas but do not yield
a definitive comparable trend. No inferred timezone or date-age default.

## One authoritative calculation and exact changes

The service invokes the accepted income/cash producer once for each period. That
producer already calls P2-07 spending on the SAME contributions, purpose filters
and current P2-13 readiness; its spending groups are reused directly. Metrics
include gross/refund/net spending, economic income/surplus and literal net cash.
Each change retains its own basis (`account_activity`, `economic_purpose` or
`cash_movement`), currency/exponent, both source-ID sets and count change.

`observed_change` is an explicitly qualified difference between known observed
subtotals. `absolute_change` and `relative_change` require both complete applicable
periods, identical selected accounts/current source evidence, calculation and
classification policies, compatible basis/purpose and real current history proof.
Missing/new accounts, partial acquisition, source generation loss, stale/unknown
clocks, unresolved meaning or incompatible purpose evidence withhold comparison.
An unavailable currency, total or partial missing bucket is not fabricated zero.

Money remains exact integer minor units. Relative change is an exact reduced
unitless numerator/denominator, not float or rounded percent. Previous zero yields
an absolute comparable change but an undefined relative change (`zero_baseline`).
A negative net baseline, e.g. refunds exceeding expenses, is not a meaningful
growth denominator and similarly stays undefined (`negative_baseline`). Overflow
fails rather than clipping. Distinct currencies never combine or imply FX.

## Contributors, current classification and evidence

P2-18 adds replay metadata to the browser response: current/previous contribution
source revisions, the previous scope key and the exact server-pinned previous
query. That query preserves the compared account inventory, including the
difference between an omitted account filter and explicit selected accounts.
Both contributor evidence sets resolve through the current metric-evidence
adapter under their own period/query/source proof. The evaluation-time report
hashes remain report identities and are never treated as replayable source hashes.
The calculation and eligibility policies below are unchanged.

Merchant/category/subcategory deltas come from the same P2-07 buckets and retain
both evidence sets. Each dimension decomposes the same exact net change; the
three alternative axes are never added together. Missing buckets become zero
only within genuinely complete compatible periods. Unknown identities cannot
support a definitive contributor; merchant label grouping is explicitly labeled
`merchant_label_group_not_verified_identity`, not a new canonical merchant merge.

Both windows use current protected decisions and the same current classification
policy. Category correction rebuilds both period evidence sets and invalidates
the report revision, rather than comparing an old saved category total against a
new one. The comparison describes current classifications, not what category was
displayed historically. It does not infer cause, customer intent or a one-off
purchase from the amount alone. A future drill-down must reauthorize and compare
these revisions before claiming its rows belong to an older aggregate.

The revision binds both actual producer revisions, current authority, proof
vectors, policy, exact results and evaluation time. Real generation-bound source
proof is read through existing `analytics_history.current`; neither local import
completion nor min/max transaction dates supply completeness. The explicit finite
synthetic Mock dataset exercises real existing acquisition/normalization/SQL proof
and separate reporting windows; it establishes no hosted provider capability or
operational freshness age. Unconfigured policy stays qualified.

## Validation and downstream handoff

Unit tests cover literal boundaries, contributor reconciliation, zero/negative
baselines, precision, unavailable evidence and policy/source/inventory mismatch.
Real PostgreSQL tests cover the current two-period producer, actual finite Mock
acquisition, new account incompleteness, freshness/generation invalidation,
category correction without bank-fact writes and actual revocation serialization.
Source-bound actual execution and remaining limitations are recorded by the
coordinating task report; local collection is not PostgreSQL execution.

P2-15/18 consume these internal contracts with their own current rights and exact
transport. No savings/profit/net-worth/predictive claim or new privacy duration.
