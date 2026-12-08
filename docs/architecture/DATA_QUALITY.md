# Data quality and readiness — P1-19

P1-20's [financial browser](FINANCIAL_BROWSER.md) adds qualified local presentation
and a BFF evaluation endpoint. Ages and period are explicitly supplied and echoed;
no proposed product defaults/SLA are adopted. HTTP metrics use named fields for
exact numerator/denominator/basis rather than positional JSON pairs. Original
P1-19 service-only scope and actual evidence below remain historical.

Internal contract: `fincopilot_financial_domain.quality` and
`fincopilot_api.data_quality.evaluate`. Database-first, Owner/current
financial_data-consent scope only. No HTTP/UI, provider refresh, extra enrichment,
worker activation, financial calculation, new financial reader role or cache.

## Scope and bounded evidence

A verified tenant transaction and freshly resolved source workspace scope are
mandatory. Existing source RLS filters before the account/transaction limit.
Canonical confirmed aliases are excluded using P1-13; uncertain transactions are
not merged. Up to25 accounts and100 current posted records in an explicit period
(at most3660 days) are evaluated. First, at most101 authorized canonical headers
are materialized; their current versions are fetched with bounded indexed lateral
lookups. The first100 headers are filtered to posted records in the requested
period. Thus truncation covers headers outside the period or pending/removed
records too; a sparse/empty period sample never establishes complete absence.
Enrichment is looked up separately after bounding, not joined across all history.
An extra row detects overflow; its reference is
never returned. Account/record truncation flags qualify the result. No hidden or
revoked source count, excluded-ID list, upstream profile reference or bank payload
is returned. Business allocations/grants do not authorize source quality reads;
ADR-021 remains independent, including Accountant restrictions.

Additive0027 adds only `app.quality_lock(uuid[])`, a fixed authorization lock:
bounded unique account IDs, verified current tenant, actual source Owner, active
financial_data consent, current connection/namespace identity and namespace
status. Tenant/workspace/consent/namespace/account roots stay locked through
transaction completion. The app receives EXECUTE, no table UPDATE grant. The
collector re-reads account metadata under these locks. Existing source snapshots
lock transactions and return revision fences; changed source/classification/
allocation revisions abort evaluation with a generic retryable conflict. Expired
contexts and guessed/foreign/revoked IDs cannot authorize a report.

No financial data is rewritten or retained by the evaluator. Existing26 migrations
remain immutable.0027 can be reverted by dropping only its new function, with
no CASCADE or stored-data loss; deployment/reversion remain separate operations.

## Independent dimensions and clocks

| Dimension | What is evaluated | What it does not establish |
|---|---|---|
| Authorization | Current source Owner/tenant/consent and RLS | Permission from attribution, queue routing or an old readiness response |
| Balance freshness | Latest selected-source P1-14 observation; current-known boolean and trustworthy as-of time | Available credit as cash, a missing balance as zero, freshness from local insertion |
| History freshness/coverage | Explicit period, trustworthy source time and generation-bound coverage | Successful local import/empty response as complete bank history |
| Structural consistency | Current persisted source revisions/constraints within the sample | Full bank reconciliation or complete source delivery |
| Uniqueness/reconciliation | Confirmed canonical aliases excluded; other completeness remains unknown | Guessed duplicate merging, full transfer matching or an invented0-candidate count |
| Categorization | Current P1-16 category projection; confirmed/current mapped evidence | Raw legacy labels or suggestions as current confirmed categories |
| Enrichment | Locally visible selected-route observations; alignment separate | Received selected fields as verified same-bank-revision completeness |
| Attribution | Existing P1-17 confirmation/revision/allocation projector | Deductibility, tax treatment or a source access grant |
| Account coverage | Selected authorized canonical accounts, plus truncation | All accounts a customer might hold at their bank |

