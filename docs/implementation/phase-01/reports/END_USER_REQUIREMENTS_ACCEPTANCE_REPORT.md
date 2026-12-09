# USR-01–20 product acceptance — report

## Maintainer authority and status

Date: 2026-12-09. Explicit instruction after review: record user stories USR-01–20
and acceptance criteria as agreed product requirements in documentation/roadmap so
the development agent can implement them incrementally.

Recorded **accepted_product** for 20 stories and all 60 criteria. This is user
acceptance, not implementer self-approval. No code/test/phase/deployment completion,
new actual customer-data rights or execution batch is inferred.

## Baseline and preservation

- Source `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, branch `codex/p1-16-financial-taxonomy`.
- Windows/PowerShell, worktree `C:\Users\admin\FinCopilot`.
- Read current USR/OPD decision patterns and relevant planning/documentation/step
  policies, roadmap, Design System and registration/data/privacy/analytics handoffs.
- Captured 57 prior artifact/source hashes outside repository before edits. Earlier
  reports, Modern/admin/analyst/navigation/operator acceptance and source remain preserved.
- Actual Phase1 checkpoint stays P1-16/16 verified closed steps, P1-17 next; no approved
  numerical denominator or phase percentage asserted.

## Accepted record and exact criteria

[END_USER_REQUIREMENTS_ACCEPTANCE](../../../design/END_USER_REQUIREMENTS_ACCEPTANCE.md)
records authority, 20 agreed outcomes, three criteria per story, per-section digests,
U1–U6 handoff and slice DoD. Canonical [stories](../../../design/END_USER_USER_STORIES.md)
version 0.2 now say accepted_product. All 60 criteria were synchronized verbatim to
the latest user-reviewed chat wording; source goals/UX proposals retain the same
meaning and existing financial/security constraints. This is editorial synchronization,
not approval of weakened financial semantics. Original draft report is preserved.

The requirement record assigns AC1–AC3 by bullet order and freezes each canonical
section digest. Future semantic changes need a traceable decision; routine compatible
implementation choices do not require repeat product confirmation.

## Incremental developer handoff

| Slice | Stories / scope | Actual constraints |
|---|---|---|
| U1 | USR-01–04 entry/auth/agreement/onboarding | Reuse identity/tenant/workspace; mock-first delivery, no implicit staff/source grants |
| U2 | USR-05–07/18 bank/accounts/history/lifecycle | Scoped connectors/imports/repair, truthful coverage, separate actual vendor proof |
| U3 | USR-09–12/14 contexts/history/detail/review/allocations | Real source rights, exact Money, confirmed classifications and concurrency |
| U4 | USR-08/13/15/17 dashboards/relationships/presentation | Phase2 common financial engine, transfer matching, Classic first verified slice then Modern |
| U5 | USR-16 recurring planning | Phase2 deterministic obligations/calendar, no advanced forecast guarantee/payment |
| U6 | USR-19/20 plus applicable USR-03/18 | Cross-cutting initial privacy and tested export/deletion/restore, not late-only security |

These labels are not task IDs/manifest edges or authorization to chain execution.
One bounded assigned eligible task at a time; technical/data-rights departures are
resolved where real. Do not ask again for already accepted unchanged user behavior.
Ordinary Phase1+ completion and independent phase/release policy remain unchanged.

## Documentation impact

Policies: DOCUMENTATION_LIFECYCLE, PHASE_PLANNING_PROTOCOL and STEP_ACCEPTANCE_POLICY.

| Artifact | Change |
|---|---|
| [USR source](../../../design/END_USER_USER_STORIES.md) | Version 0.2 accepted status, synchronized 60 criteria, non-draft handoff |
| [Product decision](../../../design/END_USER_REQUIREMENTS_ACCEPTANCE.md) | New authority/scope/stages/DoD/frozen digests |
| [ROADMAP](../../../../ROADMAP.md) | Section 2.7 accepted, U1–U6 and truthful readiness distinctions |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Product agreement versus UI/phase readiness |
| [P1-20](../P1-20_API_UI.md) | Accepted criteria traceability for assigned UI slices |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Applicable AC evidence, honest partial coverage and cross-cutting privacy |
| [Registration](../TENANT_REGISTRATION_PLAN.md) | Accepted client entry/agreement/onboarding and mock-first scope |
| [Phase1 README](../README.md) | Accepted developer handoff without task dispatch/state change |
| [Phase1 spec](../../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) | Accepted product input, reuse/current readiness reconciliation |
| [Phase2 spec](../../../phases/PHASE_02_FINANCIAL_ANALYTICS.md) | Accepted U4/U5 product input, separate pack/phase gates |
| This report | User authority, baseline, changes and actual documentation checks |

Deferred implementation contracts remain with scoped tasks: actual data/identity/
allocation/analytics/privacy APIs, migrations, provider delivery, UI and runbooks.
This is not a deferral of accepted outcomes. Staff analysis legal/provider/consent
conditions, exact source ownership and user privacy remain in force. Phase3 evidence,
Phase4 forecasts, Phase5 Copilot, Phase6 engagement and extra future features are not
accepted automatically through this decision.

## Tests and safety

Only documentation changed. No app/API/schema/migration/manifest, role/consent,
provider call, service, financial record or deployment changed. Application/DB/browser/
provider suites were **not run**. Existing internal tests do not prove the end-user
journey implemented; each future slice must record actual relevant evidence.

Temporary checker outside repository verifies UTF-8/links, 20 USR/60 criteria,
verbatim approved criteria synchronization, 20 accepted frozen section digests,
U1–U6 and cross-cutting privacy, unchanged OPD-17–25 frozen sections, manifest/source
and unrelated prior artifact hashes.

| Check | Exact command | Result |
|---|---|---|
| Documentation/accepted revision | `python "$env:TEMP\fincopilot-end-user-acceptance-docs-check.py"` | Exit 0: 11 UTF-8 documents, 281 relative links/anchors; 20 accepted USR/60 verbatim criteria and frozen section digests, U1–U6/cross-cutting privacy; nine OPD digests preserved, manifest/source/navigation and 48 prior artifacts unchanged |
| Whitespace | `git diff --check -- ROADMAP.md docs/design/DESIGN_SYSTEM.md docs/implementation/phase-01 docs/phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md` | Exit 0, no findings |
| Manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`, checker asserts equality |

## Rolling-wave / outcome

No new accepted implementation count, mandatory denominator, projected/actual phase
percentage or 50%/75% crossing asserted. Current Phase1/P1-17 coordination unchanged.
N+1 Phase2 consumes accepted overview/relationship/analytics/presentation/recurring
requirements while retaining reconciliation/pack/phase gates; N+2 Phase3 financial/
tax semantics remain qualified, without automatic deductibility. No phase promotion.

Requested product requirements and staged handoff recorded; documentation checks
passed. Accepted source/task states and historical evidence remain intact.
Code readiness/customer/provider/live activation are separate from this acceptance.
