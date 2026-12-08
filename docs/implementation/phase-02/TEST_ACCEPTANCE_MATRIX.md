# Phase02 test assignment and acceptance matrix

Date: 2026-12-08. Decisions: [ADR-025](../../decisions/ADR-025-phase-02-review-decisions.md).
Status: reviewed planning obligations; no tests or implementation claimed passed.
All38 steps remain pending. This supplements, not replaces, financial/access,
consent/privacy and independent phase gates. A shared case is scoped to the
task's interface; integrated end-to-end repetition belongs to P2-24/38.

## Catalogue sources and evidence

- F2-001–058: [phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
  including ADR-025 current-authority Household and primary/conditional income rules.
- QMF-01–18: [MX/Finicity plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md), per upstream;
  [Plaid](P2-25_PLAID_SANDBOX_INTEGRATION.md) separately maps direct/mediated applicability.
- PLD-01–08: original Plaid obligations preserved; PLD-09 pins accepted same-key disposition.
- TADM-TEST-01–10 and SADM-TEST-01–10: existing tenant/system delivery plans.
  Recovery-action cases mean proof that unimplemented controls cannot execute,
  not a requirement to add the deferred action catalogue.
- Additional cases below make the ten choices and actual coverage prerequisite testable.

For each case record command, environment/fixture, intended source, actual expected
and observed result, exit code, test artifact, owner and any capability limitation.
Money expectations are independent exact fixtures, not copies of production results.
Run unit/contract for deterministic logic, real restricted PostgreSQL for RLS,
constraints and races, broker/worker for durable effects, authenticated browser for
UI/identity, and actual owned Sandbox for hosted claims. Define cleanup and recover
only nonce-owned resources. No secrets/private payloads in evidence.

P2-03 pins definitions/golden vectors; P2-13 owns trusted coverage proofs coordinated
with acquisition tasks. Every new consumer carries authorization, invalidation and
privacy from its first implementation, even before final P2-21/22 integration.
Warm500ms/1s targets are provisional until hardware/concurrency and measurement
contracts are pinned; unverified measurements never become passed performance checks.

PLD-03 may be supported, verified_unsupported, or blocked/unverified. Only observed
support or evidenced unsupported configuration completes that investigation. Other
provider limitations require their own case-specific disposition. No waiver of
financial correctness, access, consent or cleanup. P2-38 is independently accepted.

## Additional case catalogue

| Case | Scenario | Observable required result |
|---|---|---|
| DOC-01 | Accepted baseline and approvals | Record accepted P1-26 revision or the actual missing gate; planning audit never fabricates phase acceptance or starts Phase02. |
| DOC-02 | Current decisions and graph | All38 task IDs/specs, ADR-024/025, acyclic advisory dependencies, test mappings and closure coverage agree; no stale Safe to Spend deferral. |
| DOC-03 | Future handoff | MAIL-01/HH-01/OPS-UI-01 early Phase03, AI Phase05, production mail Phase07 and advanced restrictions/preferences Phase08 are recorded without a phantom pack or implementation claim. |
| MET-01 | Versioned definitions and exact evidence | Each metric pins basis, sign/status/date/currency, scope, source/decision revision and permitted evidence; independently stored expected fixtures reconcile exactly. |
| HIST-01 | Generation-bound coverage producer | Publish a trusted per-source/account interval/completeness proof tied to successful bounded acquisition and current selected-source generation; client claims, local write time or empty pages cannot fabricate coverage. |
| HIST-02 | Coverage loss and freshness | Partial backfill, source switch, revocation, gaps, stale/unknown/future timestamps invalidate the relevant coverage/comparison; no unsupported definitive trend. Pin versioned metric-specific ages before coding. |
| REL-01 | Deterministic auto-confirmation versus heuristic review | Only explicit verified source linkage with compatible scope/currency/amount/revision can auto-confirm; equal amount/date/merchant remains a candidate; no source-fact mutation and rejected candidates stay rejected until material evidence changes. |
| OCC-01 | Occurrence settlement race | One stable occurrence settles once across duplicate pending/posted callbacks, amount changes, manual correction and concurrent review; never deduct both the occurrence and already reflected cash payment. |
| LIQ-01 | No-future-income primary | Cash500/reserve100, confirmed1000 inflow tomorrow and600 bill in three days: main excludes inflow and yields estimate0/reserve shortfall200; separate conditional yields estimate400/ending900 with dated assumptions. Never replace the main result. |
| LIQ-02 | Strict available-cash requirement | Current1000 with available=null yields estimate=null/not_ready, not1000 or0; reliable available0 is a real known zero. No current-only fallback or double pending adjustment. |
| LIQ-03 | Reserve, horizon and essential-spending inputs | Validate explicit reserve semantics, eligible accounts, user-selected <=30-day horizon and coverage/required-outflow inputs; missing critical inputs withhold the estimate, not historical analytics. |
| API-01 | Typed precision, bounds and revisions | Use existing string-encoded minor units and generated client; large values remain exact; invalid periods/limits/scope and stale write revisions fail; retryable writes are idempotent. |
| HH-BASE-01 | Phase02 Household scope | Only currently authorized records appear; no new family invitation/read/edit grant or implied joint-owner access. Same-tenant and canonical-account deduplication stay enforced; HH-01 remains future. |
| RECIP-01 | Granted-only business totals | Visible projections120+30USD produce150USD; inaccessible entries and hidden personal remainder contribute nothing. Group only by allowed date/merchant/business/currency; drill-down and counts use identical grants. |
| RECIP-02 | Recipient overlap/revoke and field minimization | Duplicate delivery of the same verified contribution stays counted once; unproven overlap withholds affected total. Revocation invalidates totals/evidence/cache immediately; no category/source/balance/original-amount expansion. |
| UI-01 | Responsive accessible real states | Authenticated screens at320/390/768px and desktop/200% zoom provide keyboard/focus/table alternatives; loading/empty/partial/stale/denied/conflict/error do not fabricate zero or restore a previous scope. |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |
| PERF-01 | Reproducible performance | Pin approved hardware/concurrency/cache conditions; test25k transactions/profile and1m isolated total. Evaluate provisional warm overview p95<500ms and breakdown<1s; missing target evidence stays explicit, not a correctness trade-off. |
| PROV-01 | Per-origin capability and outcome matrix | Keep actual owned Sandbox origin/config/products/rights/budgets and supported operations separate for direct Plaid, Quiltt-Plaid, MX and Finicity; unknown/PROD/paid-unapproved fails closed. |
| PLD-09 | Same-key unsupported disposition | PLD-03 completes only with observed supported use or evidenced verified_unsupported configuration. Missing access/timeouts are blocked/unverified. Direct and mediated functional proof, financial/access/privacy gates and owned cleanup remain mandatory. |
| PREF-01 | Principal-wide preference | One current principal preference applies across their tenant contexts/devices; tenant switching neither resets it nor shares preferences with another principal. No tenant override UI/storage in Phase02. |
| PREF-02 | Defaults and cutover | Pin initial MODERN availability/cutover version; new principals default MODERN, existing principals CLASSIC, saved explicit choice wins; a new tenant membership is not a new principal. |
| PREF-03 | Preference persistence failures and fallback | Concurrent writes use revisions; failed saves preserve stored choice and show error; disabled MODERN gives explicit CLASSIC fallback without overwriting saved choice. Logout/principal change clears client state. |
| MOD-01 | First useful parallel presentation | After first verified CLASSIC Personal slice, MODERN Present/Past uses the same API/domain; no requirement to finish every CLASSIC chart before starting MODERN. |
| MOD-02 | Financial parity | Identical authorized scope/basis/currency/period/revisions give identical amounts, canonical IDs and category/allocation decisions in both presentations; no second financial engine or bank API. |
| MOD-03 | Navigation and drafts | Switching preserves permitted deep links/filters and explicit save/discard/cancel; failed writes or tenant/consent changes cannot revive stale drafts or financial results. |
| MOD-04 | Complete Phase02 presentation scope | At integrated acceptance, supported Personal/Household/Business/Unified and Today/Understand/Review/Future capabilities are available in both modes with truthful unavailable states; no AI/advanced prediction claim. |
| INV-01 | Captured delivery only | Create/resend/cancel/expire/accept is verified through isolated captured delivery; resend invalidates prior capability. No external email service or domain configuration is activated; MAIL-01 is later. |
| MEM-01 | Deactivate/reactivate only | Membership deactivation/reactivation and role changes preserve ownership/history, current financial/worker checks and last-admin protection; permanent removal, identity deletion and automatic financial transfer are refused. |
| OPS-01 | Protected manual enrollment | Only the protected platform-owner procedure assigns/revokes exact environment/capability grants; tenant/portal/ordinary operators cannot self-enroll. No product grant-management UI or accidental private-metrics exposure. |
| OPS-02 | No recovery or enrollment UI claim | Console exposes implemented technical reads/incident writes only; repair and grant-management controls are absent/disabled. Future OPS-UI-01 is not marked delivered by a runbook or mockup. |
| PHASE-01 | Independent final acceptance | All38 tasks have current scope-specific evidence and the phase DoD/traceability/outstanding exceptions and next-phase handoff are independently reviewed at an identified source; no implementer self-acceptance of phase or automatic deployment. |

## Assignment summary

| Task | Required cases |
|---|---|
| [P2-01](#p2-01) | DOC-01, DOC-02, DOC-03 |
| [P2-02](#p2-02) | F2-001, F2-002, F2-003, F2-004, F2-005, F2-047, F2-048, HH-BASE-01, RECIP-01, RECIP-02 |
| [P2-03](#p2-03) | F2-006, F2-023, F2-026, F2-052, MET-01 |
| [P2-04](#p2-04) | F2-016, F2-017, F2-019, F2-020, REL-01 |
| [P2-05](#p2-05) | F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, REL-01 |
| [P2-06](#p2-06) | F2-013, F2-014, F2-015, F2-016, F2-022 |
| [P2-07](#p2-07) | F2-006, F2-014, F2-015, F2-020, F2-021, F2-022, F2-023, RECIP-01, RECIP-02 |
| [P2-08](#p2-08) | F2-006, F2-007, F2-008, F2-009, F2-013, F2-024, F2-025, F2-058 |
| [P2-09](#p2-09) | F2-026, F2-027, F2-028, F2-029, HIST-01, HIST-02 |
| [P2-10](#p2-10) | F2-030, F2-031, F2-032, F2-033, F2-034 |
| [P2-11](#p2-11) | F2-035, F2-040, F2-041, OCC-01, LIQ-03 |
| [P2-12](#p2-12) | F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-056, LIQ-01, LIQ-02, LIQ-03 |
| [P2-13](#p2-13) | F2-024, F2-029, F2-034, F2-041, HIST-01, HIST-02, LIQ-02 |
| [P2-14](#p2-14) | F2-043, F2-044, F2-057 |
| [P2-15](#p2-15) | F2-001, F2-002, F2-023, F2-026, F2-047, F2-048, F2-050, F2-052, API-01, RECIP-01, RECIP-02 |
| [P2-16](#p2-16) | F2-001, F2-003, F2-005, F2-024, F2-025, F2-050, HH-BASE-01, LIQ-01, LIQ-02, UI-01, MOD-04 |
| [P2-17](#p2-17) | F2-002, F2-004, F2-005, F2-006, F2-020, F2-058, RECIP-01, RECIP-02, UI-01, MOD-04 |
| [P2-18](#p2-18) | F2-027, F2-028, F2-029, F2-051, F2-055, RECIP-01, RECIP-02, UI-01, MOD-04 |
| [P2-19](#p2-19) | F2-011, F2-016, F2-019, F2-020, F2-021, F2-030, F2-035, F2-055, REL-01, OCC-01, UI-01, MOD-04 |
| [P2-20](#p2-20) | F2-036, F2-037, F2-038, F2-041, F2-056, LIQ-01, LIQ-02, LIQ-03, UI-01, MOD-04 |
| [P2-21](#p2-21) | F2-018, F2-019, F2-021, F2-035, F2-044, F2-045, F2-046, F2-053, HIST-02, RECIP-02, OCC-01 |
| [P2-22](#p2-22) | F2-004, F2-046, F2-047, F2-048, F2-049, F2-054, PRIV-01, RECIP-02, PREF-01 |
| [P2-23](#p2-23) | F2-045, F2-052, F2-053, F2-054, PERF-01, UI-01, MOD-02, PROV-01 |
| [P2-24](#p2-24) | F2-001, F2-002, F2-003, F2-004, F2-005, F2-006, F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, F2-013, F2-014, F2-015, F2-016, F2-017, F2-018, F2-019, F2-020, F2-021, F2-022, F2-023, F2-024, F2-025, F2-026, F2-027, F2-028, F2-029, F2-030, F2-031, F2-032, F2-033, F2-034, F2-035, F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-043, F2-044, F2-045, F2-046, F2-047, F2-048, F2-049, F2-050, F2-051, F2-052, F2-053, F2-054, F2-055, F2-056, F2-057, F2-058, HH-BASE-01, RECIP-01, RECIP-02, LIQ-01, LIQ-02, PREF-01, PREF-02, PREF-03, MOD-01, MOD-02, MOD-03, MOD-04, INV-01, MEM-01, OPS-01, OPS-02, PROV-01, PLD-09, UI-01, PRIV-01, TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08 |
| [P2-25](#p2-25) | PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-09, PROV-01, HIST-01, HIST-02, PRIV-01 |
| [P2-26](#p2-26) | PREF-01, PREF-02, PREF-03, PRIV-01, MOD-02, MOD-03 |
| [P2-27](#p2-27) | MOD-01, MOD-02, MOD-03, MOD-04, UI-01, PREF-01, PREF-02, PREF-03 |
| [P2-28](#p2-28) | PROV-01, QMF-01, QMF-04, QMF-05, QMF-08, QMF-15 |
| [P2-29](#p2-29) | QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-14, QMF-15, QMF-16, QMF-18, HIST-01, HIST-02, PRIV-01 |
| [P2-30](#p2-30) | QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PROV-01 |
| [P2-31](#p2-31) | TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, MEM-01 |
| [P2-32](#p2-32) | TADM-TEST-04, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, INV-01 |
| [P2-33](#p2-33) | TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, PRIV-01 |
| [P2-34](#p2-34) | TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, INV-01, MEM-01, UI-01 |
| [P2-35](#p2-35) | SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-05, SADM-TEST-08, OPS-01 |
| [P2-36](#p2-36) | SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-08, SADM-TEST-10, PRIV-01 |
| [P2-37](#p2-37) | SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, OPS-01, OPS-02, UI-01 |
| [P2-38](#p2-38) | DOC-01, DOC-02, DOC-03, PHASE-01, PROV-01, PLD-09, MOD-04, PRIV-01 |

## P2-01

[Repository reconciliation and roadmap decision](P2-01_REPOSITORY_RECONCILIATION_AND_ROADMAP_DECISION.md). Required case IDs: DOC-01, DOC-02, DOC-03.

## P2-02

[Authorized analytics scope and evidence contracts](P2-02_AUTHORIZED_ANALYTICS_SCOPE_AND_EVIDENCE_CONTRACTS.md). Required case IDs: F2-001, F2-002, F2-003, F2-004, F2-005, F2-047, F2-048, HH-BASE-01, RECIP-01, RECIP-02.

## P2-03

[Financial metric catalog and golden fixtures](P2-03_FINANCIAL_METRIC_CATALOG_AND_GOLDEN_FIXTURES.md). Required case IDs: F2-006, F2-023, F2-026, F2-052, MET-01.

## P2-04

[Economic relationship model and review states](P2-04_ECONOMIC_RELATIONSHIP_MODEL_AND_REVIEW_STATES.md). Required case IDs: F2-016, F2-017, F2-019, F2-020, REL-01.

## P2-05

[Transfer and credit card settlement matching](P2-05_TRANSFER_AND_CREDIT_CARD_SETTLEMENT_MATCHING.md). Required case IDs: F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, REL-01.

## P2-06

[Refund, financing and unresolved contribution policies](P2-06_REFUND_FINANCING_AND_UNRESOLVED_CONTRIBUTION_POLICIES.md). Required case IDs: F2-013, F2-014, F2-015, F2-016, F2-022.

## P2-07

[Spending and category analytics](P2-07_SPENDING_AND_CATEGORY_ANALYTICS.md). Required case IDs: F2-006, F2-014, F2-015, F2-020, F2-021, F2-022, F2-023, RECIP-01, RECIP-02.

## P2-08

[Income, balances and cash-flow analytics](P2-08_INCOME_BALANCES_AND_CASH_FLOW_ANALYTICS.md). Required case IDs: F2-006, F2-007, F2-008, F2-009, F2-013, F2-024, F2-025, F2-058.

## P2-09

[Comparable period and merchant trend analytics](P2-09_COMPARABLE_PERIOD_AND_MERCHANT_TREND_ANALYTICS.md). Required case IDs: F2-026, F2-027, F2-028, F2-029, HIST-01, HIST-02.

## P2-10

[Recurring series detection and evidence](P2-10_RECURRING_SERIES_DETECTION_AND_EVIDENCE.md). Required case IDs: F2-030, F2-031, F2-032, F2-033, F2-034.

## P2-11

[Planning inputs and commitments calendar](P2-11_PLANNING_INPUTS_AND_COMMITMENTS_CALENDAR.md). Required case IDs: F2-035, F2-040, F2-041, OCC-01, LIQ-03.

## P2-12

[Baseline liquidity and Safe to Spend](P2-12_BASELINE_LIQUIDITY_AND_SAFE_TO_SPEND.md). Required case IDs: F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-056, LIQ-01, LIQ-02, LIQ-03.

## P2-13

[Analytics readiness and data-quality extensions](P2-13_ANALYTICS_READINESS_AND_DATA_QUALITY_EXTENSIONS.md). Required case IDs: F2-024, F2-029, F2-034, F2-041, HIST-01, HIST-02, LIQ-02.

## P2-14

[Deterministic insight rules and lifecycle](P2-14_DETERMINISTIC_INSIGHT_RULES_AND_LIFECYCLE.md). Required case IDs: F2-043, F2-044, F2-057.

## P2-15

[Analytics API and typed frontend contracts](P2-15_ANALYTICS_API_AND_TYPED_FRONTEND_CONTRACTS.md). Required case IDs: F2-001, F2-002, F2-023, F2-026, F2-047, F2-048, F2-050, F2-052, API-01, RECIP-01, RECIP-02.

## P2-16

[Personal and household Today dashboards](P2-16_PERSONAL_AND_HOUSEHOLD_TODAY_DASHBOARDS.md). Required case IDs: F2-001, F2-003, F2-005, F2-024, F2-025, F2-050, HH-BASE-01, LIQ-01, LIQ-02, UI-01, MOD-04.

## P2-17

[Business and unified dashboards](P2-17_BUSINESS_AND_UNIFIED_DASHBOARDS.md). Required case IDs: F2-002, F2-004, F2-005, F2-006, F2-020, F2-058, RECIP-01, RECIP-02, UI-01, MOD-04.

## P2-18

[Understand charts and evidence drill-down](P2-18_UNDERSTAND_CHARTS_AND_EVIDENCE_DRILL_DOWN.md). Required case IDs: F2-027, F2-028, F2-029, F2-051, F2-055, RECIP-01, RECIP-02, UI-01, MOD-04.

## P2-19

[Review inbox and recurring/commitment UI](P2-19_REVIEW_INBOX_AND_RECURRING_COMMITMENT_UI.md). Required case IDs: F2-011, F2-016, F2-019, F2-020, F2-021, F2-030, F2-035, F2-055, REL-01, OCC-01, UI-01, MOD-04.

## P2-20

[Future preview and planning explanations](P2-20_FUTURE_PREVIEW_AND_PLANNING_EXPLANATIONS.md). Required case IDs: F2-036, F2-037, F2-038, F2-041, F2-056, LIQ-01, LIQ-02, LIQ-03, UI-01, MOD-04.

## P2-21

[Event consumers, invalidation and rebuild](P2-21_EVENT_CONSUMERS_INVALIDATION_AND_REBUILD.md). Required case IDs: F2-018, F2-019, F2-021, F2-035, F2-044, F2-045, F2-046, F2-053, HIST-02, RECIP-02, OCC-01.

## P2-22

[Privacy lifecycle and derived-data security](P2-22_PRIVACY_LIFECYCLE_AND_DERIVED_DATA_SECURITY.md). Required case IDs: F2-004, F2-046, F2-047, F2-048, F2-049, F2-054, PRIV-01, RECIP-02, PREF-01.

## P2-23

[Observability, performance and regression testing](P2-23_OBSERVABILITY_PERFORMANCE_AND_REGRESSION_TESTING.md). Required case IDs: F2-045, F2-052, F2-053, F2-054, PERF-01, UI-01, MOD-02, PROV-01.

## P2-24

[End-to-end synthetic demo and integration tests](P2-24_END_TO_END_SYNTHETIC_DEMO_AND_INTEGRATION_TESTS.md). Required case IDs: F2-001, F2-002, F2-003, F2-004, F2-005, F2-006, F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, F2-013, F2-014, F2-015, F2-016, F2-017, F2-018, F2-019, F2-020, F2-021, F2-022, F2-023, F2-024, F2-025, F2-026, F2-027, F2-028, F2-029, F2-030, F2-031, F2-032, F2-033, F2-034, F2-035, F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-043, F2-044, F2-045, F2-046, F2-047, F2-048, F2-049, F2-050, F2-051, F2-052, F2-053, F2-054, F2-055, F2-056, F2-057, F2-058, HH-BASE-01, RECIP-01, RECIP-02, LIQ-01, LIQ-02, PREF-01, PREF-02, PREF-03, MOD-01, MOD-02, MOD-03, MOD-04, INV-01, MEM-01, OPS-01, OPS-02, PROV-01, PLD-09, UI-01, PRIV-01, TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08.
Full integrated review of all58 F2 cases and new role/presentation/provider decisions, at the same intended source.

## P2-25

[Plaid Sandbox integration](P2-25_PLAID_SANDBOX_INTEGRATION.md). Required case IDs: PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-09, PROV-01, HIST-01, HIST-02, PRIV-01.

## P2-26

[Shared presentation contracts and mode preference](P2-26_SHARED_PRESENTATION_CONTRACTS_AND_MODE_PREFERENCE.md). Required case IDs: PREF-01, PREF-02, PREF-03, PRIV-01, MOD-02, MOD-03.

## P2-27

[MODERN Present and Past desktop and mobile](P2-27_MODERN_PRESENT_AND_PAST_DESKTOP_AND_MOBILE.md). Required case IDs: MOD-01, MOD-02, MOD-03, MOD-04, UI-01, PREF-01, PREF-02, PREF-03.

## P2-28

[Quiltt MX and Finicity Sandbox capability contracts](P2-28_QUILTT_MX_AND_FINICITY_SANDBOX_CAPABILITY_CONTRACTS.md). Required case IDs: PROV-01, QMF-01, QMF-04, QMF-05, QMF-08, QMF-15.

## P2-29

[Quiltt MX and Finicity connect and canonical ingestion](P2-29_QUILTT_MX_AND_FINICITY_CONNECT_AND_CANONICAL_INGESTION.md). Required case IDs: QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-14, QMF-15, QMF-16, QMF-18, HIST-01, HIST-02, PRIV-01.

## P2-30

[MX and Finicity hosted Sandbox evidence and handoff](P2-30_MX_AND_FINICITY_HOSTED_SANDBOX_EVIDENCE_AND_HANDOFF.md). Required case IDs: QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PROV-01.

## P2-31

[Tenant participants and tenant-role management](P2-31_TENANT_PARTICIPANTS_AND_TENANT_ROLE_MANAGEMENT.md). Required case IDs: TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, MEM-01.

## P2-32

[Tenant invitation lifecycle](P2-32_TENANT_INVITATION_LIFECYCLE.md). Required case IDs: TADM-TEST-04, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, INV-01.

## P2-33

[Organization settings and administrative history](P2-33_ORGANIZATION_SETTINGS_AND_ADMINISTRATIVE_HISTORY.md). Required case IDs: TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, PRIV-01.

## P2-34

[Tenant administration dashboard](P2-34_TENANT_ADMINISTRATION_DASHBOARD.md). Required case IDs: TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, INV-01, MEM-01, UI-01.

## P2-35

[System operations grants and technical projections](P2-35_SYSTEM_OPERATIONS_GRANTS_AND_TECHNICAL_PROJECTIONS.md). Required case IDs: SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-05, SADM-TEST-08, OPS-01.

## P2-36

[Sanitized incident workflow and operations audit](P2-36_SANITIZED_INCIDENT_WORKFLOW_AND_OPERATIONS_AUDIT.md). Required case IDs: SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-08, SADM-TEST-10, PRIV-01.

## P2-37

[System administration console](P2-37_SYSTEM_ADMINISTRATION_CONSOLE.md). Required case IDs: SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, OPS-01, OPS-02, UI-01.

## P2-38

[Completion review and Phase 3–4 handoff](P2-38_COMPLETION_REVIEW_AND_PHASE_3_4_HANDOFF.md). Required case IDs: DOC-01, DOC-02, DOC-03, PHASE-01, PROV-01, PLD-09, MOD-04, PRIV-01.
Review every task-specific receipt and the complete P2-24 integrated matrix, accepted baseline and reviewed exceptions; do not self-accept phase closure.
