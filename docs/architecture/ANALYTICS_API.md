# Analytics browser API — P2-15

Implementation checkpoint; the whole P2-15 task remains open. The generated
[OpenAPI](../api/openapi.json) and `packages/api-client` describe the actual routes.
These routes reuse existing financial producers and are local reads: no provider
request, recurring detection refresh, insight refresh or durable financial write
is performed by an analytics read.

## Authority and selection

Use the existing same-origin cookie BFF. Each request requires the active tenant,
`X-Tenant-ID`, `X-Session-Generation` and, for these POSTs, `X-CSRF-Token`. Cookies,
tenant membership and current source consent are rechecked through the browser
transaction. Bearer tokens, API keys and arbitrary external origins are not a
new supported client contract; API-EXT-01 remains a separate proposal.

Read POSTs carry a closed, bounded structured selection in their body rather
than financial scope identifiers or evidence in a URL query. POST does not make
them refresh or mutation operations. Normal API `Cache-Control: no-store` applies.

`/api/v1/analytics/owner` routes select the current Owner scope; selecting a
workspace does not grant access. The body `query` contains the existing
`AnalyticsQuery`: view, explicit workspace IDs, optional account IDs, inclusive
start/exclusive end date, basis, currency and pending inclusion. Invalid periods,
view/workspace mismatches, unauthorized accounts and unknown body fields fail.

| POST suffix | Additional body fields | Result |
|---|---|---|
| `/spending` | optional `period`: day/week/month | Observed and qualified spending, separated currencies |
| `/cashflow` | optional `period`: day/week/month | Income and actual cash movement, separated semantics |
| `/balances` | none | Current observations and qualifications; internal collection windows omitted |
| `/trends` | previous_start, previous_end_exclusive, optional mode | Freshly collected current/previous windows and qualified comparisons |
| `/readiness` | metric_id | Current readiness, reasons and policy revision; never a numeric value |
| `/evidence/page` | optional cursor, limit 1–25 | Bounded current local records and opaque references |
| `/evidence/resolve` | owner reference | Current source record if still authorized and revision-compatible |

Evaluation time is server UTC. Date-only source/reporting dates stay date-only;
the caller cannot supply evaluation time, freshness policy, trusted calendar,
readiness or completeness claims. Optional server-owned `analytics_profile` wiring
must be an actual `MetricProfile`; absent rules retain the producers' unavailable
or qualified results. There is no invented freshness default. This checkpoint does
not add policy administration or pretend an explicit policy is configured.

## Recipient route

`/api/v1/analytics/recipient` uses the current ADR-021/022 recipient selection and
its own resolver. It never resolves an Owner source scope or impersonates an Owner.
`/summary`, `/evidence/page` and `/evidence/resolve` accept the explicit business
and selected projection IDs. They expose only the existing eight-field
BusinessProjection, totals/counts grouped by permitted business/currency/date/
merchant, opaque evidence and scope/data revisions. They do not expose original
amounts, private remainders, account/source IDs, categories or balances.
Unproven overlap withholds totals; selected grants are not complete bank history.

## Precision, errors and lifecycle

All Money minor units and rational/median/ratio numerators and denominators are
decimal strings, including values above JavaScript's exact Number range. Currency
and exponent accompany amounts; no automatic FX or combined-currency total is
introduced. Counts and bounded pagination remain integers. Frontends render the
authoritative backend results and must preserve `null`, qualification and errors;
an unavailable result must not become zero.

Scope keys and evidence/data/authority revisions are opaque consistency markers,
not bearer capabilities. Every resolver recollects current authority and source
proof; a stale scope, changed source or revoked grant cannot be authorized by an
old reference. Existing sanitized ErrorEnvelope responses distinguish missing
access (404), conflicting current revisions (409), invalid input (422) and
unavailable processing (503). No financial payloads are logged as diagnostics.

Existing account/history/detail/designation/classification/allocation/privacy
routes remain their established interfaces. Durable recurring, planning and
insight mutation transport must preserve the underlying expected revision,
request ID, explicit confirmation and evidence revision; a read cannot silently
perform these writes. Those remaining transport surfaces and the ADR-027 staff
reader must be verified before claiming complete P2-15 delivery.

The actual missing staff authority/agreement/delegation interface and required
TAA evidence are tracked in the [task report](../implementation/phase-02/reports/P2-15_REPORT.md).
Tenant Administrator metadata privilege alone does not activate that future
reader, widen the Owner path or expose the recipient's underlying source.
