# P2-51 — Story evidence ledger

[Canonical criterion text and owners](../USER_STORY_TASK_MAP.json) ·
[Acceptance matrix](../TEST_ACCEPTANCE_MATRIX.md) ·
[Access decision](../../../decisions/ADR-027-tenant-staff-analysis-access.md)

This is a traceability index, not a new acceptance decision. Each AC row
narrows the claim to the tested slice in the linked producer reports. A
report records evidence on its own revision. Use the [integration report](P2-51_REPORT.md)
for current revision, replay status, failures and cleanup. A listed fixture or
an earlier green test does not establish that the integrated run passed.

- **I** identifies interface evidence such as a component, synthetically
  exercised contract, or restricted database test. It makes no end-to-end claim.
- **B** identifies the part covered by a recorded owned browser scenario.
  Interface checks supplement it. Synthetic users, capture and owned issuers
  stay at L0/L1. No real customer, hosted provider or delivery result follows.
- **P** identifies an earlier provider experiment limited to the stated route.
  P2-25 is still open for direct Plaid. MX and Finicity remain P2-28–30.
- **Later** notes a boundary or unverified part. Real email, phone and social
  claims TR-04/05/06/07/21 require L2. TR-24 requires L3. Neither level was
  verified or waived. P2-24 owns broader financial integration and P2-52
  owns independent phase review.

## End users

