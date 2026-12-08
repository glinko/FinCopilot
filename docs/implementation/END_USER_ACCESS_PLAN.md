# PLAN-END-USER-001 — end-user context and dashboard delivery plan

Date: 2026-12-08 (America/New_York)

Status: **Draft planning consolidation; no new implementation or sharing authorization.**

Source: [END-USER-2026-12-08](../product/END_USER_ACCESS.md).
Baseline: main `2008b9d72556434a8f26e35aa197c8d0b9922ddc`.
Evidence: [planning report](reports/END_USER_ACCESS_PLANNING_REPORT.md).

Accepted design input: [English dashboard overview and agent handoff](../design/mockups/README.md),
accepted by the maintainer on 2026-12-08, with [standalone preview](../design/mockups/role-dashboards.html).
EUSR-01 through EUSR-06 must use the four End user contexts and restricted Business
recipient example as the overview reference. Preserve source/consent, coverage,
basis/currency, exact disclosure and context-bound action rules; use server
calculations rather than mockup money strings. No broader sharing or pack approval.

Current task mapping: [Phase02 draft pack](phase-02/README.md). EUSR references map the existing P2 financial/scope/UI/privacy tasks; P2-26/27 supply shared CLASSIC/MODERN and P2-28–30 the separate provider expansion.
The pack/checklist is prepared, not accepted for execution; further Phase03
documentation is deferred until Phase02 development. Historical future-pack
wording below means final reviewed mapping, not that no draft now exists.

## 1. Placement and scope

Consolidate Personal, Household, Business and Unified behavior in the existing
Phase 2 reconciliation/task mapping. Reuse P1-20 financial source/recipient APIs
and verified P1-21 privacy interfaces when available. This is not a third new
administration track or a duplicate financial engine. Keep [tenant administration](TENANT_ADMINISTRATION_PLAN.md)
and [system administration](SYSTEM_ADMINISTRATION_PLAN.md) separate from end-user
financial authority, even where navigation/components are shared.

EUSR references are **planning slices, not dispatched task IDs**. They map onto
existing proposed P2 work, not extra accepted tasks or manifest/percentage changes.
Reconcile against current accepted source, review the specification/pack and obtain
phase/task execution authorization. Broader household sharing, new recipient
roles, sharing mutation UI and expanded projection fields require their own
approved contracts; the context matrix does not authorize them. Undefined broader
sharing need not block a correctly labeled own-source Household view.

## 2. Reuse and gaps

| Area | Existing substrate | Reconciliation gap |
|---|---|---|
| Contexts | Owner workspace types, same-tenant computed Unified subset, verified BFF/generation | Current permissions per object/action; no inferred family/employee/source access |
| Financial history/review | P1-20 bounded local reads, immutable history, category/purpose revisions and atomic allocation writers | Render current evidence without fetching all history or mutating bank facts |
| Limited shares | ADR-021/022 actual-recipient read/list and exact eight-field projection | No source-Owner resolver, broader category field, sharing editor or implied household grant |
| Analytics | Provisional P2 scope/basis/Money/coverage/metric contracts | Pin eligible financial inputs and exact source/allocated contribution deduplication before totals |
| Privacy/lifecycle | Existing consent and source lifecycle; P1-21 interfaces when verified | Distinguish disconnect/revoke/export/erase, current execution/download scope and restore suppression |
| UI | Existing selector/shell/financial browser and scope invalidation | English context-specific dashboards, states, accessible evidence and authorized subset selection |

## 3. Proposed mapping into the Phase 2 pack

| Reference | Reviewable outcome | Existing proposed P2 mapping / prerequisites |
|---|---|---|
| EUSR-01 | Reconcile context/action/source matrix and permitted evidence | P2-01/02; accepted source/consent/recipient interfaces, explicit coverage and disclosure policies |
| EUSR-02 | Personal overview and source-bound review handoff | P2-03/07/08/13/15/16; exact personal cash/debt/income/spending, data quality and current source write contracts |
| EUSR-03 | Household overview over explicitly permitted records | P2-02/16; own-source view first if wider sharing is unapproved; any shared/joint-source feature requires reviewed grants/identity/deduplication contract |
| EUSR-04 | Business overview with separated source and purpose bases | P2-02/07/08/15/17; entity cash versus business allocations, no deductible/profit assertion; preserve ADR-021/022 recipient surface separately |
| EUSR-05 | Unified same-tenant composition and qualified totals | P2-02/08/15/17; current authorized subset, per-currency and per-basis accounting, no duplicate facts/contributions or hidden-source lookup; writes resolve exact resource scope |
| EUSR-06 | English integrated UI, privacy and verification handoff | P2-22/23/24/38 plus verified lifecycle interfaces; desktop/mobile/accessibility, conflicts, revocation/late-response and real DB/identity/browser/financial regressions |

