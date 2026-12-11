# CLASSIC Today — P2-16

## Current P2-15 integration

The integrated Today consumes generated Owner analytics DTOs. Reporting uses
explicit date-only bounds, currency, account activity/economic-purpose basis and
optional account selection. Default dates cover the current UTC month through
today (exclusive end tomorrow); these dates are a reporting selection, not a
trusted financial calendar. Apply changes explicitly. No client financial sums,
currency conversion, readiness policy or liquidity calculation is introduced.

Current/available cash, liabilities, net position, spending, income and cash
movement stay distinct. Complete values and observed subsets retain their server
qualification; null never becomes zero. Source evaluation time is not freshness.
Canonical account/history links and current usage/setup forms are reused.
The five analytics reads run sequentially under the existing overall12second
deadline. Each holds the same browser-session authority lock; concurrent fan-out
would reserve small-pool connections for lock waiters and obstruct metadata
verification. Denial or abort stops the sequence. No SQL deadline or pool capacity
is increased, and no financial decision/write is retried.

Verification now reserves a complete session/tenant/workspace/presentation
metadata workflow in that same tab queue. It waits for the already running
financial response body, then prevents another financial job from starting
between its metadata steps. The original four-second verification network bound
starts after admission; admission itself is bounded at fifteen seconds. This is
local backpressure handling, not cached authorization or a longer SQL deadline.
After four seconds without completed verification, the financial tree becomes
invisible, inert and hidden from assistive technology while retaining its DOM,
layout, selected intent and drafts. Only actual server verification permits it
to reappear. Real denial, identity change or verification failure still clears
authority and sensitive state. All server session/source locks remain unchanged.
The only priority metadata POST is explicit tenant selection; it is never
retried. Financial requests keep their original absolute deadlines.

The bounded current-Owner `/plans/list` reuses `planning_plan_read` for each own
same-tenant plan and intersects selected accounts/currency before delivery.
PUBLIC/worker execution and raw table access remain denied. A revoked source
conservatively denies the list; it cannot disclose a captured plan body. Selecting
an existing plan requests actual liquidity. Primary excludes all future income;
the separate opt-in conditional scenario exposes dated assumptions. Missing
policy/calendar/available cash/planning proof withholds estimates with reasons.

Saved insights expose current/captured state and observation period; numeric
captured content remains withheld. Reading never refreshes or accepts decisions.
Review workflow remains P2-19. No new family grant or planning semantics.

Tenant/CSRF proof, no-store, timeout/abort and request epochs protect reads. Changed
context removes prior results; healthy focus/session refresh retains DOM, scroll,
open controls and filter drafts. Failure removes analytics figures; access denial
also removes the source snapshot. Conflicts/unavailability remain retryable.
Liquidity cards are bound to the current authority/source/plan revisions and the
selected conditional scenario. If a refreshed plan disappears or its proof changes,
the old estimate is withheld until a matching current response arrives; a late
aborted response cannot restore it. An unchanged refresh retains the current DOM.
The shared PresentationView retains the same DTO object, canonical URL, authority,
selection and data revisions for P2-27. No financial browser storage or new mode.

`p216_merge1` joins sealed p215_0042 and p226_pref1 without DDL or predecessor
changes. `p216_0043` adds only the plan-list function; no rows are rewritten.
Use protected upgrade/restore to the single head. Application rollback keeps the
compatible schema; do not downgrade sealed parents or drop financial history.
Clean/legacy upgrade, protected restore and the union of strict regressions must
pass. Current evidence and completion are recorded in the report and manifest.
CLASSIC is this task's consumer; MODERN activation/full phase parity remain
P2-27/P2-50. Deployment and independent Phase2 acceptance are separate.

## Historical preliminary handoff

The remainder records the original pre-P2-15 boundary and continuation checklist;
it does not override the integrated behavior above or current task evidence.

Implemented scope and evidence: [P2-16 report](../implementation/phase-02/reports/P2-16_REPORT.md).
This is an existing-DTO presentation boundary, not a new financial or P2-15 API.

## Current behavior

`DemoPanel` reuses its existing authenticated accounts, transactions and cash-summary
requests. `todayContext` selects only a currently authorized single Personal or
Household Owner workspace. Business and Unified retain their existing preview.
The application shell, tenant/workspace selector, synthetic controls, canonical
account URLs and exact Money renderer remain shared.

`validateTodayFacts` rejects foreign tenant/workspace envelopes, duplicate IDs,
invalid exact money and inconsistent coverage before any overview records commit.
It does not repair responses, deduplicate financial totals, convert currencies,
classify transactions or calculate available cash. Server authorization and RLS
remain mandatory; browser validation is an additional display safeguard.

`TodayOverview` renders separate ownership/currency current-balance observations,
bounded account and transaction previews, explicit loading/error/empty states,
partial coverage and unknown amounts/times. Its preview is limited to the first
server page (20 records), with six account and five transaction rows displayed.
Those rows are not full-history totals or inferred income/spending. Known zero is
shown only when supplied as a known server value. A recorded current balance is
never presented as spendable money; credit and debt are excluded from cash by the
existing server summary, not a new client calculation.

Legacy cash-summary DTOs do not establish current financial readiness. All such
cards say **Freshness unverified**, even if an observation has a timestamp. No
local freshness SLA is invented. Safe to Spend and analytics remain unavailable.
Household selection creates no family sharing, invitation or permission.

Requests retain existing session/tenant headers, abort timeout and current-context
guards. Selected IDs and mode determine load identity; a refreshed equivalent
scope object must not reset the DOM, trigger more financial requests or scroll to
the top. Changed context hides prior facts immediately; late old replies cannot
commit. No financial data is persisted in browser storage.

## Integration with the actual P2-15 delivery

1. Inspect the published OpenAPI/client and producer evidence after integration;
   do not map guessed fields or reuse this legacy cash DTO as an analytics envelope.
2. Bind actual coverage, freshness, selected account eligibility, liquidity and
   insights to the shared P2-26 presentation contract. Preserve canonical IDs,
   revisions, tenant/source/consent proof, exact Money and defined unavailable states.
3. Implement the remaining account-selection/designation workflow with the real
   supported API and producer restrictions. Reuse existing account setup; financial
   membership and display preferences must never grant source access.
4. Cover explicit stale/denied/conflict/not-ready states and retry behavior using
   actual producer contracts. Remove neither uncertainty nor source evidence.
5. Run source-bound real integration/financial/security and accessible browser
   acceptance for every mandatory P2-16 matrix criterion. Preview fixtures prove
   display behavior only. Record outstanding MODERN parity under P2-27.

P2-16 remains `in_progress` until those obligations are actually satisfied.
No migration, backend route, generated client or dependency changes belong to
this preliminary delivery. Source rollback restores the previous UI without
touching financial data or P2-26's applied preference migration. Review deployment,
phase acceptance and P2-27 activation remain separate operations.
