# Analytics browser API — P2-15

Implementer-verified source0c3dbc0; task closure and actual evidence are recorded in
the [P2-15 report](../implementation/phase-02/reports/P2-15_REPORT.md). The generated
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
| `/evidence/metric` | source_revision, 1–25 unique transaction_ids | Current records from the identical bounded canonical contribution window; changed source revision conflicts |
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

P2-18 metric drill-down replays the same canonical contribution collector as the
cashflow/spending producer, compares the requested `source_revision`, and restricts
records to that current window before returning current Owner-authorized records.
It does not equate a generic history-page digest or time-dependent report revision
with a contribution revision. The response carries the source/authority/scope proof
and bounded-window qualification. Source facts are explanatory evidence; a source
amount is not an economic contribution total when allocations/refunds/relationships
change its report contribution. A 409 requires a refreshed report and explicit
selection; old record IDs never authorize a read.

Existing account/history/detail/designation/classification/allocation/privacy
routes remain their established interfaces. The Owner analytics lifecycle API
adds the following explicit POST operations. Every mutation requires top-level
`confirmed: true`; protected reviews also pass the existing decision's expected
revision, request ID and current evidence revision. A read never substitutes for
an explicit review, settlement or durable refresh.

| Prefix | Operations |
|---|---|
| `/plans` | `/prepare` current proof without writing, `/read`, `/write`, `/calendar`, `/history` |
| `/plans/list` | Current Owner saved plans for selected workspace/accounts/currency; bounded to the existing25 plans, no write/refresh |
| `/occurrences` | `/read`, `/write`, `/settle` with source revision when matched |
| `/liquidity` | Current qualified primary/conditional estimate for the explicit plan ID |
| `/recurring` | `/page`, `/read`, `/refresh`, `/review`, `/history` |
| `/insights` | `/page`, `/read`, `/refresh`, `/dismiss`, `/feedback`, `/history` |

Lists and revision histories are bounded to25. History exposes revision/state/
reason/timestamps only, with the existing current-authorized/incompatible/captured
coverage. It does not dump historical financial bodies. Captured numeric insight
content is withheld as `null` until its real producer is refreshed; incompatible
recurring evidence remains a typed minimal refresh requirement. An explicit
server-owned `analytics_calendar` is needed for calendar display and planning
insights. It must cover exactly the selected workspace. Liquidity with missing
calendar/policy remains qualified unavailable. Insight thresholds similarly come
only from a trusted `analytics_insight_policy`, never from HTTP input. This source
adds transport seams, not a configured operational policy or numeric default.

## Separate Sandbox staff authority

The maintainer authorized only the necessary P2-38/P2-31/P2-41 prerequisites for
the ADR-027 reader. Their full enrollment, approval, invitation, membership/role
management and UI steps remain open. `/api/v1/staff-analysis` provides:

| Method/path | Boundary |
|---|---|
| GET `/document` | Tenant-specific explicit human-review document/version/digest |
| GET `/authority` | Own recorded agreement/source-right state and current CAS revisions; no customer selector |
| POST `/agreement` | Customer-owned accept/refuse/withdraw; no admin acceptance or legacy backfill |
| POST `/source-rights` | Separate explicit Mock/synthetic human-review permission |
| POST `/delegations` | Administrator grants/revokes a bounded existing member's specialist profile |
| POST `/accounts/query` | Current eligible account list/detail/search/count |
| POST `/transactions/query` | Current eligible transaction list/detail/search/count |
| GET `/audit` | Bounded minimized own-customer/own-actor audit transparency |

All reads use a separate minimized database read port. Owner RLS and the
eight-field recipient envelope remain intact; no identity substitution,
BYPASSRLS or broad financial-table grant is introduced. Tenant Administrator
needs no extra analyst self-grant and covers all eligible tenant customers.
Eligibility still intersects current active tenant/member/role generations,
customer-owned agreement, source rights, financial-processing consent, fields,
period and purpose. An account reviewer gains no transaction permission;
transaction analysts stay within delegated customer/accounts/fields/period.
Statistics-only profiles are denied identified reads. A protected statistics
producer/UI remains P2-34 scope; this interface does not label results anonymous.