The P2 identifiers remain provisional until pack reconciliation. Sequence only
where a concrete interface requires it, applying advisory dependencies and
one-task execution policy. Do not reopen completed P1-20 to implement Phase 2,
replace another live agent's work or accept a phase through this mapping.

## 4. Decisions before affected coding

Owner: maintainer and financial-domain/security/UI implementers.

- Exact included contexts/subsets, reporting basis, currency, period, source/metric
  revision, coverage/freshness and missing-data policies; frontend is not a second
  financial calculator and cannot invent eligibility defaults.
- Household joint/private/shared data and editing policy, source identity and
  deduplication. Current Owner-only access remains the baseline until explicitly
  approved grants exist; household relationship is not proof of permission.
- Business source-based versus purpose-based reporting, eligible allocation and
  recipient-projection participation. Keep current eight-field shares unchanged;
  including them in new totals needs explicit provenance/deduplication authority.
- Unified inclusion/exclusion and permitted drill-down for overlapping source,
  attribution and limited-share views; no cross-tenant aggregation or sum of
  account movement and purpose spending.
- Planning-input write authority, optional spending-capacity readiness and any
  shared collaboration model. No ownership transfer, family role enrollment,
  forecast guarantee or new consent purpose is implied.
- Export/erasure/retention and restoration impact for newly derived data; consume
  verified P1-21 contracts without claiming unmerged work is accepted or deployed.

Routine compatible details can be resolved under existing execution policy;
material scope/access/financial/retention changes need the corresponding decision.

## 5. Required future acceptance evidence

These are obligations for implementation, not runtime tests run by this plan.

| Case | Required evidence |
|---|---|
| EUSR-TEST-01 | Personal reads/writes require current source/consent authority; tenant/system admin, workspace membership alone, forged IDs and revoked users cannot bypass it |
| EUSR-TEST-02 | Household members/joint owners cannot infer private sources or hidden counts; permitted shared data and own-source-only coverage stay explicit |
| EUSR-TEST-03 | Business attribution does not expose personal account/full amount/remainder; actual recipient gets exactly ADR-022 fields without Owner dependency, source navigation or editing |
| EUSR-TEST-04 | Unified contains only a permitted same-tenant subset; an unauthorized requested ID fails under existing policy; multi-tenant membership grants no cross-tenant total |
| EUSR-TEST-05 | Exact per-currency/per-basis fixtures count source facts/allocations once; verified joint-source identity and overlaps are handled without heuristic merging or hidden counterpart lookup |
| EUSR-TEST-06 | Cash/debt/credit, transfers/card repayment, refunds/financing, owner-related movements and incomplete history preserve qualified financial meaning; unknown never becomes zero |
| EUSR-TEST-07 | Category/purpose/allocation revisions, conservation and current source/target permission hold; rejected/stale/uncertain saves preserve valid state and never trigger blind replay |
| EUSR-TEST-08 | Role/source/consent/grant changes and both revoke/effect orderings invalidate reads/workers/derived access; tenant/workspace/subset change and late responses cannot restore old data |
| EUSR-TEST-09 | English responsive/keyboard/screen-reader UI covers loading, empty, partial, stale/unknown, denied, conflict and uncertain outcomes with permitted calculation evidence only |
| EUSR-TEST-10 | Existing financial/browser/recipient/privacy regression and real PostgreSQL/identity checks pass at intended source; new derived storage, if any, has supported upgrade/recovery and no revocation resurrection |

## 6. Documentation and release

With implementation, update financial/API/OpenAPI/client, scope/metric and
workspace/consent contracts, derived-data privacy/recovery, UI copy/routes and
task/manifest evidence. Broader disclosure needs a separate reviewed decision,
not an amendment hidden in a dashboard task. Preserve tenant/system roles and
accepted ADRs. Independent phase acceptance, production/provider authorization and
deployment gates remain separate. No live checklist or automation changes here.

## Accepted review choices and future delivery

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) records the maintainer's
ten decisions. Phase02 adds only currently granted business contribution totals,
keeps existing-authority Household and one global principal presentation preference.
Whole-Household family invitations with read/edit arrive in early Phase03 HH-01;
per-account/dashboard restrictions are Phase08 HH-02. Global preference remains
the baseline; optional per-organization overrides are Phase08 PREF-ORG-01.
See the [delivery register](FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md).
