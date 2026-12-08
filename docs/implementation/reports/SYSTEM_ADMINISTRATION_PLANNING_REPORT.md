# PLAN-SYSTEM-ADMIN-001 — documentation and planning report

## Status and authority

Date: 2026-12-08 (America/New_York). Maintainer-assigned documentation-only run.
The maintainer requested system-administrator data, actions and limits, with
development planning entirely in English, following the tenant-admin decision.
The role boundary is recorded; technical slices and conditional action controls
remain draft. No implementation, independent plan/phase acceptance or live action
is claimed. Documentation checks passed as recorded below; technical-plan/pack
review and implementation authorization remain pending.

## Git, baseline and audit

Base: `f3d792d42fc0a6e013b6046d7bdeccfa1443b96e`, fetched origin/main at discovery.
Branch: `codex/system-admin-planning`.
Reused clean worktree: `C:/Users/admin/.codex/worktrees/tenant-admin-planning/FinCopilot`.
The original checkout's unrelated local design/roadmap edits and other agents'
implementation branches remain untouched. No unmerged P1-22 work is accepted here.

Inspected current instructions and prior unchanged execution/documentation/planning
policies, ADR-014, accepted CR-0001 closure, vision/roadmap, Phase 2/3 readiness,
tenant-admin scope/plan, telemetry implementation/contract/runbook, access and
incident response, infrastructure boundaries, P1-22 spec and manifest.
Current source has private P0-13 technical telemetry, not a product operations
console or operator mutation API. Tenant roles remain tenant_user/tenant_admin;
the product system role is not a new implemented identity claim or database role.

## Scope, reconciliation and changed artifacts

Create SYSTEM-ADMIN-2026-12-08 and PLAN-SYSTEM-ADMIN-001. Link their role matrix,
English UI and proposed slices from roadmap, Phase 2, UI, access, architecture,
telemetry/incident/runbook and P1-22 planning. Reuse existing closed technical
events and current non-bypass financial authorization. Add no generic command
surface, financial data projection, wildcard tenant permission or public metrics.

P1-22 retains its diagnostic/usage/runbook scope. Its planned continuation reads
the new boundary without inheriting system-console or mutation implementation.
System console, tenant administration and financial dashboards remain distinct.

Markdown only; no code, migration, generated client, manifest state, live progress,
runtime, infrastructure, notifications or automation is changed. Recovery is a
normal documentation revert, with no financial-data or environment mutation.

## Validation evidence

| Check | Command | Result |
|---|---|---|
| Clean baseline hygiene | `python scripts/check_repository.py` at the base before edits | Exit 0; passed; 699 text files, no errors |
| Final whitespace | `git diff --cached --check` | Exit 0; passed |
| Final repository hygiene | `python scripts/check_repository.py` | Exit 0; passed; 702 text files, no errors |
| Local links / English additions / scope coverage | `python ../check-system-admin-docs.py`; task-local read-only checker outside repository | Exit 0; passed; 12 Markdown files, 121 local link targets, no Cyrillic additions; six slices and ten acceptance cases; English wording also inspected |
| Application/database/browser/financial/security suites | Not run | Documentation only; no runtime behavior changed |

These checks are not security certification, hosted CI, deployed console evidence
or successful operational-action tests.

## Documentation impact assessment

| Trigger | Document / action | State / follow-up |
|---|---|---|
| Requested system-role boundary | `docs/product/SYSTEM_ADMINISTRATION.md`: create data/action/restriction matrix and current/future distinction | Recorded role scope; conditional action catalog remains unresolved |
| Development sequencing | System delivery plan, roadmap and Phase 2: create/link proposed console track | Technical pack review/execution pending; no new P1/P2 task IDs |
| Existing observability work | P1-22 spec and observability runbook: link boundary | Reuse diagnostic substrate, do not expand the current task to mutation controls |
| Access/telemetry/incident surfaces | Access controls, telemetry and incident response: add planned-role boundaries | Current private listeners and authority remain unchanged |
| Architecture and UI | Multi-tenant architecture and UI foundation: link separate operations plane and English UI | No new running grants or routes |
| Implementation storage/security impact | Threat/data/retention, operations-grant/API, migration/recovery artifacts | Affected implementation owner must update with each actual slice; obligations retained in plan |
| Durable evidence | This report | Documentation checks passed; no runtime/phase acceptance |

## Rolling-wave assessment

Current main records P1-01 through P1-20 closed, 20/26 visible, with approved
denominator/percentage and independent phase acceptance still unresolved. No
completion count or planning milestone changes here. Phase 2 has a provisional
specification without an approved pack; Phase 3 remains provisional. P1-22 is
pending in main; source in another live branch is not completion evidence.

PLAN-SYSTEM-ADMIN-001 reuses P0-13/P1-22 and proposes a distinct Phase 2 console
track. Conditional operational writes need an explicit catalog and scoped task;
read/incident UI need not wait for undefined controls. Downstream business/AI use
retains the no-administrator-financial-bypass invariant; no Phase 3 financial
semantics change is necessary. No new implementation dispatch or phase approval.

## Handoff

P1-22 implementers should reconcile diagnostics/usage with the new role boundary,
preserving their task scope. The Phase 2 planning owner must pin the then-current
accepted baseline, settle operator-grant/assurance/projection/incident/retention
contracts and map SADM slices into a reviewed pack. Deployment, tenant lifecycle,
paid/external actions and mutations outside an approved catalog remain separate
authorizations. Do not expose mock controls or change the checklist denominator.
