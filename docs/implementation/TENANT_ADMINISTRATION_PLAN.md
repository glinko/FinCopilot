# PLAN-TENANT-ADMIN-001 — tenant administration delivery plan

Date: 2026-12-08 (America/New_York)

Status: **Draft delivery plan; product scope approved, implementation not authorized.**

**2026-12-09 reconciliation:** this is the original management-endpoint plan.
The prior absolute exclusion of tenant-admin customer financial access is
superseded for the future staff-read path by [ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md).
Administrator role covers all eligible own-tenant accounts AND transactions,
subject to effective customer agreement/source/purpose rights. Metadata endpoints
remain minimized, no impersonation or source ownership grants. Current delivery
and criterion ownership are in the [Phase2 story map](phase-02/USER_STORY_TASK_MAP.md)
and [analysis plan](phase-02/TENANT_ANALYSIS_ACCESS_PLAN.md). Closed Phase1 and
P2 tasks are not reopened; current runtime capability remains source-bound.

Source decision: [TENANT-ADMIN-2026-12-08](../product/TENANT_ADMINISTRATION.md).
Baseline: main `fc54fd83b2dd0c4229a1d6393d0d4d14a736d328`.
Evidence and documentation impact: [planning report](reports/TENANT_ADMINISTRATION_PLANNING_REPORT.md).

Accepted design input: [English dashboard overview and agent handoff](../design/mockups/README.md),
accepted by the maintainer on 2026-12-08, with [standalone preview](../design/mockups/role-dashboards.html).
TADM-01 through TADM-06 must use the Tenant administrator example for overview,
English copy, minimum data and last-admin/revocation behavior, adapting its local
simulations to real verified APIs. Design acceptance is not pack/execution approval.

Current task mapping: [Phase02 draft pack](phase-02/README.md). TADM-01/02 -> P2-31, TADM-03 -> P2-32, TADM-04 -> P2-33, TADM-05/06 -> P2-34 and P2-23/24.
The pack/checklist is prepared, not accepted for execution; further Phase03
documentation is deferred until Phase02 development. Historical future-pack
wording below means final reviewed mapping, not that no draft now exists.

## 1. Placement and continuation handoff

Plan a separate tenant-administration track during Phase 2 reconciliation,
alongside dashboard work. It reuses Phase 1 identity/session/tenant foundations;
it does not depend on spending algorithms or authorize Phase 2 execution early.
Its UI is separate from P2-16/17 financial dashboards and the P1-22 operations
dashboard. Administrative endpoints must not route through financial Owner
resolvers or expand their privileges.

The identifiers below are **planning slice references**, not dispatched task IDs.
Do not append them to the Phase 1 manifest, renumber P2 tasks or increase the live
progress denominator. During Phase 2 reconciliation, map these slices into a
reviewable pack and obtain the existing pack/execution authorization. Any earlier
implementation needs an explicit scoped assignment and verified prerequisites.
Open unrelated predecessor follow-ups do not automatically prevent independent
work under the maintainer's advisory-dependency rule.

## 2. Reuse and gaps

| Area | Reuse | Missing work / reconciliation |
|---|---|---|
| Identity | Existing immutable OIDC identity, BFF session, selected tenant/generation, CSRF and Origin checks | Recipient binding and invitation acceptance, without email-based enrollment |
| Tenant authority | Existing `tenant_admin` / `tenant_user`, lifecycle versions and verified transaction context | Product administration policy and bounded participant directory |
| Storage | Existing tenant/member/settings roots, FORCE RLS, narrow writers and maintenance audit | Minimal invitation persistence, administration writers/projections and concurrency controls; additive reviewed migrations only |
| Frontend | Current organization selector, scope invalidation, settings shell and generated clients | Administration screens and all English copy; no active control until its API is verified |
| Financial isolation | ADR-014, source/Owner/consent gates, ADR-021/022 narrow recipient gates; explicit ADR-027 staff authorization | No unauthorized access widening from management mutations; scoped staff delegation is verified separately and never changes ownership or customer consent |
| Operations | Existing sanitized telemetry/audit conventions | Separate tenant administration audit projection and retention contract; no financial labels or operator-feed disclosure |

## 3. Proposed implementation slices

| Reference | Reviewable outcome | Technical prerequisites and evidence |
|---|---|---|
| TADM-01 | Reconcile authority, lifecycle and API/data contracts against current main | Pin accepted source; map TENANT-ADMIN-2026-12-08 requirements; settle section 4; prepare safe migrations, test plan, rollback/forward-fix and pack |
| TADM-02 | Tenant participant directory and role/participation management | TADM-01 contracts; bounded reads, narrow writers, version conflicts, last-admin concurrency protection, revocation and minimal atomic audit |
| TADM-03 | Invitation lifecycle and explicit recipient acceptance | TADM-01 and role/participation writer interfaces; safe delivery adapter, token lifecycle, verified recipient binding, quotas and accept/cancel/resend races |
| TADM-04 | Safe organization settings and administrative history | TADM-01 contracts plus real TADM-02/03 event interfaces for their history; validated allowlist, versioned edits, tenant-scoped audit projection and data minimization |
| TADM-05 | Tenant administration overview and management screens | Verified APIs for the displayed capability; generated clients, current tenant/admin gating, English copy, accessible responsive states and scope invalidation |
| TADM-06 | Integrated synthetic verification and handoff | Intended slice revisions; real PostgreSQL, browser/identity and regression evidence; reviewed migration/recovery and documentation, no phase self-acceptance |

