# CLASSIC Today — preliminary P2-16 handoff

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
