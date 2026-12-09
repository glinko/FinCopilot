# Qualified selected-source balances — P2-08

Internal balance_analytics.owner reuses the existing forced-RLS balance_history,
current canonical Owner selection and quality_lock. No new schema, definer, source
writer, provider fetch, role or public endpoint. At most25 selected canonical
accounts; overflow is explicit and withholds selected-scope complete totals.

## Current snapshots and provenance

Select globally by the ACCEPTED P114 source order: observed_at descending NULLS
LAST, then recorded_at and UUID. Do not substitute arrival-time order or filter
current balances by transaction dates. Untimed remains current only if no timed
observation exists for that source. No per-field backfill: newer null current or
available remains unknown, available0 remains known. Unsupported account kinds
cannot become cash. Credit limit/available credit never enter cash reserves.

Cash current/available, known liabilities and informational observed net position
are separate per currency and owner/workspace, with explicit known/missing counts
and exact source observation IDs. No combined spendable personal/business pool,
full net-worth, distributable-cash, profit or taxable-income label.

Debt requires actual0022 balance-v1 source-bound normalization/raw/proof validated
by the existing protected SQL writer. Legacy unbound debt sign is unknown; never
abs an arbitrary legacy number. Verified negative debt denotes overpayment: known
liability0 plus separate qualified overpayment, not newly inferred liquid cash or
an unsupported asset completing net position. Source semantics must match actual
current canonical account type/currency/workspace; conflicts fail closed.

Actual current selected-source timestamps feed existing P213 per-metric balance
readiness directly, independent of unrelated transaction history. There is no
caller complete flag or default age. Missing/future/untrusted/stale clocks, unknown
semantics and selected-account truncation qualify/withhold complete values. An
old observation remains a source fact, never made fresh by local retrieval.
Current source controls/route/choice revisions participate in report revision;
a same-value source reselection must not masquerade as unchanged selection.

## Actual historical observations

Root returns current plus at most100 actual plot observations and opening/closing
anchors, bounded105 observations/account. History uses the SAME actual selected
source account and binding as current; no pooling of alternative sources. An
opaque stable source-family hash identifies account/binding/normalizer semantics,
not a bearer grant or full authority fingerprint. Source choice and authority
remain separate current read revisions. Historical truncation labels a sampled
history; independently known current balances and exact retained endpoint deltas
are not erased. No reconstructed daily balances, forward-fill, missing-as-zero
or synthetic anchor. Aware timestamps compare absolute UTC instants, including
DST-fold cases; displayed source timestamps remain unchanged.

Plot points lie in explicit half-open aware history bounds. Opening is an actual
observation <=start; closing may be <=end, with exactendanchor permitted for delta
but excluded from the plot. A known source-family/clock-compatible endpoint delta
is only that observed difference, not proof of daily coverage or matching dates.
Missing/changing family, unknown values/clocks or future endpoints remain qualified.

## Cash reconciliation without guessed calendar

ReportingCalendar(version,zone,workspace_ids) is an INTERNAL trusted server policy
carrier with no operational default or HTTP field. This repository has no adopted
workspace calendar configuration. Without one the service returns actual history/
delta plus not_comparable/reporting_calendar_unconfigured. A named synthetic UTC
policy proves tests only and does not set real customer reporting timezone.

Compare only if current selected workspace policy covers the SAME query; explicit
history bounds match that calendar's exact query-date boundaries; actual trusted
same-family opening/closing are EXACTLY those instants; and actual P213 current
cash history is complete for the same canonical account/currency selection.
Contributions keep their canonical date-only dates; no midnight-UTC reinterpretation.
Source composition may combine independently selected balance and transaction
providers only through already confirmed canonical account identity. No hidden
source identity is inferred from matching amounts/merchants. Missing clock/calendar/
period/account/source/history means not_comparable, not a mismatch or zero.

A real snapshot delta different from the corresponding literal cash movement
returns mismatch/cause_unresolved. No balancing transaction is created; pending,
coverage, timing or account changes are possible explanations, never asserted
causes without evidence. This warning is not an accounting reconciliation/profit
statement. Existing current Owner/consent/RLS/revocation rules apply to every
calculation and delivery. No retention change or active derivative/cache.

Actual checks and limitations: [P208 report](../implementation/phase-02/reports/P2-08_REPORT.md).
