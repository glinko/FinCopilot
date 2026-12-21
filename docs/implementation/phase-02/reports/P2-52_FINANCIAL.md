# P2-52 · Financial and presentation review

Independent source inspection on 2026-12-21 against
`d3504a0f758f5b5528fd95b69c12e5dc68f157cc`. This assessment covers
DOC-02, DOC-03, MOD-04 and the financial slice of PRIV-01 and PHASE-01.
No new runtime, external or load test was run for this review. Results
below refer to the [P2-24 integrated run](P2-24_REPORT.md#synthetic-integration-follow-up)
on ff0aeb5d and unchanged runtime sources. Recheck any later code differences.
This is evidence for the phase reviewer, without phase acceptance.

## Financial contracts and evidence

| Area | What the source and tests establish | Boundary |
|---|---|---|
| P2-01–09, observed facts | The [metric catalogue](../../../architecture/FINANCIAL_METRIC_CATALOG.md) separates income from movement. [Actual ledger assertions](../../../../tests/backend/integration/test_income_cashflow.py#L139) give USD 11,800 income, 10,650 economic surplus and 13,300 net movement. [Spending](../../../../tests/backend/integration/test_spending_analytics.py#L82) checks the alternate purpose axis, negative net refunds, mixed allocations, currencies and preservation of manual decisions. | Keep exact minor units, currency, observation time, pending state and coverage. A source movement alone cannot establish a business expense. |
| P2-10–14, planning | [ADR-024](../../../decisions/ADR-024-phase-02-04-planning-boundary.md) places conservative Safe to Spend in Phase 2. [Liquidity](../../../../apps/api/src/fincopilot_api/liquidity.py#L38) rechecks Owner and narrows the plan to its workspace, accounts and currency. [Tests](../../../../tests/backend/integration/test_liquidity.py#L81) assert 74,200 USD cents, unknown versus zero, conditional income, reporting clock, foreign contexts, ownership and revocation races. | Keep the primary estimate separate from conditional income. Business operating cash stays separate. Insufficient policy or evidence can withhold the estimate. |
| P2-15–20, delivery | [API contract](../../../architecture/ANALYTICS_API.md) binds reads to a tenant session, generation, CSRF and explicit scoped query. [Metric evidence](../../../../apps/api/src/fincopilot_api/analytics_routes.py#L250) checks source revision. [Lifecycle HTTP tests](../../../../tests/backend/integration/test_analytics_lifecycle_http.py#L95) exercise planning concurrency, unavailable liquidity, explicit refresh and minimized recipient paging with immediate revocation. | The generated client check is compatibility evidence for this contract. It does not grant public API access to an independent tenant frontend. Recheck access before returning details or aggregates. |
| P2-21–22, privacy | [Scoped erasure](../../../../tests/backend/integration/test_phase2_privacy_lifecycle.py#L279) removes selected planning, insights and job state, checks retained scope and preserves presentation preferences. The same suite covers paged mixed export and later source growth. [P2-22](P2-22_REPORT.md) records suppression and restore safeguards. P2-24 passed dedicated clean, recovery and privacy restore runs through p229_0070. | A scoped financial erase differs from identity deletion. Restore requires revocation replay before exposure. Separate administration records and externally confirmed erasure require their own evidence. |

## MOD-04 and residual risks

The [browser matrix](../../../../apps/web/tests/demo-matrix.mjs#L400)
covers Today, Understand, Review and Future in Modern and Classic across
36 Owner selections. The [accessibility driver](../../../../apps/web/tests/financial-accessibility.mjs)
compares the chart and table drill-downs with the first page of contributing
source records in one nonempty USD period per selection. This does not
establish every period, currency or later page.

* [Future in the browser](../../../../apps/web/tests/demo-matrix.mjs#L275)
  checks entry, empty planning state and the Unified workspace choices and
  disclosure. [Component tests](../../../../apps/web/tests/future-planning-view.test.tsx#L76)
  separately cover populated estimates, denial and stale responses. Do not
  describe these as 36 end-to-end saved-plan editing journeys. A useful
  additional check would save and reopen one plan across a mode switch and
  verify loss of access while its figures are visible.
* [P2-24](P2-24_REPORT.md#step-disposition) records one Unified cash flow
  502 with a subsequent full pass at unchanged proxy limits. Cause remains
  unknown. Its database rerun took 2,430.30 seconds, beyond the standard
  2,400-second process budget. The passing functional evidence does not
  certify repeatable timing on the shared VM. Keep [P2-23](P2-23_REPORT.md)
  capacity work deferred.
* UI checks cover the reviewed synthetic paths. Native zoom and Orca speech
  generation do not establish manual assistive technology conformance.
  Hosted coverage and fallback remain with [P2-30](P2-30_REPORT.md).

## DOC-03 · Downstream handoff

1. Phase 3 reconciliation should pin each candidate to a source revision,
   allocation, purpose, tax year and scoped evidence. Recheck consent,
   role and recipient grants on read and write. Reopen affected decisions
   after corrections, preserve manual confirmations and prohibit automatic
   deductibility. Use [expense review constraints](../../../architecture/FUTURE_FINANCIAL_CONTRACTS.md)
   as planning input only. Maintain separate MAIL-01, HH-01 and OPS-UI-01
   early obligations and manual operations enrollment pending that work.
2. Phase 4 planning requires PLAN-04-001. Consume qualified, dated
   [liquidity](../../../architecture/BASELINE_LIQUIDITY.md),
   [planning inputs](../../../architecture/PLANNING_INPUTS.md) and
   [recurring evidence](../../../architecture/RECURRING_SERIES.md).
   Version forecast assumptions and scenario outputs separately. Never
   overwrite observed history, confirmed commitments or primary liquidity.
   Extend privacy, invalidation, export, erasure and recovery to new
   derivatives before exposure. Advanced forecasts and the Digital Twin
   remain future work.
3. Keep AI in Phase 5, production mail in Phase 7 and advanced restrictions
   and preferences in Phase 8. No next-phase pack or authorization follows
   from this review.
