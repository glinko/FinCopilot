# Baseline liquidity — P2-12

P2-15 now provides the [browser API and typed delivery contract](ANALYTICS_API.md)
for these established internal services. The producer scope below remains
transport-independent; no numeric policy default or new provider entitlement is implied.

Internal `liquidity.owner` reuses current Owner/source/consent, actual P2-11 plans
and actual P2-08 balance observations. It has no HTTP request, public endpoint,
worker, cache or stored estimate. P2-15/19 own transport and user interface.

P2-20's [Future consumer](FUTURE_PRESENTATION.md) now exposes these existing server
results and explicit plan inputs in both presentations. Current policy/calendar
configuration is still required; this UI does not manufacture missing readiness.

One explicit Personal/Household/Business workspace, one currency and at most25
selected cash accounts; no Unified personal/business spendable figure. Account
ownership must be known and compatible (individual/joint for Personal/Household,
business for Business). Usage metadata or Owner access does not prove ownership.
Business output is estimated unallocated operating cash, never distributable profit.

Only the synthetic Mock contract currently proves unrestricted available cash and
reflected-hold semantics. Both canonical and actual selected balance source must
be Mock/synthetic. A real provider's numeric available field/timestamp alone cannot
attest restrictions/overdraft/hold semantics. Such sources withhold until a reviewed
source contract exists; this is not a live banking support claim or LIQ-ADAPT-01.
Mock available is already net of reflected holds: never subtract pending amounts
again. A matched payment alone still cannot prove cash reflection. Such plans and
owner-only `already_excluded` reserve assertions remain not_ready with reasons.

The planning metric’s own MetricProfile row (`safe_to_spend_estimate` or
`business_unallocated_cash`) must explicitly configure its origin/age; no global freshness duration or reuse of another metric’s age is introduced.
Raw current balance evidence is reused through P2-08 internal metric_windows;
P2-13 accepts the actual typed planning report, never a caller ready flag. A trusted ReportingCalendar
must bind the workspace and reporting date. Known available0 is computed0; null,
current-only, missing/old balances or unconfirmed critical coverage return primary
null with machine-readable missing requirements. Partial historical transaction
coverage does not alone invalidate an explicitly confirmed near-term plan.

The pure exact-Money path starts from actual available cash, protects the prepared
minimum plus non-overlapping incremental reserve and evaluates the initial point
and every event boundary. Required outflows use maximum amount and earliest date;
overdue outflows occur now. Primary excludes every future inflow. Optional separate
conditional path uses minimum confirmed income at its latest date, outflows before
same-day income. No later inflow erases an earlier shortfall. Dates after the
half-open1..30day horizon are excluded. Daily allowance floors in minor units.
Reserve shortfall and nominal negative-cash shortfall are distinct; neither is an
assertion that an overdraft will occur. Currency overflow fails closed.

Output carries both paths, scope, dates, reserve, commitments, observation IDs,
actual observation timestamps, inherited balance warnings, explicit excluded account IDs/reasons, planning,
balance and authority revisions and evaluation time. The collector repeats current
plan/balance reads and live authorization before delivery. No durable data/migration,
retention, provider or permission change is made by P2-12. Every consuming insight
must refresh this producer under current rights and its trusted clock/profile.

Phase4 reuses the baseline and adds separately approved predictive scenarios.
