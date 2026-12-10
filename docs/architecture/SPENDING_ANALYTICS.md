# Qualified spending analytics — P2-07

P2-15 now provides the [browser API and typed delivery contract](ANALYTICS_API.md)
for these established internal services. The producer scope below remains
transport-independent; no numeric policy default or new provider entitlement is implied.

Internal `fincopilot_api.spending_analytics.owner` composes actual current P206
contributions and P213 history/metric prerequisites in the SAME verified tenant
transaction and exact current Owner selection. No HTTP/UI/provider/cache or new
access capability is added. The pure module consumes recognized meaning; it
never duplicates bank interpretation or treats a category as economic proof.

## Exact amounts and breakdowns

Gross spending is the magnitude of confirmed negative expense parts; refunds
are supported positive refund parts in their own period; net is gross minus
refunds and may be negative. Financing, settlements and income are excluded.
Unsupported/unmatched portions stay visible as directional unresolved activity.
Pending is separate; removed and canonical superseded sources never contribute.
Currency/exponent groups never combine or perform FX. Aggregate Money overflow
fails; no float, clipping or silent rounding. Typical gross purchase amount is
an exact reduced minor-unit rational median with denominator1or2, not rounded.

Independent category/subcategory, merchant, day/week/month, source-workspace and
purpose breakdowns reconcile on the applicable axis. Unknown category/merchant
and unconfirmed purpose have explicit buckets. Boundaries clip buckets to the
selected half-open period. Canonical source IDs count once even under repeated
identical input; conflicting repeated content fails. Allocation counts use actual
source+ordinal, not a fictitious transaction per split. No original-purchase
category is inherited into refund reporting.

`account_activity` uses selected source facts once and never adds purpose totals
on top. `economic_purpose` projects actual CURRENT finalized confirmed allocations;
filters may select personal/business/unknown and currently selected Owner target
workspaces. Financial attribution grants no access to a target or the rest of a
personal account. Stale/nonfinalized allocation amounts are not applied to a new
source. The shared purpose_current predicate also requires actual allocation
purposes to agree with the protected current personal/business/mixed decision.
Legacy-writer contradictions remain unassigned unresolved money, never silently
choose a business portion. Business targets in the currently selected Owner
workspaces must actually be business workspaces; the collector qualifies a
contradictory target for review without fetching hidden target metadata or
rewriting stored decisions. Mixed recognized+unresolved economic slices cannot be proportionally
assigned to business/personal amounts without evidence: actual selected allocation
amounts remain unresolved, preserving their exact money. A fully supported single
economic kind can use actual allocations without proration.

## Observation versus completeness

Output separates qualified observed subtotals from complete selected-period totals,
with warnings/missing prerequisites and identical source IDs for totals/counts.
No caller completeness flag, inferred age, local latest transaction, recent empty
query or unit fixture can establish trusted bank history. Root binds typed current
P206 results to the same bounded current P213 source window; exact posted count,
currency, period, no unresolved interpretation and no source/account truncation
are required in addition to actual history generation/coverage/freshness.

A server-supplied explicit versioned MetricProfile must configure gross/refunds/net
history rules. Existing history proof/clock origins remain authoritative; no new
operational age default. All three applicable readiness groups and the same
profile must permit comparison before complete totals are exposed. Missing, stale,
partial, unknown, inconsistent or purpose-unresolved inputs withhold completeness.
Recognized observed amounts may remain useful and visibly qualified.

An empty unproven window yields no fabricated spending zero. Actual current
complete empty evidence may yield zero for its specifically selected currency.
Unrelated readiness cannot invent a foreign-currency group beside observed
records; query that empty currency explicitly. Typed pure inputs/readiness are not
bearer capabilities; server wrappers must always recollect current authority.

## Restricted recipient

`recipient(context, RecipientSelection)` reuses P202 recipient_summary and its
current ADR-021 eight-field grants, exact permitted amount/date/merchant/business/
currency groups and same grant IDs/counts. No Owner collector, original amount,
account, source, category, balance or hidden personal remainder is introduced.
Repeated verified contribution counts once, uncertain overlap withholds affected
totals, revocation rechecks immediately. A saved selection/report/revision cannot
revive a revoked grant. Recipient totals are selected grants, never bank-period
completeness or inferred transaction ownership.

No new persistent derivative or migration beyond the shared additive0037. Existing
privacy controls remain; shared API/UI/cache/comparison consumers must preserve
these qualifications. Actual checks/limitations are in the [P2-07 report](../implementation/phase-02/reports/P2-07_REPORT.md).