Dependencies describe concrete interface needs. They recommend sequencing and do
not turn every unfinished earlier slice into a blanket gate. Each authorized run
still implements one bounded task and records current evidence.

## 4. Technical decisions to settle before affected coding

The role's product scope is approved; these details remain draft design work owned
by the maintainer and the relevant security/identity implementation owner:

- Directory contact fields, search restrictions and audit projection field allowlist;
  do not assume permission to expose personal email, login history or other tenants.
- Invitation expiry, quotas, resend limits, delivery method and token/key storage.
  Start with isolated synthetic capture; no paid service or external email delivery
  is selected or authorized by this plan.
- Verified-recipient identity binding, invitation acceptance without an already
  selected membership, issuer demotion and existing/inactive-member behavior.
  No global role claim or arbitrary tenant selection may substitute for the proof.
- Exact role-change/self-management rules, last-admin protection, safe membership
  lifecycle transitions and conflict handling when independent Owner/offboarding
  workflows are needed. Do not invent automatic ownership transfer.
- Administrative audit/retention, removal versus deactivation, invitation cleanup,
  backup implications and recovery authority. Keep historical identity/references
  without promising physical erasure.
- Concrete routes, schema fields and migration IDs after inspection of the actual
  implementation. Generate clients from implemented OpenAPI, not this proposal.

Routine compatible choices may be resolved under existing execution policy;
material departures from the approved scope need the corresponding decision.

## 5. Required verification catalog

These are future acceptance obligations, **not tests executed by this planning run**.

| Case | Required evidence |
|---|---|
| TADM-TEST-01 | Same-tenant active admin can use exactly its administration capabilities; tenant_user, revoked admin, anonymous and cross-tenant actor are denied for lists, objects, counts and writes |
| TADM-TEST-02 | Actor without effective ADR-027 staff-read authority (role + customer agreement + source/purpose rights) cannot read customer finances or indirect counts; membership/settings never expose private source/consent inventories or exports. An eligible tenant administrator has account AND transaction scope by role, without an extra analyst grant |
| TADM-TEST-03 | Self-demotion, deactivation and concurrent removal/demotion cannot leave a tenant without an active administrator; rejected changes preserve state |
| TADM-TEST-04 | Invitation substitution, replay, wrong recipient/tenant, expiry, canceled/replaced token, lost issuer authority and concurrent acceptance fail safely; no identity or membership enumeration |
| TADM-TEST-05 | Membership/role loss serializes with in-flight requests; current session/worker/source authorization and late-response/cache invalidation hold; no automatic finance transfer/deletion |
| TADM-TEST-06 | Settings reject unknown/unsafe content and credential/feature escalation; concurrent revision conflicts preserve valid state |
| TADM-TEST-07 | RLS and direct-writer privilege negatives run on real PostgreSQL; administration audit has actual attribution and tenant scope without tokens, financial data or broad user-security/operator events |
| TADM-TEST-08 | Clean installation, supported nonempty upgrade and recovery preserve financial facts, exact currencies, IDs, consent and ownership; rollback/forward-fix is documented and verified |
| TADM-TEST-09 | English desktop/mobile UI covers loading, empty, stale, denied, errors, conflicts, keyboard/focus and tenant/role/session change with no stale-data restoration |
| TADM-TEST-10 | Existing financial browser, narrow recipient projection, tenant switching, financial/security and privacy regressions pass for the intended revision |

## 6. Documentation and release gates

With implementation, update tenant API/OpenAPI/client contracts, architecture,
access controls, threat model, data classification/retention, migrations/recovery,
UI routes, task reports and approved manifest evidence together. No accepted ADR
is silently superseded. Independent phase acceptance and separate deployment
authorization remain mandatory. This plan changes neither application runtime nor
public checklist counts.

## Accepted Phase02 review choices

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) selects captured
invitation delivery and membership deactivation/reactivation only. Permanent
membership removal, identity deletion and automatic financial ownership transfer
are outside Phase02. Enrollment and source/consent remain separate.
Early Phase03 MAIL-01 configures authorized delivery using rootnode.cv; Phase07
MAIL-02 transitions to the approved production domain. HH-01 financial invitations
are separate from tenant membership invitations. See the
[delivery register](FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md).

## Phase02 registration/management planning amendment

ADR-026 adds P2-38/48–51 platform management/publication/presets as distinct work. P2-31–34 retain own-tenant members/captured invitations/basic settings and financial isolation. Public customer enrollment is P2-41; new first-admin bootstrap is P2-48, not a visitor calling private membership CRUD.

See [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.