Agreement resources/fields/dates and later-source coverage are explicit. Current
namespace, membership, consent, source and delegation generations prevent an old
agreement/grant from reviving after revoke/reactivation. New later sources require
both actual agreement coverage and separately valid source rights. Only verified
Mock/synthetic source semantics are supported here. Switched/merged account
families and reconciled transaction source decisions are conservatively excluded;
there is no assertion of Quiltt/Plaid/FinGoal human-review entitlement. Account
balance fields use actual current observations within the explicit UTC date
window; missing/unqualified observations are `null`, with no historical fallback.
Search cannot probe a merchant/label field absent from the effective selection.
Pagination/counts share the same current visibility; unrequested fields are absent.

Allowed read audit records are attributable to each contributing customer,
without monetary values, merchant bodies, tokens or provider credentials.
Rejected financial operations try one fresh current browser transaction after
rollback for a fixed minimized denied outcome. A failed/revoked session cannot
gain access merely to write audit; existing sanitized HTTP telemetry remains,
and an audit-storage failure does not turn denial into success or expose a body.

New state participates in scoped privacy export/erasure and bounded demo reset.
Every protected restore runs private operator-only `staff_restore_quarantine()`
inside `replay_authority` before application/worker exposure, including a matching
privacy head. Restored agreements become technical `quarantined` state, not a
fabricated customer withdrawal; original `recorded_at` remains the customer
decision timestamp. Source rights/delegations are disabled and request receipts
cleared. Fresh customer decisions/rights and admin delegation are required.
Arbitrary operator restoration directly into a serving database is unsupported;
the database alone cannot detect a bypass of the protected recovery procedure.

Actual required TAA and source-bound results remain tracked in the
[task report](../implementation/phase-02/reports/P2-15_REPORT.md).


## P2-17 compatible dashboard consumers

Business/Unified read the existing Owner balances/cashflow DTOs and render the
canonical nested `income.groups[].spending` directly. They do not repeat the
standalone spending calculation or fabricate its envelope/revision. They reuse
server authorization, with explicit source workspace IDs, period, basis and
currency. A Business source-account report does not silently include allocations
from private sources. Unified balances stay grouped by financial context/currency;
no combined spendable-cash or profit claim is introduced. Legal ownership comes
from account facts, independently of workspace type and economic attribution.
The balance inventory can be truncated at25 while flow reports cover up to100
selected authorized accounts; truncation is displayed and is not a permission list.
Explicit account filters and source workspace boundaries still apply.

The business-share list uses only the distinct recipient summary API, selecting
up to25 currently visible grant IDs. Backend verified deduplication, positive
expense totals and per-date/merchant groups are rendered exactly. The visible
selection is partial, never whole-business cash/profit/category information.
Unproven overlap withholds totals; current denial invalidates both summary and
pending list reads so a late list response cannot restore withdrawn facts.
Owner history windows retain their bounded authorized headers and continuation.
Current-version date/status/currency exclude irrelevant detail hydration only;
fresh record eligibility and source authority are still checked. Window digests
are versioned; missing current-version metadata fails closed. No API, generated
schema, grant, financial calculation, timeout or migration is changed.

## P2-19 Owner relationship review transport

Five additive POST routes under `/api/v1/analytics/owner/relationships` expose
`page`, `read`, `prepare`, `propose`, `review` through closed generated DTOs.
They reuse current BFF/session generation, tenant, CSRF and Owner authority,
checking both endpoints against selected accounts, dates, currency and pending
policy. Raw economic snapshots stay internal. Lists are bounded25-header
windows with preserved cursors; filtered empty does not establish full coverage.
Only explicit review changes a protected decision; heuristics do not auto-confirm.
Existing CAS, exact refund capacity, idempotency and source-correction rules bind.
The UI reuses existing recurring and occurrence writers without new grants,
retention, migrations or financial calculations. See
[Review presentation](REVIEW_PRESENTATION.md) and its source-bound task report.
