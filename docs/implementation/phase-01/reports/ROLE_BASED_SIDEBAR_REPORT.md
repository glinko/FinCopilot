# Role-based sidebar — design decision report

## Authority and scope

Date: 2026-12-09. Maintainer explicitly requested a left sidebar listing roles as
expandable groups; administrator sees the role groups and opens their dashboards/
management/analytics tools by clicking, with its own dashboards at the top.

Visual direction recorded as accepted_product_direction. This is design documentation,
not implementation of a frontend component or a grant of extra roles/data authority.
Inherited boundaries: all tenant profiles visible to tenant-admin, narrower staff
profiles filtered, Platform Operator only under separately assigned platform authority.
The model supports all described roles without making tenant-admin a platform superuser.

## Baseline and inspection

- Source `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, branch `codex/p1-16-financial-taxonomy`.
- Worktree `C:\Users\admin\FinCopilot`, Windows/PowerShell.
- Read existing TAD/TAN/admin/access/Design System/roadmap and current customer
  `apps/web/src/lib/navigation.ts`. Existing static customer navigation is not the
  proposed administration/analysis role catalog; no new shell is present in source.
- Read planning/documentation policies. Captured 54 prior artifact/source hashes
  before edits; earlier plans/reports/OPD product decision stay preserved.

## Delivered design

[ROLE_BASED_SIDEBAR](../../../design/ROLE_BASED_SIDEBAR.md) defines the accepted direction,
illustrative hierarchy and NAV-01–08 criteria: admin-first/first-open, dashboards before
own tools, independent multi-expand, role-filtered leaf navigation, active tenant/
profile/breadcrumb, protected platform context, no role mutation/provider action on
expand, safe personal state and revocation/mobile/keyboard behavior.

TAD-17 describes administrator navigation. TAN-01 now uses the same disclosure groups
instead of implying a separate role-switcher that changes authority. Navigation
selects a workspace; assigned roles and tenant selection remain independent. All
authorized admin accounts/transactions are still available under the confirmed
admin bundle without assigning a second transaction role to itself.

Labels/submenus are editable examples, not existing routes or claims that all
analytics destinations are implemented. Unavailable tools are truthful/readiness-gated.
No money writes/exports/AI/paid activation follows from clicking a menu.

## Documentation impact

| Artifact | Action |
|---|---|
| [Sidebar contract](../../../design/ROLE_BASED_SIDEBAR.md) | Create hierarchy, visual direction and eight NAV cases |
| [TAD stories](../../../design/TENANT_ADMIN_USER_STORIES.md) | Version 0.3, add TAD-17; 17 stories/51 criteria |
| [TAN stories](../../../design/TENANT_ANALYST_USER_STORIES.md) | Version 0.2, refine TAN-01; eight stories/24 criteria |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Add role shell under layout/navigation, preserving actual customer sidebar |
| [Admin plan](../TENANT_ADMIN_PLAN.md) | Version 0.6, accepted direction and current TAD count |
| [Access plan](../TENANT_ANALYSIS_ACCESS_PLAN.md) | Version 0.2, common shell versus separate role workspaces |
| [ROADMAP](../../../../ROADMAP.md) | Add visual refinement to existing analysis amendment, no task-state changes |
| [P1-20](../P1-20_API_UI.md) | UI/catalog/session persistence handoff |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | NAV positive/negative/accessibility evidence handoff |
| This report | Scope, baseline, validation and preservation |

Deferred to implementation: typed catalog/route IDs, exact permission/release metadata,
preference schema/API and responsive component tests. Approved hierarchy needs no
repeat product confirmation; concrete incompatible technical decisions follow existing
protocol. No new ADR/access policy needed for visual grouping alone; ADR-021 remains
the separate proposed data-access extension.

## Validation and safety

No code/schema/services/customer data/role grants/deployments changed. Header expand
is presentational and never an authorization operation. Hidden/disabled UI does not
replace API/RLS/source/purpose checks. Old tabs/state cannot resurrect lost authority.

Application/browser/DB tests were **not run** for this documentation task. Temporary
checker verifies UTF-8/links, 17 TAD/51 criteria, eight TAN/24 criteria, NAV-01–08,
cross-links, unchanged manifest/source/customer navigation and nine frozen OPD section
digests, plus unrelated prior hashes.

| Check | Exact command | Result |
|---|---|---|
| Documentation/preservation | `python "$env:TEMP\fincopilot-role-sidebar-docs-check.py"` | Exit 0: 10 UTF-8 documents, 221 relative links/anchors; 17 TAD/51 criteria, eight TAN/24 criteria, NAV8, role/accessibility markers; nine OPD digests preserved, manifest/source/navigation and 46 prior artifacts unchanged |
| Whitespace | `git diff --check -- ROADMAP.md docs/design/DESIGN_SYSTEM.md docs/implementation/phase-01` | Exit 0, no findings |
| Manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`; checker asserts equality |

## Rolling-wave and handoff

Active Phase1 retains 16 verified closed steps/P1-16 with P1-17 next under current
authority. No denominator/percentage/milestone, new task ID or hard edge inferred.
General admin navigation shell aligns with Phase1 UI; N+1 Phase2 plugs in authorized
analytical destinations as ready. N+2 Phase3 financial/tax contracts unchanged.
No need to finish all dashboards before creating the common shell.

Next bounded assignment can refine/build the navigation catalog/component against
current source and granted scope; it does not implement every destination or begin
another phase. Existing one-step/phase/release policy stays in force. Documentation
checks passed; accepted source/task states and prior evidence are preserved.
