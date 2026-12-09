# Operator product acceptance and tenant-admin stories — report

## Authority and status

Date: 2026-12-09. Explicit maintainer instruction: record OPD-17–25 and their acceptance criteria as agreed product requirements in documentation/roadmap for staged implementation; move to user stories for tenants.

Recorded **accepted_product** for exactly OPD-17–25, nine goals and 36 criteria from the latest reviewed chat artifact. No implementer self-approval: the acceptance authority is the user instruction. OPD-01–16 retain their prior direction endorsement without new blanket criteria acceptance. New tenant-admin TAD-01–13 are **draft_for_discussion**, not accepted or implemented.

This is product documentation work. It does not assert code/test completion, independent planning/phase acceptance, deployment or authority for actual customer collection. Unchanged accepted behavior needs no repeat product confirmation; only concrete unresolved decisions/departures retain existing gates.

## Baseline and preservation

- Source `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`; branch `codex/p1-16-financial-taxonomy`.
- Worktree `C:\Users\admin\FinCopilot`, Windows/PowerShell.
- Before editing, captured 43 prior artifact/source hashes outside repository. Preserve existing Modern, history/provider/identity/admin/statistics planning and earlier reports.
- Current Phase1 checkpoint P1-16/16 verified closed steps, P1-17 continuation unchanged; no approved denominator or new percentage asserted.
- Read applicable planning/documentation/step policies and relevant admin/stories/statistics/README/roadmap contracts. No new runtime/provider query or implementation baseline tests.

## Product record and staged developer handoff

[Acceptance record](../../../design/OPERATOR_STORIES_17_25_ACCEPTANCE.md) identifies authority, nine agreed outcomes, four criteria per story, content digests and handoff:

| Work package | Product requirements | Evidence/constraints |
|---|---|---|
| W1 | OPD-17/18 pins/saved filters | Personal persistence, fresh authorization, revocation/cache and compatibility |
| W2 | OPD-19/20 assignees/in-progress | Eligible actor, finding identity/version, concurrent updates, audit and real source verification |
| W3 | OPD-21 reminders | Personal due/timezone/cancel, scope/generation rechecks, resolved/escalated/revoked races |
| W4 | OPD-22 plus applicable OPD-25 | Customer population and protected registry counts, quality/privacy-safe period comparison |
| W5 | OPD-23/24/25 | Defined designation/activity metrics, approved collection/rights/retention and protected aggregate releases |

Work packages are not manifest task IDs or an automatic batch. Concrete technical decisions stay local to affected work; independent synthetic/preference/workflow slices need not wait for external email/SMS or full analytics. Current Phase1+ ordinary step closure follows verified checks under the approved scope; no extra review is invented solely for criticality.

Agreed canonical story criteria were synchronized to the latest user-reviewed chat text. Agreed UX proposals were recorded compactly without freezing implementation/pixel layout. Statistics optional catalog research outside those stories, such as future feature-adoption ideas, is not accepted wholesale. Privacy/source/consent invariants remain unchanged; actual customer-data processing still needs its real rights/contract evidence.

## Tenant-admin discussion draft

[TENANT_ADMIN_USER_STORIES](../../../design/TENANT_ADMIN_USER_STORIES.md) starts the requested next discussion with 13 stories and 39 draft criteria. Actor is the organization's administrator, not the platform operator or end customer. Covers own-tenant overview, brand/preview/publish, features/dashboard defaults, methods/enrollment, applicants/members, management team, attention, allowed aggregates and audit.

TAD-09 customer-membership projection and TAD-12 own-tenant statistics authority are explicitly new discussion scope, not rights silently inherited from OPD approval. No cross-tenant data, administrative financial bypass, arbitrary code, secret/inbox access, paid/live activation or global identity directory.

## Documentation impact

Policies: [DOCUMENTATION_LIFECYCLE](../../DOCUMENTATION_LIFECYCLE.md), [PHASE_PLANNING_PROTOCOL](../../PHASE_PLANNING_PROTOCOL.md), [STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md).

| Artifact | Change |
|---|---|
| [Operator stories](../../../design/PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md) | Version 0.3, accepted/draft distinction and exact agreed criteria/UX behavior |
| [Product decision](../../../design/OPERATOR_STORIES_17_25_ACCEPTANCE.md) | New decision, frozen section digests, W1–W5 and slice DoD |
| [Tenant stories](../../../design/TENANT_ADMIN_USER_STORIES.md) | New discussion draft, 13 stories/39 criteria |
| [Admin plan](../TENANT_ADMIN_PLAN.md) | Version 0.4, accepted requirements and next draft handoff |
| [Statistics plan](../TENANT_STATISTICS_PLAN.md) | Version 0.2, accepted product outcomes versus unresolved technical/rights details |
| [ROADMAP](../../../../ROADMAP.md) | Product-acceptance paragraph, W1–W5 and truthful action-register status |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Acceptance/draft links; no false whole-catalog draft/accepted status |
| [Phase1 README](../README.md) | Developer handoff, no repeat approval for unchanged requirements |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Mandatory criteria/evidence traceability per implemented slice |
| This report | Current decision/draft/validation evidence; historical reports unchanged |

Deferred implementation documents remain owned by bounded assignments: actual role/storage/API/collector/schema, reminder worker, data-rights/retention contracts, generated clients and exact integration runbooks. Product requirements are accepted now; this is not a deferral of accepted outcomes. Next tenant story criteria remain open until maintainer discussion.

## Security, tests and rollback

No application/infrastructure code, schema/migration, service, credentials, data collection, notification or manifest state changed. Accepted criteria preserve financial ownership/access/consent, small-group and dedup correctness and real verification. Management status is distinct from actual repair; mocks remain synthetic evidence.

No application/DB/browser/provider suite run for this documentation assignment. A temporary checker verifies UTF-8/links, 25 OPD and 100 criteria, 9 accepted stories/36 criteria with frozen section digests, 13 draft TAD/39 criteria, W1–W5, unchanged manifest/source and unrelated prior artifact hashes.

| Check | Exact command | Result |
|---|---|---|
| Documentation/decision preservation | `python "$env:TEMP\fincopilot-product-acceptance-tenant-docs-check.py"` | Exit 0: 10 UTF-8 documents, 227 relative links/anchors; 25 OPD/100 criteria; nine accepted sections/36 criteria with frozen digests, W1–W5; 13 draft TAD/39 criteria; manifest/source unchanged, 36 prior artifacts unchanged |
| Whitespace | `git diff --check -- ROADMAP.md docs/design/DESIGN_SYSTEM.md docs/implementation/phase-01` | Exit 0, no findings |
| Manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`, checker verifies equality |

Documentation rollback may correct links/reporting, but must not silently erase the maintainer's product decision or recast accepted criteria as draft. New semantic changes need a traceable subsequent decision. No data rollback required. Digests refer to other-document sections, not an invented commit or a self-hash.

## Rolling-wave and outcome

Active Phase1 accepted implementation count/phase denominator unchanged; no milestone crossing claimed. Existing Phase1 admin slices can consume W1–W4, Phase2 remains the guarded analytics/template handoff, N+2 Phase3 financial/tax semantics are unaffected. No phase promotion, auto task batch or extra acceptance gate.

Requested operator requirements are recorded as agreed, ready to serve bounded implementation assignments under the existing protocol. Tenant-admin draft is prepared for the next user discussion. Documentation checks passed; no code implementation or phase/release acceptance is claimed.
