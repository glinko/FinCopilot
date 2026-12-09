# End-user stories — preparation report

## Authority and status

Date: 2026-12-09. Maintainer requested moving the discussion to end-user stories.
Prepared a client-facing product draft, separate from platform-operator, tenant-admin
and specialist analytical personas. No USR criteria are marked agreed or implemented.

## Baseline and inspection

- Source `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, branch `codex/p1-16-financial-taxonomy`.
- Windows/PowerShell, worktree `C:\Users\admin\FinCopilot`.
- Inspected vision UX/domain/phase sequence, Design System/Modern contracts,
  registration and analysis-access plans, existing story catalogs and current
  documentation/planning policies. No new current runtime/provider verification.
- Captured 55 prior artifact/source hashes outside repository before edits;
  unrelated prior work and accepted OPD section hashes preserved.

## Delivered scope

[END_USER_USER_STORIES](../../../design/END_USER_USER_STORIES.md) contains USR-01–20,
each with a proposal and three observable criteria, 60 total. Covers organization
entry, authentication/recovery, clear analysis agreement, own financial onboarding,
bank/account/usage setup, coverage/freshness, Today/context/history/detail/review,
transfers/refunds, mixed allocation, deterministic analytics/recurring obligations,
Classic/Modern, connection repair/disconnect and data access/export/deletion.

The draft preserves independent source ownership/usage/purpose/access; tenant-admin
and delegated analyst reads are disclosed rather than claiming only the customer
sees records. Basic user navigation does not expose staff role groups. Unknown
balances/coverage, exact Money/currencies, confirmed category precedence, uncertain
duplicate/transfer handling and idempotence retain existing semantics.

Advanced forecasts/Safe to Spend, business evidence/tax review, scoped AI, budgets/
goals/Journey/financial river, advanced notifications/mobile and source-dependent
currency/crypto expansion are future discussion blocks. No current capability or
external provider entitlement is inferred from a story proposal.

## Documentation impact

Policies: [DOCUMENTATION_LIFECYCLE](../../DOCUMENTATION_LIFECYCLE.md),
[PHASE_PLANNING_PROTOCOL](../../PHASE_PLANNING_PROTOCOL.md). Established repository
design documentation is the destination; no separate cloud Page or standalone app.

| Artifact | Action |
|---|---|
| [End-user draft](../../../design/END_USER_USER_STORIES.md) | Create 20 stories/60 criteria, persona and staged scope |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Link client journey and user/staff navigation distinction |
| [ROADMAP](../../../../ROADMAP.md) | New section 2.7 for discussion, no task IDs/approval/activation |
| [P1-20](../P1-20_API_UI.md) | Draft client UX/contract handoff without silently expanding task scope |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Observable end-to-end and invariant traceability in future accepted slices |
| [Registration plan](../TENANT_REGISTRATION_PLAN.md) | Link customer entry/agreement/onboarding/privacy stories |
| This report | Record assignment, baseline, impact and actual checks |

Deferred until discussion and bounded implementation: exact UI/wireframes, route/
capability configuration, source-specific field/coverage evidence, accepted metric/
calendar contracts and real customer legal/provider/retention terms. Existing accepted
source/financial/role/privacy requirements remain authoritative; no new approval
of end-user features is inferred from prior OPD/TAD product discussions.

## Tests, security and rollback

Documentation only. No code/API/schema/migration/manifest, role/consent, messages,
financial records, services or provider configuration changed. Application, DB,
browser and provider/delivery suites were **not run**. Existing internal source/test
evidence does not imply the proposed end-user UI is ready.

Temporary checker verifies UTF-8/relative links, 20 sequential USR IDs/60 criteria,
proposal fields and phase/persona constraints, unchanged code/manifest and unrelated
baseline hashes, plus accepted OPD-17–25 section digests. No documentation check is
reported as financial/authorization integration evidence.

| Check | Exact command | Result |
|---|---|---|
| Documentation/preservation | `python "$env:TEMP\fincopilot-end-user-stories-docs-check.py"` | Exit 0: seven UTF-8 documents, 202 relative links/anchors; 20 USR/60 criteria with proposals and draft/role/phase boundaries; nine OPD digests preserved, manifest/source/navigation and 50 prior artifacts unchanged |
| Whitespace | `git diff --check -- ROADMAP.md docs/design/DESIGN_SYSTEM.md docs/implementation/phase-01` | Exit 0, no findings |
| Manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`, checker asserts equality |

Rollback is revision/removal of the discussion additions without erasing previous
product decisions; no data rollback required. Existing financial-data constraints,
Source Owner/client versus staff analysis authorization and read-only boundaries
remain unchanged.

## Rolling-wave and handoff

Phase1 remains at the P1-16 checkpoint with 16 verified closed steps and P1-17 next;
no mandatory denominator, accepted/projected percentage or milestone change asserted.
Phase1 current contracts cover data/registration/privacy; N+1 Phase2 covers shared
dashboards/deterministic analytics/recurring/calendar/presentation. N+2 Phase3 adds
business evidence without automatic tax deductibility. Later forecasting/AI/engagement
are not pulled into Phase1 by this draft. No new phase pack/manifest/tasks or hard edge.

User can review USR IDs and add priorities/ideas; exact requirements acceptance is
separate from this preparation. Future agents select one actually assigned in-scope
implementation slice, preserve security/financial correctness and document real checks.
Draft and cross-links prepared; documentation checks passed. No implementation
or independent phase/release acceptance claimed.
