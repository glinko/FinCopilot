# PLAN-END-USER-001 — documentation and planning report

## Status and authority

Date: 2026-12-08 (America/New_York). Maintainer-assigned English documentation and
planning for end-user data/actions/restrictions in Personal, Household, Business
and Unified, following tenant/system administration records. Context boundaries
are consolidated; implementation slices remain draft. No expanded sharing, new
role, implementation, phase acceptance or deployment is claimed. Documentation
checks passed as recorded below; pack review and execution remain pending.

## Git, baseline and reconciliation

Base: `2008b9d72556434a8f26e35aa197c8d0b9922ddc`, fetched origin/main at discovery.
Branch: `codex/end-user-planning`.
Reused clean worktree: `C:/Users/admin/.codex/worktrees/tenant-admin-planning/FinCopilot`.
The original checkout's local design/roadmap drafts and live implementation
worktrees remain untouched. Their unmerged implementation is not adopted here.

Inspected current instructions, unchanged execution/documentation/planning
policies, vision/roadmap and accepted CR-0001 closure, ADR-014/021/022, workspace
API/authorization, source browser, consent/access and tenant/system contracts,
Phase 2 scopes/task mapping and Phase 3 readiness. Existing source implements Owner
workspace types, same-tenant computed Unified scope and P1-20 source/recipient
reads/review; it does not establish general household sharing or full analytics.

Reconciliation found a provisional Phase 2 sentence suggesting category disclosure
in a business share. Accepted ADR-021/022 exclude category and retain an exact
eight-field recipient projection. Narrow that planning language to accepted scope;
future expanded fields need their own decision. Do not edit accepted ADR history
or broaden the current API/SQL grants. This is a compatible correction to a draft.

## Scope, changes and recovery

Create END-USER-2026-12-08 and PLAN-END-USER-001. Cross-link roadmap, Phase 2,
financial browser, workspace API/access, common access/consent, glossary and UI.
Map EUSR slices onto existing proposed P2 tasks rather than inventing a new
execution graph. Keep current Owner/projection exceptions, household ambiguity,
scope/basis/currency and Unified write boundaries visible.

English Markdown only; no schema/source/client, manifest/task state, live checklist,
runtime, financial data, permissions, infrastructure or automation changes.
Recovery is a normal documentation revert, without database reset or migration.

## Validation evidence

| Check | Command | Result |
|---|---|---|
| Baseline repository hygiene | `python scripts/check_repository.py` before edits | Exit 0; passed; 702 text files, no errors |
| Final whitespace | `git diff --cached --check` | Exit 0; passed |
| Final repository hygiene | `python scripts/check_repository.py` | Exit 0; passed; 705 text files, no errors |
| Initial context checker | `python ../check-end-user-docs.py` | Exit 1; checker expected a literal phrase absent from equivalent documented Owner wording; corrected checker to the existing current-Owner phrase |
| Final links / English additions / context and ADR coverage | `python ../check-end-user-docs.py`; task-local read-only checker outside repository | Exit 0; passed; 13 Markdown files, 131 local link targets, no Cyrillic additions; four contexts, exact projection fields, six slices and ten acceptance cases; accepted ADRs unchanged; English wording inspected |
| Runtime/database/browser/financial/security suites | Not run | Documentation only; no runtime behavior changed |

Documentation checks do not establish financial correctness of unimplemented
analytics, production compliance, sharing rights, runtime availability or hosted CI.

## Documentation impact assessment

| Trigger | Document / action | Disposition |
|---|---|---|
| Requested four-context authority matrix | `docs/product/END_USER_ACCESS.md` | Record actions, limits, English UI and current/planned distinction |
| Development mapping | End-user delivery plan, roadmap, Phase 2 | Proposed mapping into existing P2 work; no task/denominator change |
| Provisional disclosure wording versus accepted ADR | Phase 2 scope section | Align with exact ADR-021/022 allowlist; no broader sharing approval |
| Scope/financial/source boundary | Workspace API/access, common access, financial browser and glossary | Cross-link end-user contract without changing historical implementation evidence |
| Consent/privacy | Consent model | Link context distinction; lifecycle execution remains separate |
| UI | UI foundation | English financial context copy and states, no unavailable features enabled |
| Actual derived-data/storage changes | Metric/API/privacy/threat/retention/recovery documentation | Deferred to affected implementation owner; mandatory obligations retained in plan |
| Durable planning evidence | This report | Documentation checks passed; no runtime or phase acceptance |

## Rolling-wave assessment and handoff

Inspected main records P1-01–P1-20 closed, 20/26 visible; approved denominator/
percentage and independent phase acceptance remain unresolved. No milestone or
count changes. Phase 2 is provisional with no approved implementation pack; Phase 3
is provisional. Existing P1-21 branches are not adopted as completed evidence.

The next Phase 2 reconciliation must inspect PLAN-END-USER-001 alongside the
tenant/system plans, resolve source/grant/metric/coverage contracts and map EUSR
references into the reviewed pack. Broader household sharing and new disclosure
fields need their own approved contract before affected code. Business/tax Phase 3
inherits purpose-versus-deductibility separation; predictive/AI stages retain
independent authorization. One correctly scoped task at a time; no phase or
deployment acceptance follows from these documents.