| Criterion | Evidence and limit | Producer reports |
| --- | --- | --- |
| USR-01-AC1 | B · Published organization entry and unavailable slugs in public-brand.mjs. | [P2-40](P2-40_REPORT.md), [P2-49](P2-49_REPORT.md) |
| USR-01-AC2 | B · Branded continuation, issuer handoff and stale callback rejection. Hosted social handoff is later. | [P2-40](P2-40_REPORT.md), [P2-49](P2-49_REPORT.md) |
| USR-01-AC3 | B · Membership inventory unchanged. Public responses omit private account and user data. | [P2-40](P2-40_REPORT.md), [P2-49](P2-49_REPORT.md) |
| USR-02-AC1 | B · Configured choices, capture and expiry via identity-capture, identity-action-expiry and phone-lifecycle. Real delivery later. | [P2-42](P2-42_REPORT.md), [P2-43](P2-43_REPORT.md), [P2-44](P2-44_REPORT.md), [P2-45](P2-45_REPORT.md), [P2-46](P2-46_REPORT.md), [P2-47](P2-47_REPORT.md), [P2-39](P2-39_REPORT.md) |
| USR-02-AC2 | B · Broker linking requires active confirmation. Subject continuity and duplicate email refusal use owned fixtures. Provider apps later. | [P2-42](P2-42_REPORT.md), [P2-43](P2-43_REPORT.md), [P2-44](P2-44_REPORT.md), [P2-45](P2-45_REPORT.md), [P2-46](P2-46_REPORT.md), [P2-47](P2-47_REPORT.md), [P2-39](P2-39_REPORT.md) |
| USR-02-AC3 | B · Captured recovery, contact changes, session loss and last-method checks. Internal issuer only. | [P2-42](P2-42_REPORT.md), [P2-43](P2-43_REPORT.md), [P2-44](P2-44_REPORT.md), [P2-45](P2-45_REPORT.md), [P2-46](P2-46_REPORT.md), [P2-47](P2-47_REPORT.md), [P2-39](P2-39_REPORT.md) |
| USR-03-AC1 | B · Customer enrollment shows actual administrator and delegated access, including accounts and transactions. | [P2-38](P2-38_REPORT.md), [P2-41](P2-41_REPORT.md), [P2-22](P2-22_REPORT.md) |
| USR-03-AC2 | I · Customer agreement binds actor, tenant and version. No admin proxy acceptance in test_staff_analysis.py. | [P2-38](P2-38_REPORT.md), [P2-41](P2-41_REPORT.md), [P2-22](P2-22_REPORT.md) |
| USR-03-AC3 | B · Decline and withdraw through data-and-access.mjs. Separate banking rights. No marketing activation proof. | [P2-38](P2-38_REPORT.md), [P2-41](P2-41_REPORT.md), [P2-22](P2-22_REPORT.md) |
| USR-04-AC1 | B · Owner and household or business selection rechecks authority in tenant-identity.mjs. | [P2-41](P2-41_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md) |
| USR-04-AC2 | I · Onboarding resume and workspace retry boundaries. No claim of idempotence for arbitrary new requests. | [P2-41](P2-41_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md) |
| USR-04-AC3 | I · Workspace choices do not rewrite ownership or source permissions. No automatic ownership from goals. | [P2-41](P2-41_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md) |
| USR-05-AC1 | P · Managed Quiltt test connection uses the provider form. Other bank availability is unverified. | [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-05-AC2 | P · Restricted server-side read and import from the mediated synthetic connection only. | [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-05-AC3 | P · Same-source replay produced zero new records. Cancellation and error paths have interface coverage. No money movement. | [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-06-AC1 | I · Source scope and account selection in account-setup and connection controls. Provider-specific limits require separate evidence. | [P2-16](P2-16_REPORT.md), [P2-15](P2-15_REPORT.md), [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md) |
| USR-06-AC2 | I · Explicit designation stays separate from bank facts, ownership and transaction classifications. | [P2-16](P2-16_REPORT.md), [P2-15](P2-15_REPORT.md), [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md) |
| USR-06-AC3 | I · Foreign workspace denial. P · Same-source replay only, no cross-aggregator deduplication claim. | [P2-16](P2-16_REPORT.md), [P2-15](P2-15_REPORT.md), [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md) |
| USR-07-AC1 | B · Unknown balances and exact money in tenant-identity.mjs. Freshness and errors have interface coverage. | [P2-15](P2-15_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-21](P2-21_REPORT.md), [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md) |
| USR-07-AC2 | I · Incomplete history and enrichment are qualified independently of source facts. | [P2-15](P2-15_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-21](P2-21_REPORT.md), [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md) |
| USR-07-AC3 | P · Idempotent second read through Quiltt. I · Local history availability is subject to continuing consent. | [P2-15](P2-15_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-21](P2-21_REPORT.md), [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md) |
| USR-08-AC1 | I · Today and context dashboards keep date, scope, currency, liability and balance measures separate. | [P2-16](P2-16_REPORT.md), [P2-12](P2-12_REPORT.md), [P2-18](P2-18_REPORT.md) |
| USR-08-AC2 | I · Freshness and qualification accompany measures. Liquidity output is bounded by evidence. | [P2-16](P2-16_REPORT.md), [P2-12](P2-12_REPORT.md), [P2-18](P2-18_REPORT.md) |
| USR-08-AC3 | B · Contributor and comparison queries use common engine values. Not every widget is a drill-down. | [P2-16](P2-16_REPORT.md), [P2-12](P2-12_REPORT.md), [P2-18](P2-18_REPORT.md) |
| USR-09-AC1 | B · A/B isolation and distinct Owner contexts in tenant-identity.mjs. | [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md), [P2-21](P2-21_REPORT.md) |
| USR-09-AC2 | B · Unified preserves separate business and personal balances, currencies and limitations. | [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md), [P2-21](P2-21_REPORT.md) |
| USR-09-AC3 | B · Scope switches clear stale selections and recheck membership. | [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md), [P2-21](P2-21_REPORT.md) |
| USR-10-AC1 | B · Search and pagination on the server under current authority. | [P2-18](P2-18_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-10-AC2 | I · History differentiates pending, posted, incomplete and empty states. | [P2-18](P2-18_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-10-AC3 | B · Detail and contributor checks use separate currency totals. | [P2-18](P2-18_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-11-AC1 | I · Review and detail distinguish source, enrichment and confirmation. | [P2-18](P2-18_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-11-AC2 | I · Interpretation changes preserve source identity, date and money. | [P2-18](P2-18_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-11-AC3 | B · Direct detail refusal after authority loss. Late-response and stale-state coverage at interface level. | [P2-18](P2-18_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-12-AC1 | I · Confirmed decisions remain distinct from automatic suggestions. | [P2-19](P2-19_REPORT.md), [P2-21](P2-21_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-12-AC2 | I · Revision conflicts reject stale review changes and preserve valid history. | [P2-19](P2-19_REPORT.md), [P2-21](P2-21_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-12-AC3 | I · Invalidation and recomputation under current consent preserve immutable source facts. | [P2-19](P2-19_REPORT.md), [P2-21](P2-21_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-13-AC1 | I · Economic contribution and transfer matching prevent double counting and financing as income. | [P2-18](P2-18_REPORT.md), [P2-19](P2-19_REPORT.md) |
| USR-13-AC2 | I · Refund links and uncertain matches remain distinct. | [P2-18](P2-18_REPORT.md), [P2-19](P2-19_REPORT.md) |
| USR-13-AC3 | I · Owner context and uncertain transfer purpose stay explicit. | [P2-18](P2-18_REPORT.md), [P2-19](P2-19_REPORT.md) |
| USR-14-AC1 | I · Allocation reconciliation and rollback apply in original currency. | [P2-19](P2-19_REPORT.md), [P2-17](P2-17_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-14-AC2 | B · Narrow recipient summary and revocation. Source ownership and other history stay private. | [P2-19](P2-19_REPORT.md), [P2-17](P2-17_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-14-AC3 | I · Business attribution is separate from any tax conclusion. | [P2-19](P2-19_REPORT.md), [P2-17](P2-17_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-15-AC1 | I · Exact contribution and currency engine reuses approved sources and relationships. | [P2-18](P2-18_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md) |
| USR-15-AC2 | I · Explanations show provenance and incomplete evidence limits. | [P2-18](P2-18_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md) |
| USR-15-AC3 | B · Comparison and contributor screens share engine output. No external AI path enabled. | [P2-18](P2-18_REPORT.md), [P2-16](P2-16_REPORT.md), [P2-17](P2-17_REPORT.md) |
| USR-16-AC1 | I · Recurrence suggestions and confirmed commitments are distinct. Unknowns stay qualified. | [P2-19](P2-19_REPORT.md), [P2-20](P2-20_REPORT.md) |
| USR-16-AC2 | I · Versioned planning edits do not mutate banking records. | [P2-19](P2-19_REPORT.md), [P2-20](P2-20_REPORT.md) |
| USR-16-AC3 | I · Planning is informational. No payment execution or external delivery claim. | [P2-19](P2-19_REPORT.md), [P2-20](P2-20_REPORT.md) |
| USR-17-AC1 | B · Supported Classic and Modern controls retain authority. | [P2-26](P2-26_REPORT.md), [P2-27](P2-27_REPORT.md), [P2-50](P2-50_REPORT.md), [P2-16](P2-16_REPORT.md) |
| USR-17-AC2 | B · Same-context transaction parity and persistence. Published presets cannot replace the global choice. | [P2-26](P2-26_REPORT.md), [P2-27](P2-27_REPORT.md), [P2-50](P2-50_REPORT.md), [P2-16](P2-16_REPORT.md) |
| USR-17-AC3 | B · Supported destinations only. Professional is not offered. | [P2-26](P2-26_REPORT.md), [P2-27](P2-27_REPORT.md), [P2-50](P2-50_REPORT.md), [P2-16](P2-16_REPORT.md) |
| USR-18-AC1 | I · Connection controls describe the selected scope. No transferable authorization promised. | [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md), [P2-22](P2-22_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-18-AC2 | I · Local disconnect, external revocation and erasure are distinct. Unconfirmed remote outcomes stay open. | [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md), [P2-22](P2-22_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-18-AC3 | I · Withdrawal gates new processing, retries and restore. External cleanup is provider-specific. | [P2-25](P2-25_REPORT.md), [P2-29 local](P2-29_REPORT.md), [P2-30 hosted limits](P2-30_REPORT.md), [P2-22](P2-22_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-19-AC1 | B · Customer transparency identifies human access and its scope. | [P2-22](P2-22_REPORT.md), [P2-41](P2-41_REPORT.md), [P2-38](P2-38_REPORT.md) |
| USR-19-AC2 | B · Withdrawal and privacy controls distinguish access loss from storage cleanup. | [P2-22](P2-22_REPORT.md), [P2-41](P2-41_REPORT.md), [P2-38](P2-38_REPORT.md) |
| USR-19-AC3 | I · Purpose, banking and customer authority are separate. No implied marketing authorization. | [P2-22](P2-22_REPORT.md), [P2-41](P2-41_REPORT.md), [P2-38](P2-38_REPORT.md) |
| USR-20-AC1 | B · Owner export request and download. I · Scope and minimization. No access from staff role alone. | [P2-22](P2-22_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-20-AC2 | I · Finance deletion and membership or identity state are separate. No global identity erasure claim. | [P2-22](P2-22_REPORT.md), [P2-15](P2-15_REPORT.md) |
| USR-20-AC3 | I · Replay, jobs and restored suppression evidence. Remote completion requires confirmation. | [P2-22](P2-22_REPORT.md), [P2-15](P2-15_REPORT.md) |

## Platform operators

| Criterion | Evidence and limit | Producer reports |
| --- | --- | --- |
| OPD-17-AC1 | I · Server preferences are operator-specific. B · Pin survives reload. Separate session continuity is a storage claim. | [P2-48](P2-48_REPORT.md) |
| OPD-17-AC2 | B · Pin and open in platform-registry.mjs. I · Reordering and removal in platform-registry.test.tsx and test_platform_tenants.py. | [P2-48](P2-48_REPORT.md) |
| OPD-17-AC3 | B · Management revocation clears pin access. I · Replaced grants discard late loads. | [P2-48](P2-48_REPORT.md) |
| OPD-17-AC4 | B · Lifecycle and stale-pin checks. Archival replaces destructive tenant deletion here. | [P2-48](P2-48_REPORT.md) |
| OPD-18-AC1 | I · Store personal query, sort and filters without result rows. | [P2-48](P2-48_REPORT.md) |
| OPD-18-AC2 | B · Reapply saved conditions and reload fresh authorized data. | [P2-48](P2-48_REPORT.md) |
| OPD-18-AC3 | I · Incompatible saved filters visibly fail without broadening in platform-registry.test.tsx. | [P2-48](P2-48_REPORT.md) |
| OPD-18-AC4 | I · Separate personal preference records, no capability in a saved link. | [P2-48](P2-48_REPORT.md) |
| OPD-19-AC1 | I · test_incidents.py checks current scoped responder eligibility. B · Assignment uses the supplied list. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-19-AC2 | I · Author and time are versioned activity, not access grants. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-19-AC3 | I · One revision wins, grant replacement invalidates responsibility. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-19-AC4 | B · Assignment, progress and typed notes. No external notification path. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-20-AC1 | B · Starting work and resolving are separate stages. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-20-AC2 | I · Restricted change checks, revision, actor and time in test_incidents.py. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-20-AC3 | B · Reject early resolution and recheck a healthy source. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-20-AC4 | B · Suspension causes a previously resolved finding to recur. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-21-AC1 | B · Create, change and cancel a personal reminder. I · Server-clock UTC boundary in platform-findings.test.tsx. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-21-AC2 | I · Expiry invalidates the deferral while the source remains actionable. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-21-AC3 | I · Critical visibility survives reminders. Shared state is independent. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-21-AC4 | I · Personal scope, grant replacement and resolution invalidate reminders. B · Revoked console clears. | [P2-36](P2-36_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-22-AC1 | I · Eligible customer cohort separated from staff and noncustomers using synthetic fixtures only. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-22-AC2 | I · Distinct customers over fixed windows. B · Customer growth shown with bounded release. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-22-AC3 | B · Registry requires a separate statistics grant. I · No raw record privilege. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-22-AC4 | I · Current, stale, withheld and unknown states remain distinct across periods. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-23-AC1 | I · Explicit account designation only. No spend-based inference. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-23-AC2 | I · Distinct canonical accounts, technical retries and source eligibility checks. No new hosted reconnect claimed. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-23-AC3 | I · Unknown included, exact denominator and empty-ratio refusal. B · Personal account fraction in registry. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-23-AC4 | I · Whole-profile suppression and no drill-down in tenant statistics and staff UI tests. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-24-AC1 | I · Separate customer, account, activation and attempt denominators. No retry inflation. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-24-AC2 | I · Fixed onboarding cohort and bounded outcomes. Absence alone is not abandonment. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-24-AC3 | I · Isolated synthetic release only. Nonready status suppresses metrics. No real-environment measurement. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-24-AC4 | I · Bounded snapshot fields, no event payloads or external analytics. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md) |
| OPD-25-AC1 | I · No values in withheld payloads. No separate statistical export offered. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md), [P2-22](P2-22_REPORT.md), [P2-21](P2-21_REPORT.md) |
| OPD-25-AC2 | I · Joint and neighboring disclosure checks, fixed comparison and no arbitrary subcohort filtering. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md), [P2-22](P2-22_REPORT.md), [P2-21](P2-21_REPORT.md) |
| OPD-25-AC3 | I · Restricted collector and projection tables. B · Grant-loss and unauthorized destination denial. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md), [P2-22](P2-22_REPORT.md), [P2-21](P2-21_REPORT.md) |
| OPD-25-AC4 | I · Synthetic retention, revocation and orphan recovery in test_tenant_statistics.py. Real policy later. | [P2-35](P2-35_REPORT.md), [P2-48](P2-48_REPORT.md), [P2-22](P2-22_REPORT.md), [P2-21](P2-21_REPORT.md) |

## Integration probes and limits

Paths below are relative to [integration tests](../../../../tests/backend/integration/)
and [browser and component tests](../../../../apps/web/tests/).
The [staff browser scenario](../../../../apps/web/tests/staff-readiness.mjs) adds
staff-admin-accounts and staff-admin-transactions for TAA-01/08, staff-denials
for TAA-02, profile-specific grant, read, limit and revoke stages for
TAA-03/05 and NAV-04/07, and staff-aggregate-only for STAT-03.
These are scenario locators. Match the
[P2-51 report](P2-51_REPORT.md) before claiming a new integrated pass.

| Case | Relevant probes | Coverage boundary |
| --- | --- | --- |
| TAA-01 | test_staff_analysis.py, administrator reads two eligible customers and covered later-linked source | Both resource kinds by role alone. Empty registry workspaces do not prove positive customer reads. |
| TAA-02 | test_staff_analysis.py, cross-tenant object, unaccepted legacy, revoked source and forged scope cases | List, search/count and detail denials. Browser-only navigation is insufficient. |
| TAA-03 | test_staff_analysis.py, account reviewer, transaction delegation and statistics-only cases. staff-analysis.test.tsx | Account, field, period and profile limits. Statistical release needs separate authority. |
| TAA-04 | customer-enrollment.mjs, data-and-access.mjs and test_staff_analysis.py explicit versioned agreement | Customer action, no admin substitution or inferred legacy agreement. |
| TAA-05 | test_staff_analysis.py actual database locks, restored namespace, fresh delegation and consent. staff-analysis.test.tsx late/previous responses | Read-side serialization and invalidation. Worker lifecycle belongs to [P2-21](P2-21_REPORT.md) and [P2-22](P2-22_REPORT.md), not a new staff job. |
| TAA-06 | test_staff_analysis.py owner/detail mutation and direct privilege denials. tenant-identity.mjs recipient projection | Staff scope does not enlarge recipient or Owner authority. |
| TAA-07 | test_staff_analysis.py minimized customer audit and data-and-access.mjs transparency | No audit payload in this ledger. |
| TAA-08 | staff-analysis.test.tsx exact account values, selected transaction fields. tenant-identity.mjs presentation parity | [Paired administrator and delegated reads](P2-52_REPORT.md#taa-08--paired-browser-evidence) in Classic and Modern. See the separate revocation cases. |
| STAT-01 | test_tenant_statistics.py denominators and outcomes, tenant-statistics.test.tsx | Synthetic customers and canonical accounts. A retry is not another customer. |
| STAT-02 | Same SQL suite, secondary and neighboring disclosure, nonready response tests | Whole snapshot and fixed windows. No verification of arbitrary filters or future exports. |
| STAT-03 | Same SQL suite, no raw data. platform-registry.mjs statistics stage and staff-analysis.test.tsx suppression | Registry is distinct from a statistics-only staff session. |
| STAT-04 | Same SQL suite, cleanup without read and orphan restore. [P2-35](P2-35_REPORT.md) | Only synthetic eligibility and retention rules. |
| OPW-01 | test_platform_tenants.py personal preferences, platform-registry.test.tsx and platform-registry.mjs save-filter, pin and stale-pin | Persistence and current authorization. Reordering is an interface check. |
| OPW-02 | test_incidents.py scope and revision tests, platform-registry.mjs finding-assign, finding-start, finding-resolve and finding-recurrence | Reassignment after grant loss also needs restricted DB evidence. |
| OPW-03 | test_incidents.py reminder expiry and replacement, platform-findings.test.tsx UTC/critical visibility, platform-registry.mjs finding-remind/change/cancel | Controlled clock at the interface, not a real reminder delivery. |
| NAV-01 | dashboard-catalog.test.tsx ordering and dashboard-presets.mjs | Administrator first and default expansion. |
| NAV-02 | dashboard-catalog.test.tsx independent groups, keyboard and focus | Personal preferences only. |
| NAV-03 | organization-overview.mjs, dashboard-catalog.test.tsx | Destination, active context, breadcrumb and denied direct navigation. |
| NAV-04 | test_staff_analysis.py personal navigation tracks current delegation, test_dashboard_presets.py statistics revocation | Supplement with actual staffed destinations, not inferred from empty results. |
| NAV-05 | platform-management.mjs, platform-registry.mjs unprivileged access and test_platform_management.py | Separate platform authority, no automatic identified access. |
| NAV-06 | dashboard-catalog.test.tsx command fields and test_dashboard_presets.py navigation | Expansion updates preference only. Unavailable leaves cannot grant access. |
| NAV-07 | dashboard-catalog.test.tsx switch, regrant and polling, staff-analysis.test.tsx history, test_dashboard_presets.py current authority | Server checks each read. Empty menu rechecked on return or scope change. |
| NAV-08 | organization-overview.mjs, dashboard-catalog.test.tsx, organization-management.mjs | Mobile widths, semantic labels, keyboard and focus. No native screen reader certification or exhaustive long-label matrix. |

## Draft crosswalk

The following locators cover relevant slices only. Remaining OPD-01–16
and detailed TAD/TAN proposals are drafts. This does not downgrade the
approved access model or sidebar direction.

| Draft | Probe and limit |
| --- | --- |
| OPD-01–04 | platform-registry.mjs registry, filters, mobile detail and return, test_platform_tenants.py stable paging. Counts are scoped, not a platform finance summary. |
| OPD-05–07 | platform-registry.mjs keyboard-create, issue, revoke, reissue, accept, suspend, archive and reactivate. Participant invitation in organization-management.mjs cannot bootstrap an administrator. |
| OPD-08–10 | operations-console.test.tsx and platform-registry.mjs separate-operations and finding stages. Only implemented signal sources, no automatic repair. |
| OPD-11–12 | publication.test.tsx private preview and immutable prior revision, organization-management.mjs settings activity. No consolidated platform-wide personal audit. |
| OPD-13–16 | platform-registry.test.tsx reader-only, grant replacement and stale conditions, platform-registry.mjs unprivileged, keyboard-create and mobile-registry. Empty inbox is not proof of every empty-platform state. |
| TAD-01 | organization-overview.test.tsx bounded participant counts and stale controls. |
| TAD-02–05 | publication.test.tsx content validation, private preview, confirmation, ceilings and restore. organization-management.mjs separate internal settings. Publishing requires its own authority. |
| TAD-06 | dashboard-presets.mjs preview, publish and restore. No override of the global interface choice. |
| TAD-07–09 | public-brand.mjs, customer-enrollment.mjs and customer-enrollment-admin.test.tsx. Current supported methods only. |
| TAD-10 | tenant-members.mjs and organization-management.mjs ordinary invitation. No invitation grants an analyst role. |
| TAD-11–13 | organization-overview.test.tsx, staff-analysis.test.tsx statistics and organization-settings.test.tsx history. No automatic finding-management right. |
| TAD-14–16 | TAA-01–07. test_staff_analysis.py agreement, delegation and eligibility. No assumed bulk editor or authority inventory. |
| TAD-17 | NAV-01–08. |
| TAN-01–02 | dashboard-catalog.test.tsx, tenant-statistics.test.tsx and STAT-01–04. No automatic identified drill-down. |
| TAN-03–05 | staff-analysis.test.tsx account pagination, transaction field selection and organization switch. Destinations recheck each scope. |
| TAN-06–08 | test_staff_analysis.py audit and agreement, staff-analysis.test.tsx empty versus unavailable, late response and history. No grant to export or change source data. |
