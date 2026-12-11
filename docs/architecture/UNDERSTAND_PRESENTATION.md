# Understand — P2-18

The authenticated `/understand` route shares the same tenant/workspace and
presentation tree in CLASSIC and MODERN. Reports, comparisons and stored history
are separate tasks/tabs: opening a page does not fan out every expensive read.
Metadata selects explicit current Owner workspace IDs; it never grants source
access. Business and Unified retain context labels and separate currencies.
Restricted recipients follow the existing business-share interface and its exact
eight-field projection; no Owner report is requested on their behalf.

One canonical cashflow response supplies its embedded spending, income and cash
movement. Exact tables and accessible bars use the identical DTO. Bar proportions
are display geometry only; all authoritative monetary amounts, counts, qualified
totals and comparisons come from the server. Missing, partial and unknown do not
become zero. Gross composition and signed net/refunds remain labeled separately.

Metric detail posts selected contribution IDs with the current report's
`source_revision` to `/api/v1/analytics/owner/evidence/metric`. At most25 records are
resolved per page under current source/authority proof. Scope, authority, revision
and returned IDs are checked before display. Source bank facts remain separate
from interpretation; raw source amounts are never summed into a second total.
Generic history-page hashes and time-dependent report hashes are not substitutes
for this proof. A denied/changed evidence read clears the parent report; retry
cannot revive its previous response while new verification is pending.

Comparisons use the existing server trend producer with explicit equivalent
periods. Zero prior period leaves relative change undefined; partial/new coverage
does not establish a reliable change.
Metric and category/merchant comparisons link both contributing record sets using
the exact returned previous query and each period's source/scope revision. A
changed evidence response clears the comparison rather than substituting a newly
calculated report under its old heading.
History/search/keyset paging and protected
source/detail readers reuse the established FinancialBrowser/FinancialTransaction.
Recipient charts and tables share the same current minimized summary, including
deduplication, unproven-overlap withholding and revocation lifecycle.

No new table, migration, provider call, financial formula, worker or grant is
introduced. Rollback removes the additive reader/route; source data is unchanged.
Current checks and exact scope limitations belong to the
[task report](../implementation/phase-02/reports/P2-18_REPORT.md).
