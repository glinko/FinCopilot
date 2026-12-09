# Financial metric catalog — definition version 1

This catalog and the pure domain
[registry](../../packages/financial-domain/src/fincopilot_financial_domain/metric_catalog.py)
pin Phase2§2.8 definitions. Registration does not claim that the future metric
calculator, authorized query, endpoint or screen is delivered. P2-07/08/11/12
implement their respective consumers; P2-02 supplies current scope/evidence and
P2-13 supplies versioned coverage/freshness policy. No arbitrary age threshold,
FX conversion, income prediction or provider request is introduced here.

## Shared contracts

- Money uses the existing bounded integer `Money` and string `amount_minor` JSON,
  with explicit currency/exponent. Group USD/EUR separately. Adding different
  currencies requires a separately approved conversion contract. Overflow is an
  error, never a float, wrapped integer or clipped amount.
- Source normalization uses the existing debit-negative canonical convention.
  Source sign/amount/date remain immutable. Expense/outflow display magnitudes
  are positive only where defined below; net measures can be negative.
- Historical default is posted, current canonical source revision. Active pending
  is separate; removed/superseded/replaced identities are excluded from current
  totals. Canonical identity and current selected source resolve duplicates;
  matching merchant, date or amount is insufficient.
- Reporting bases are `account_activity`, `economic_purpose`, `cash_movement` and
  `recipient_contribution`. One record may appear in alternative reports; never
  sum the account and purpose axes into a second purchase. Purpose parts conserve
  the source amount and require their current confirmed allocation revisions.
- Historical periods are `[start, end_exclusive)` over canonical date-only
  transaction dates. A date is never shifted through midnight UTC. Pending uses
  its current canonical date and stays outside posted totals; a posted replacement
  uses its own source date. Refunds use the actual refund date. Timestamp-only
  source conversion remains the versioned normalization contract; this catalog
  does not invent or substitute timestamps.
- Snapshot metrics carry each source's observed-at time and semantics; transaction
  period filters do not turn them into flows or imply simultaneous observations.
  Planning uses dated occurrences in an explicit context/horizon.
- Every result/evidence read revalidates current actor/tenant/source/consent and
  selected authority. Scope, source, effective decision, allocation/relationship,
  coverage and definition revisions accompany the calculation where applicable.
  Evidence references are scoped queries, not bearer capabilities. Metadata and
  synthetic fixture flags cannot authorize a record.
- Unknown, partial, stale or conflicting inputs retain a qualified/withheld state.
  A missing balance/coverage proof is not zero. An unresolved economic type/sign,
  relationship or purpose remains visible in unresolved activity; it is not
  forced into income/spending to complete a chart. Complete empty eligible input
  may yield a real zero only with its actual scoped completeness evidence.

## Registered definitions

`A` means account activity, `E` economic purpose, `C` cash movement, `R` recipient
contribution. Every row is version1. The registry retains machine-readable input
kind, date/status/amount/scope policy, inclusions, exclusions and evidence keys.

| Metric ID | Basis | Inclusion and amount contract | Primary consumer |
|---|---|---|---|
| observed_cash_current | A | Latest valid current cash asset observations; signed, per unique account/owner/currency; exclude credit capacity/debt | P2-08 |
| observed_cash_available | A | Reported known reliable available cash; preserve known zero; exclude current-only substitution and credit capacity | P2-08 |
| observed_liabilities | A | Known outstanding debt normalized to positive obligation using verified debt semantics; never blindly abs unknown signs | P2-08 |
| observed_net_position | A | Known observed assets minus known liabilities, signed with coverage; no full-net-worth claim | P2-08 |
| economic_income | A/E | Recognized posted earned/operating income; other supported income separately labeled; exclude financing/refunds/transfers/settlement | P2-08 |
| gross_spending | A/E | Recognized posted expense magnitude before refunds; include a card purchase once, exclude card repayment/principal | P2-07 |
| spending_refunds | A/E | Supported posted purchase-refund magnitude on refund date; no earned-income label | P2-07 |
| net_spending | A/E | Gross spending minus refunds for identical scope/period/currency/versions; refund-heavy period may be negative | P2-07 |
| economic_surplus | A/E | Economic income minus net spending; signed; no accounting-profit or cash-retained claim | P2-08 |
| cash_inflows | C | Positive posted movements in eligible cash asset accounts, including financing/transfers by basis | P2-08 |
| cash_outflows | C | Magnitude of negative posted cash movements; checking card payment counts, card purchase does not count again as cash | P2-08 |
| net_cash_movement | C | Cash inflows minus cash outflows; selected transfer legs cancel only when both are authorized/included | P2-08 |
| financing_inflows | C | Supported financing cash inflow, separately labeled from ordinary income | P2-08 |
| financing_outflows | C | Supported financing/principal cash outflow, separately labeled from operating expense; no guessed interest split | P2-08 |
| cross_context_transfers | C | Verified/confirmed visible context legs, signed/direction separated; no hidden-leg inference or automatic tax classification | P2-08 |
| unresolved_activity | A/E/C | Posted unresolved records/parts; signed items plus separate inflow/outflow magnitudes and counts preserve ambiguity | P2-07 |
| pending_activity | A/E/C | Active canonical pending only, separate directions/counts; posted replacement and removed records excluded | P2-08 |
| recurring_commitments | C | Current dated occurrences, confirmed and inferred separately; no duplicate settlement or inference-as-confirmation | P2-11 |
| safe_to_spend_estimate | C | Strict-available, no-future-income primary personal/authorized Household plan with explicit reserve/horizon | P2-12 |
| business_unallocated_cash | C | Same primary discipline for one business operating context; no combined personal/business estimate or distributability claim | P2-12 |
| granted_business_expenses | R | Magnitude of current negative posted expense allocations from verified eight-field grants; preserve signed source evidence | P2-07 / P2-02 boundary |

