# P2-24 · Synthetic coverage index

This index reconciles the [task](../P2-24_END_TO_END_SYNTHETIC_DEMO_AND_INTEGRATION_TESTS.md) and [acceptance matrix](../TEST_ACCEPTANCE_MATRIX.md#p2-24). Each row links the applicable suites to recorded runs and selected producer reports. The [task report](P2-24_REPORT.md) records commands and any later reruns.

Test references use repository paths with the following substitutions. I/name → tests/backend/integration/test_name.py, U/name → tests/backend/unit/test_name.py, R/name → tests/repository/test_name.py, B/name → apps/web/tests/name.mjs, W/name → apps/web/tests/name.test.tsx or .test.ts. Each reference identifies a suite to inspect against the assigned assertions. Components and simulated transports alone cannot establish browser or hosted evidence.

## Reconciliation at 1bdb24c3 · 2026-12-20

See the [integrated rerun](P2-24_REPORT.md#synthetic-integration-follow-up) at ff0aeb5d for the latest results. All 36 Review and Understand selections passed, including the chart and table drill-downs. The table below preserves the earlier baseline.

The first column partitions all **190 assigned IDs** exactly once across 47 rows.
Financial journeys account for 75, administration and operations 34, provider
scenarios 28, registration and management 53. The story handoff below is a
separate cross-reference. Counts describe assignments. One passing suite
can supply evidence for several criteria without covering every variant.

The last column identifies the following recorded runs. Numbered links
lead to the corresponding Phase 2 producer reports for specific assertions.
Results apply to the listed revisions. Use the task report for current results.

| Key | Recorded evidence | Limits |
|---|---|---|
| Unit | [Linux backend units](P2-24_REPORT.md#execution) at a6bc7158, 3,653 passed | Includes deterministic transport doubles. |
| DB | [Current PostgreSQL](P2-24_REPORT.md#database-queue-and-restore-at-a6bc7158--2026-12-19) at a6bc7158, 1,006 passed, including the six scoped persona reconciliations | Excludes the deferred 10,000-row replay. The six persona cases are counted once. |
| Queue, Restore | Same database report, 83 designated broker cases passed separately. Clean, recovery and privacy restore each passed through p229_0070. | Restore verified ownership, grants, totals and revocation handling. No hosted delivery or capacity claim. |
| Access | [Default browser run](P2-24_REPORT.md#execution) at 2fa090fd, 11 groups including sign-in, two tenant sessions, recipient, revocation, privacy and mobile checks | Separate from the Owner selections. |
| Web, Owner | [Web components](P2-24_REPORT.md#verification-log) at 83d48585, 724 tests. [Native browser](P2-24_REPORT.md#current-disposition) at 59adc7b9, 36 selections | Review keyboard, native zoom and Orca checks covered every selection. At that revision the detailed Understand sequence covered Salaried personal in both modes. |
| Admin, Identity | [Ten isolated modes](P2-24_REPORT.md#isolated-registration-and-management-at-a6bc7158) at a6bc7158, all exited 0. Admin uses platform-registry. Identity covers email lifecycle and expiry, phone, enrollment, capture, broker lifecycle and three simulated social providers. | Apply the [registration levels](P2-51_REGISTRATION.md) and [management limits](P2-51_MANAGEMENT.md). No external delivery or live social login. |
| Exclusion | [Operations controls](P2-37_REPORT.md) exclude repairs, pause, retry and enrollment. Queue evidence applies to implemented workers only. | No operator command execution or starvation test under load. |
| Hosted, Managed, Deferred | See provider dispositions below. | Hosted gaps and deferred direct work carry separate owners. |

The baseline comparison from 59adc7b9 to 1bdb24c3 includes changes to
initial sync, the Quiltt clients and SDK integrity, plus privacy and provider
tests. Use the new provider evidence below for those paths. Earlier totals
alone cannot certify a later revision. Keep load testing deferred.

## Owner browser selections

Each row requires both Modern and Classic on Today, Understand, Review and Future. Compare the same sources in the same signed-in session. The driver checks distinct workspace IDs in memory, then emits only context types. A failed scenario invalidates the run.

| Synthetic profile | Required selections per presentation | Both presentations |
|---|---|---:|
| Salaried | Personal, unified | 4 |
| Family | Household, two distinct personal, unified | 8 |
| Freelancer | Personal, business, unified | 6 |
| Small business | Personal, business, unified | 6 |
| Financial stress | Personal, unified | 4 |
| Multiple businesses | Personal, two distinct businesses, unified | 8 |

For every selection verify each Review transaction's source workspace and amount, the accessible amount header, focusable region, first amount in the accessibility tree, keyboard inspection of read-only details, table reflow, native zoom and Orca speech generation. In each of the 36 selections also compare the chart and table on Understand, including source links, keyboard, reflow, zoom and Orca speech. The ordinary --demo-matrix command omits native zoom and speech. No audio, manual reader, recipient or cross-household coverage is implied by the Owner matrix.

## Financial journeys

Use I/synthetic_demo (test_phase_two_demo_scoped_analytics) for all six PERSONA_KEYS with seed 224, three months for freelancer and one for each other persona. Inspect per-workspace evidence, exact source amounts, USD/EUR, duplicate amounts, receipt gaps, multiple businesses and reset. R/ci_pytest_evidence guards the parameter set. The separate test_maximum_24_month_demo_imports_and_resets_for_each_persona is outside this bounded scenario. Pair U/synthetic_data and W/demo-panel with B/tenant-identity (financialPresentation) for Classic/Modern reflow, keyboard and visible financial values. The basic 640 CSS pixel check approximates a 1280 viewport at double zoom. Use B/demo-matrix and B/financial-accessibility via scripts/verify-tenant-identity.py --demo-matrix-native for real Chromium zoom and focused Orca speech. R/demo_matrix checks the completeness of the output. Separate per-persona import/reset integrity from actual journeys in both presentations. An import does not establish household grants, multi-business navigation, stressed cash flow or irregular income UX. Require separate screen, API and canonical evidence for each applicable context.

| Cases | Test references | Boundary to verify | Run evidence and producer reports |
|---|---|---|---|
| F2-001, F2-002, F2-003, F2-004, F2-005, HH-BASE-01, RECIP-01, RECIP-02 | I/analytics_scope I/spending_recipient I/business_projection_http I/analytics_races B/tenant-identity | Current personal, household, separate businesses and unified selections. Deduplicate proven identities only. Grant-only totals exclude private remainders and stop on overlap or withdrawal. | DB, Owner, Access · [02](P2-02_REPORT.md), [15](P2-15_REPORT.md) |
| F2-006, F2-058 | I/spending_analytics I/income_cashflow | Compare both historical golden oracles. Preserve exact entity legs and distinguish surplus from profit or taxable income. | DB · [07](P2-07_REPORT.md), [08](P2-08_REPORT.md) |
| F2-007, F2-008, F2-009, F2-010, F2-011, F2-012 | I/transfer_matching U/transfer_matching_invariants I/economic_contributions | Purchase, repayment, internal and cross-entity transfers. Equal merchants and ambiguous or missing counterparts cannot imply a match. | DB, Unit · [05](P2-05_REPORT.md), [19](P2-19_REPORT.md) |
| F2-013, F2-014, F2-015, F2-016 | I/income_cashflow I/spending_analytics I/economic_relationship_invariants | Borrowing, principal, later and excessive refunds, multiple partial refunds and exact netting. | DB · [04](P2-04_REPORT.md), [06](P2-06_REPORT.md), [08](P2-08_REPORT.md) |
| F2-017, F2-018, F2-019, F2-020 | I/reconciliation I/economic_relationship_reconciliation I/economic_relationship_invariants I/attribution | Pending replacement, explicit removal, stale relationships and conserved mixed allocations. | DB · [04](P2-04_REPORT.md), [07](P2-07_REPORT.md), [19](P2-19_REPORT.md) |
| F2-021, F2-022, F2-023 | I/enrichment I/economic_contributions I/spending_analytics | Protect confirmation, preserve uncertain types and separate currencies. | DB · [03](P2-03_REPORT.md), [06](P2-06_REPORT.md), [19](P2-19_REPORT.md) |
| F2-024, F2-025, LIQ-02 | I/balance_analytics U/balance_analytics_invariants I/liquidity | Unknown available cash remains unknown. Credit is separate. | DB, Unit · [08](P2-08_REPORT.md), [12](P2-12_REPORT.md), [20](P2-20_REPORT.md) |
| F2-026, F2-027, F2-028, F2-029 | I/period_trends U/period_trend_invariants I/analytics_history_proof | Date-only boundaries, elapsed time, zero denominator and partial history. | DB, Unit · [09](P2-09_REPORT.md), [13](P2-13_REPORT.md) |
| F2-030, F2-031, F2-032, F2-033, F2-034 | U/recurring_series U/recurring_series_invariants I/recurring_series W/review-commitments | Cadence, independent series, variable amounts and stale evidence. | DB, Unit, Web · [10](P2-10_REPORT.md), [19](P2-19_REPORT.md) |
| F2-035 | I/planning_inputs I/analytics_lifecycle_decisions_http W/future-planning | Settle once and reconcile with actual history. | DB, Web · [11](P2-11_REPORT.md), [19](P2-19_REPORT.md) |
| F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-056, LIQ-01 | U/liquidity I/liquidity U/liquidity_metric_policy | Daily floor, early shortfall, ownership, pending holds, overlapping reserves, unknown inputs and same-day ordering. Conditional inflows never raise the primary estimate. | DB, Unit · [12](P2-12_REPORT.md), [20](P2-20_REPORT.md) |
| F2-043, F2-044, F2-057 | I/insight_rules U/insight_rule_invariants I/analytics_lifecycle_http | Price change evidence, correction, withdrawal and dismissal on replay. | DB, Unit · [14](P2-14_REPORT.md), [21](P2-21_REPORT.md) |
| F2-045, F2-046, F2-053 | I/domain_events I/analytics_rebuild I/analytics_jobs I/analytics_jobs_workers | Compare full recomputation with replay and restart. Check revocation at claim and commit on real database and broker. | DB, Queue · [21](P2-21_REPORT.md), [22](P2-22_REPORT.md) |
| F2-047, F2-048 | I/analytics_scope I/metric_evidence_http I/analytics_races W/workspace-isolation | Reject foreign cache/evidence keys and revoked grants. | DB, Web, Access · [02](P2-02_REPORT.md), [15](P2-15_REPORT.md), [22](P2-22_REPORT.md) |
| F2-049, PRIV-01 | I/phase2_privacy_lifecycle I/privacy_lifecycle I/privacy_lifecycle_workers B/privacy-lifecycle | Verify protected restore and suppression with tests/backend/integration/privacy_restore_flow.py. Recheck derived data, administration and global preferences. | DB, Restore, Access · [22](P2-22_REPORT.md) |
| F2-050, F2-051, F2-055, UI-01 | W/states W/understand-view W/today-overview W/review-inbox-view B/management-accessibility B/tenant-identity B/financial-accessibility | Check error and stale states, keyboard, focus, chart alternatives and evidence navigation. Explicitly record untested screen-reader journeys and 320/390/768 px, desktop and 200% zoom combinations. | Web, Owner, Access · [17](P2-17_REPORT.md), [18](P2-18_REPORT.md), [19](P2-19_REPORT.md), [27](P2-27_REPORT.md) |
| F2-052 | I/analytics_http I/quiltt_origin_pipeline W/financial-browser B/tenant-identity | Trace exact minor units beyond safe JavaScript integers. | DB, Web, Access · [03](P2-03_REPORT.md), [15](P2-15_REPORT.md) |
| F2-054 | U/telemetry U/analytics_telemetry U/analytics_worker_metrics I/observability | Exercise exceptions, unknown labels, logs, spans and private metrics. | Unit, DB · [23](P2-23_REPORT.md) |
| PREF-01, PREF-02, PREF-03, MOD-01, MOD-02, MOD-03, MOD-04, R2-PRESET-01, TA-12, TA-13 | I/presentation I/dashboard_presets W/presentation-mode W/navigation B/dashboard-presets B/tenant-identity | Compare Classic and Modern at identical scope, revisions and periods. Check draft isolation, global defaults, failed save, fallback and tenant change. Do not infer all screens from one parity comparison. | DB, Web, Admin, Owner · [26](P2-26_REPORT.md), [27](P2-27_REPORT.md), [50](P2-50_REPORT.md) |

## Administration and operations

| Cases | Test references | Boundary to verify | Run evidence and producer reports |
|---|---|---|---|
| TADM-TEST-01, TADM-TEST-02, TA-03, TA-04, TR-15 | I/tenant_member_management I/staff_analysis I/financial_tenants B/staff-readiness | Administrative access alone exposes no customer data. Verify authorized staff scope and negative indirect counts. | DB, Admin · [31](P2-31_REPORT.md), [38](P2-38_REPORT.md) |
| TADM-TEST-03, TADM-TEST-05, MEM-01, TA-06 | I/tenant_member_management I/analytics_races B/tenant-members W/tenant-members-session | Last administrator, concurrent role loss and late responses. Deactivation/reactivation only. | DB, Web, Access · [31](P2-31_REPORT.md), [34](P2-34_REPORT.md) |
| TADM-TEST-04, INV-01, TR-09 | I/organization_invitations U/organization_invitations W/participant-invitations B/organization-management | Captured invitation, expiry, substitution, cancellation, concurrent acceptance and stale actor. | DB, Admin · [32](P2-32_REPORT.md), [34](P2-34_REPORT.md) |
| TADM-TEST-06, TADM-TEST-07 | I/organization_settings I/organization_invitations I/tenant_member_management | Unsafe input, lost updates, audit attribution, database privileges and RLS. | DB, Admin · [31](P2-31_REPORT.md), [32](P2-32_REPORT.md), [33](P2-33_REPORT.md) |
| TADM-TEST-08, SADM-TEST-10, TA-18, TA-19, TR-19 | I/platform_tenant_migration I/database B/tenant-identity | Use clean, populated upgrade and recovery profiles, including tests/backend/integration/verify_restore.py and the platform, membership and presentation restore flows. | DB, Restore · [37](P2-37_REPORT.md), [48](P2-48_REPORT.md), [51](P2-51_REPORT.md) |
| TADM-TEST-09, TA-20, TR-18 | B/organization-overview B/management-accessibility B/public-brand W/organization-settings | Mobile/desktop, focus, conflicts, stale results and role changes. | Web, Admin · [34](P2-34_REPORT.md), [49](P2-49_REPORT.md) |
| TADM-TEST-10, SADM-TEST-02 | B/tenant-identity I/analytics_scope I/privacy_lifecycle I/operations_grants | Require end-to-end financial denial and positive narrow recipient and owner controls. | DB, Access, Admin · [34](P2-34_REPORT.md), [37](P2-37_REPORT.md) |
| SADM-TEST-01, SADM-TEST-05, OPS-01, OPS-02 | I/operations_grants U/operations_routes B/platform-registry | Scoped environment grants, revocation and protected manual enrollment only. Registry is separate from financial authority. | DB, Admin · [35](P2-35_REPORT.md), [37](P2-37_REPORT.md) |
| SADM-TEST-03, SADM-TEST-04 | I/incidents U/incident_contract U/analytics_telemetry | Reject unsafe notes and identifiers. Check transition order and attribution. | DB, Unit, Admin · [36](P2-36_REPORT.md), [37](P2-37_REPORT.md) |
| SADM-TEST-06, SADM-TEST-07 | I/analytics_jobs_workers I/provider_usage I/privacy_workers | Conditional worker replay, consent and budget checks. No proof of unimplemented operator actions or starvation under load. | Exclusion, Queue · [37](P2-37_REPORT.md) |
| SADM-TEST-08, SADM-TEST-09 | U/operations_routes U/telemetry W/operations-console W/platform-findings B/management-accessibility | No command surface, impersonation or privileged payload. Inspect inaccessible and unknown counts, keyboard and stale state. | Web, Admin · [35](P2-35_REPORT.md), [37](P2-37_REPORT.md) |

## Hosted and provider boundaries

| Cases | Test references | Boundary to verify | Run evidence and producer reports |
|---|---|---|---|
| PROV-01, QMF-01, QMF-02, QMF-13, QMF-17 | U/quiltt_capabilities R/quiltt_hosted_fixture R/quiltt_hosted_import_carrier W/quiltt-panel | Require separate external evidence of configured rights, charges, login, actual provider, whole inventory, verified import, UI and repeat login. Fallback must occur within one attempt. | Hosted, fallback open · [28](P2-28_REPORT.md), [30](P2-30_REPORT.md) |
| QMF-03, QMF-04, QMF-05, QMF-06 | I/quiltt_origin I/quiltt_origin_pipeline I/quiltt_hosted_import_pipeline I/initial_sync I/incremental_sync | Connect, bind, read exact balances, paginate and resume. Fixture coverage cannot establish upstream history depth. | DB, Hosted, limited history · [29](P2-29_REPORT.md), [30](P2-30_REPORT.md) |
| QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12 | I/reconciliation I/connection_lifecycle I/sandbox_connector I/enrichment I/analytics_races | Corrections, permission loss, repair, local outage reads, independent enrichment and verified continuity only. | DB, hosted gaps · [29](P2-29_REPORT.md), [30](P2-30_REPORT.md) |
| QMF-14, QMF-15, QMF-16, QMF-18 | I/webhook_inbox I/webhook_worker I/quiltt_origin R/quiltt_hosted_fixture U/telemetry | Signed synthetic notifications, recovery, old-client, minimization and owned cleanup. Require independent hosted notification and cleanup receipts. | DB, Restore, hosted gaps · [29](P2-29_REPORT.md), [30](P2-30_REPORT.md) |
| PLD-01, PLD-03, PLD-09 | U/plaid_client_verifier U/plaid_custody U/plaid_client | Direct Plaid deferred. Missing access cannot establish unsupported same-key configuration. Preserve outstanding owned Item disposition. | Deferred · [25](P2-25_REPORT.md) |
| PLD-02, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08 | U/plaid_normalization I/quiltt_hosted_import_pipeline I/reconciliation I/attribution I/connection_lifecycle I/webhook_worker | Prior managed Quiltt/Plaid R17 is route-specific. Direct and managed parity, privacy, migrations, lifecycle and actual provider outcomes need separate evidence. | Managed, direct deferred · [25](P2-25_REPORT.md) |

### Provider dispositions · 2026-12-20

- **Managed.** The maintainer accepted [Plaid through Quiltt](P2-25_REPORT.md)
  for the [isolated R17 read and replay](P2-25_MEDIATED_R17_EVIDENCE.json)
  at cc96d895. Two accounts with balances, two pages and 33 accepted
  transactions per pass, zero new on replay after fresh login. Owned
  cleanup confirmed. This used a restricted worker and a private page.
- **Deferred.** [PLD-DIRECT-01](../PLD-DIRECT-01.md) retains direct
  verification, the unresolved diagnostic Item, credential replacement
  and supplied-key compatibility. Neither direct success nor unsupported
  configuration follows from the managed result.
- **Hosted.** [Finicity](P2-30_REPORT.md) at c7daf637 returned four
  balances and 107 transactions over five pages per pass. MX at 87376725
  returned eight balances and 900 transactions over 36 pages per pass,
  continuing from 21 on both reads. Both stable replays added zero rows.
  Both profiles were removed. One earlier MX read grew from 318 to 900
  as history arrived. Exhaustion describes that read only.
- **Hosted gaps.** The maintainer assigned unconfirmed provider capabilities
  to [P2-30](P2-30_REPORT.md) separately. Preserve actual observed spans
  of 90 days for MX and 180 for Finicity inclusive. Extended completeness,
  Finicity interruption, same-attempt fallback, live notifications and
  outstanding lifecycle, privacy and general customer UI evidence remain
  unverified where the provider report lacks a receipt. Separate successful
  connections cannot establish fallback. The [local pipeline](P2-29_REPORT.md)
  covers simulated contracts. No new external call is implied.

## Registration and management

Use the [registration method and mode index](P2-51_REGISTRATION.md) and [management matrix](P2-51_MANAGEMENT.md) to separate L0 contracts from L1 issuer, database, browser, recovery and capture evidence. Run modes independently on the intended revision. Additional registration and management IDs appear in the administration and preference rows above.

| Cases | Test references | Boundary to verify | Run evidence and producer reports |
|---|---|---|---|
| TR-01, TR-02, TA-07, TA-08, TA-09 | I/public_brand U/public_brand_contracts B/public-brand B/publication | Two published brands, hostile assets, preview isolation and revision checks. | DB, Admin · [40](P2-40_REPORT.md), [49](P2-49_REPORT.md) |
| TR-03, TR-14, R2-EMAIL-01, MR-01, MR-03, MR-07 | B/identity-capture B/customer-enrollment B/identity-action-expiry B/contact-revocation B/credential-revocation | Captured email verification, explicit enrollment, recovery, change notice and old-session rejection. | Identity · [39](P2-39_REPORT.md), [41](P2-41_REPORT.md), [42](P2-42_REPORT.md) |
| TR-08, TR-10, TR-11, MR-08, MR-10, TA-14 | I/customer_enrollment I/tenant_configuration U/identity_enrollment_contracts B/customer-enrollment | Registration policy, concurrency, lifecycle race and idempotent local enrollment. | DB, Identity · [40](P2-40_REPORT.md), [41](P2-41_REPORT.md) |
| TR-12, MR-13, R2-GOOGLE-01, R2-APPLE-01, R2-FACEBOOK-01 | B/broker-lifecycle B/apple-gateway U/owned_google U/owned_apple U/owned_facebook | Check each simulated broker separately for subject integrity, cancellation, link/unlink and revocation. | Unit, Identity · [44](P2-44_REPORT.md), [45](P2-45_REPORT.md), [46](P2-46_REPORT.md), [47](P2-47_REPORT.md) |
| TR-13, R2-PHONE-01, MR-02, MR-04, MR-05, MR-11 | B/phone-lifecycle U/identity_phone_capture U/phone_capture_contract | Captured challenge, verifier, expiry, abuse limits, recovery and stable identity. | Unit, Identity · [43](P2-43_REPORT.md) |
| TR-16, TR-17, MR-06 | B/identity-failure B/revocation-offline I/privacy_lifecycle U/identity_capture_protocol | Separate removal, deactivation, outage, retry and partial delivery outcomes. | Unit, DB, Identity · [22](P2-22_REPORT.md), [39](P2-39_REPORT.md), [42](P2-42_REPORT.md) |
| TR-20, MR-09, MR-14, MR-16 | U/identity_capture U/identity_notice_isolation U/identity_capture_lifecycle B/identity-capture | Require isolation, no external delivery, bounded retention and nonce-bound cleanup. | Unit, Identity · [39](P2-39_REPORT.md), [42](P2-42_REPORT.md) |
| TR-22, MR-15, MR-17, MR-18, R2-AUTH-01, R2-GUARD-01, R2-LEVEL-01 | U/registration_readiness U/settings U/social_admission U/customer_enrollment_config | Fail closed on live/mock mixing and incompatible issuer. MR-17 and MR-18 are L0 only. TR-04, TR-05, TR-06, TR-07 and TR-21 remain later L2 obligations. TR-24 remains L3. | Unit, Identity · [51](P2-51_REPORT.md) |
| TR-23, MR-12 | I/staff_analysis I/financial_tenants I/analytics_scope B/tenant-identity | Verification and enrollment confer no bank or workspace authority. | DB, Access · [38](P2-38_REPORT.md), [41](P2-41_REPORT.md) |
| TA-01, TA-02, TA-05, TA-15, R2-MGMT-01 | I/platform_management I/platform_tenants B/platform-management B/platform-registry | Separate registry from writer capabilities. Check first administrator bootstrap, suspension, recovery and archival. | DB, Admin · [48](P2-48_REPORT.md) |
| TA-10, TA-11, TA-16, TA-17 | I/tenant_configuration I/platform_management B/publication W/publication | Capability bounds, secure browser writes and attributable audit. No live integration switch. | DB, Admin, Web · [40](P2-40_REPORT.md), [49](P2-49_REPORT.md), [50](P2-50_REPORT.md) |

## Story handoff

Use the individual AC rows in [P2-51 stories](P2-51_STORIES.md) under the [assignment map](../USER_STORY_TASK_MAP.md). For each USR below inspect AC1–AC3 separately, recording any missing UI, API or database evidence.

- USR-04, USR-08, USR-09. W/onboarding-journey, W/context-dashboard, W/today-overview and I/analytics_scope. Compare contexts against current authority.
- USR-05, USR-06, USR-07, USR-18. W/quiltt-panel, W/account-setup, W/connections-panel and I/connection_lifecycle. Apply the provider gaps above to each path.
- USR-10, USR-11, USR-12, USR-13, USR-14. W/understand, W/review-inbox, I/financial_history, I/taxonomy, I/relationship_http and I/attribution. Trace evidence, decisions and exact allocations to unchanged source facts.
- USR-15, USR-16, USR-17. W/understand-view, W/review-commitments-view, I/income_cashflow, I/recurring_series and B/dashboard-presets. Compare both presentations.
- USR-19, USR-20. B/data-and-access, B/privacy-lifecycle and I/phase2_privacy_lifecycle. Distinguish withdrawal, export, erasure and restore.
- OPD-22, OPD-23, OPD-24, OPD-25 each AC1–AC4 and STAT-01–04. I/tenant_statistics and W/tenant-statistics. Check minimum cohorts, freshness, suppression and authorized release.
- Draft TAD-14 and TAN-08 each AC1–AC3, TAA-01–08. I/staff_analysis, W/staff-analysis and B/staff-readiness. Check role, delegation, agreement, source scope, audit, withdrawal and expiry. This index grants no new access.