Balance `observed_at`, provider/bank synchronization time, local ingestion time,
last transaction date, enrichment observation/retrieval time and background sync
status are distinct. Account sample ingestion/transaction/enrichment maxima are
explicitly **in-sample** values. Local write/retrieval time is never promoted to
a reliable source clock. A future source timestamp yields unknown, not recent.
Unknown current remains unknown; an older non-null balance is not backfilled.
Credit/debt semantics and selected source selection remain P1-14 authoritative.
Current-balance presence and available-cash presence are separate booleans; a
real available zero is known, NULL remains unknown. Credit/debt capacity is never
available cash. Safe-to-Spend inputs require known available cash independently
of current balances; no monetary value or calculation is returned by quality.

Current source_readiness ranges lack generation-bound completeness proof; current
sync completion is local processing evidence. This collector deliberately emits
unknown history/source-sync fields rather than inventing a verified history
interval. Its pure domain contract accepts explicit verified coverage for a
future approved producer, but no endpoint accepts client-supplied quality evidence.
HIST-01/02 own that proof. The configurable evaluation Policy requires explicit
version/balance/source maximum ages from its caller; no proposed24/48/72-hour
product defaults or refresh SLA is silently adopted.

Provider failure never deletes authorized stored bank facts. Accepted enrichment
history authority can become unavailable independently. Category evaluation then
rolls back only its read savepoint and reports unknown evidence, preserving
source/purpose data; it never bypasses P1-15/16 gates or exposes protected provider
observations. Source authorization itself cannot be downgraded this way: its roots
are verified/locked before collection, and denied source access returns no data.
Enrichment status and observation/retrieval timestamps are read only after the
same accepted enrichment-history check has locked its source/route authority;
direct table RLS alone is insufficient. If that check denies access, their
metrics/timestamps also become unknown rather than exposing protected metadata.

## Denominators, currencies and status

Each group is `(currency,currency_exponent)`. Counters are exact integers, with
explicit bases: authorized current posted records in the selected period/sample,
or selected authorized canonical accounts for balance metrics. Removed/pending
versions and confirmed historical shadows do not inflate these denominators.
Unknown evidence uses an unknown denominator; exact eligible sample size remains
available independently. Zero denominator yields no ratio, never100%. Ratios
are Decimal with explicit six-place HALF_UP display rounding; their integer
numerator/denominator remain authoritative. There is no monetary sum/FX or global
quality score. Multiple currencies return separate groups and a warning.

Readiness fields bind capability, financial_data purpose, selected scope, period,
policy/rule version and explicit timezone-aware evaluation time. States:

- `ready`: the capability's current input requirements are satisfied.
- `ready_with_warnings`: usable inputs have explicit qualifications.
- `not_ready`: a known required input is missing/stale or business purpose needs
  confirmation/allocation.
- `unknown`: required evidence, source time, methodology or complete selected
  scope cannot be verified.

Account overview needs qualified account/balance evidence, independently of a
history algorithm. Period spending needs verified fresh coverage, with separate
classification qualifications. Business review additionally needs confirmed
purpose/current allocations. Safe to Spend/forecast require fresh known balances
and unknown future obligations/methodology remains an explicit missing requirement.
Recurrence, tax and health methodology remain unimplemented/unknown. No capability
calculation is implemented here, and data readiness never asserts algorithm
availability, absence of obligations, full bank coverage or a deductible expense.

## Phase2 and lifecycle handoff

Phase2 consumes internal authorized repositories and these qualifications; it
cannot independently call financial providers to fill a missing readiness flag.
HIST-03/04 preserve database-first reads/enrichment reuse. P1-20 owns transport/UI;
P1-21 owns production retention/export/erase/restore suppression; P1-22 owns paid
usage/budgets. P1-18 may invalidate future caches but a receipt is never authority.
There is currently no persisted quality cache, recurring evaluation or provider
operation. A future cache must bind tenant/actual recipient/purpose/period/policy
and source/consent generations, and reauthorize before use. Never reuse a report
as an access token after transaction completion or revocation.