Transfer, financing and debt-settlement recognition requires current supported
evidence/decisions. Heuristic candidates remain reviewable and unresolved. Source
facts stay intact. The registry's classification/relationship evidence keys do
not implement matching, classification precedence or a new source writer.

## Restricted recipient contribution

Accepted0025 grants represent posted expense allocations with negative signed
amounts. `granted_business_expenses`, version1, has runtime reference
`granted_business_expenses_v1`. Negative12000 plus negative3000 source minor units
produce signed evidence negative15000 and expense display15000, per business and
currency. There is no issued positive-grant fixture or generic income grant.

Source projection remains exactly: id, business_id, amount_minor, currency,
currency_exponent, date, merchant, purpose=business. Its amount is the granted
business part. No original personal amount, remainder, account, category, note or
balance enters the recipient result. Date/merchant/business/currency groupings
must use the identical currently visible contribution set.

Deduplication uses a verified private canonical contribution identity plus current
source/allocation/grant/recipient revisions. Repeated delivery of the same proven
contribution counts once. Distinct proven identities remain distinct even when
visible data is identical. Conflicting values for one identity withhold the
affected result as `unproven_overlap`. Revocation denies/invalidates old results
and evidence; it cannot become an apparently complete zero. Private identity and
authority metadata used in the golden fixture are server-side test inputs and
are not extra recipient fields or client-supplied authorization.

This result describes granted expense contributions. It cannot establish complete
business finances, business income, profit, cash, tax deductibility or access to
the source. ADR025 adds a separate derived read; the ADR022 list endpoint's
no-total contract remains unchanged.

## Primary liquidity and readiness definition

ADR024/025 place deterministic baseline liquidity in Phase2. For each eligible
currency and one planning context, start from reliable authorized available cash.
Exclude inaccessible/restricted funds, credit capacity and another entity's cash.
Current cash never substitutes for unknown/unreliable available cash. Known
available0 is a real input; unknown yields estimate=null/not_ready.

The primary path includes **no future inflows**, including user-confirmed future
income. Required outflows include supported obligations, debt cash payments and
user-supplied/confirmed essential spending within an explicit horizon of at most
30days. Confirmed settlement/pending holds already reflected in starting cash are
not deducted twice. Reserves must be explicit and nonoverlapping with excluded
cash or another protected reserve. Missing critical coverage/planning inputs,
stale/unknown available semantics, ambiguous cash-account duplicates, invalid
context/horizon or inconsistent settlement withhold the estimate.

Evaluate initial and all event-boundary headroom: cash minus protected reserve.
Estimate=max(0, minimum headroom); reserve shortfall=max(0, negative minimum
headroom). End-of-horizon balance alone is insufficient. Reserve shortfall is
not an overdraft amount. A separately labeled conditional path may include only
explicitly selected confirmed future income with dated assumptions; it never
replaces the primary result. Without reliable within-day timing, outflows precede
inflows; use earliest required outflow/latest eligible inflow for date ranges.

These are registry/fixture obligations, not the full P2-12 algorithm. P2-12 still
owns validation, scheduling/settlement, changing reserve floors if supported,
scope/consent races, readiness response/evidence and real consumer tests. P2-13
pins justified metric-specific age/coverage policies; none is guessed here.

## Independent reference fixtures and evidence

[Golden JSON](../../tests/evaluation/phase2_metric_golden_v1.json) stores original
synthetic inputs and literal expected results independently from production
definitions/calculators. It is never imported by domain/API runtime.
[Unit checks](../../tests/backend/unit/test_metric_catalog.py) exercise actual
registry/date/Money contracts and independent reference arithmetic. These do
not prove a future calculator, database authorization, browser or hosted bank.

- Phase2§2.21.1 ledger: income11800, gross1350, refunds200, net1150,
  surplus10650 and observed cash movement13300USD, including financing2000.
  Source-account versus purpose reports stay distinct; salary/loan/card payment
  and refund are not interchangeable economic classes.
- Per-owner/as-of snapshot vectors retain differing observation times. Currency
  groups remain separate. String-encoded values above2^53 retain a one-cent
  difference. Date-only boundaries remain unchanged across display timezones.
- Pending/removed/unresolved vectors retain active identity/direction and counts.
  Recurring vectors separate confirmed/inferred occurrences.
- Recipient negative source contributions, duplicate delivery, distinct proven
  identities, conflict/revocation dispositions and field allowlist are explicit.
- Primary/conditional ordering vectors cover742USD baseline; an earlier bill's
  reserve shortfall200 despite later income; income-before-bill conditional400
  while primary remains0; same-day conservative order; reflected pending;
  unknown available versus known zero; separate business operating context.

F2-006/023/026/052 and MET-01 apply here only to this definition/reference slice.
Future P2-07/08/12/15/24 consumers must compare their actual results to these
independent expectations and retain current authorized evidence. Any semantic
change increments the definition version and updates source-bound catalog,
fixtures, consumers and required review; source history is not rewritten.
