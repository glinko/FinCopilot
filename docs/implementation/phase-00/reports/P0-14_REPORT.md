# P0-14 — CI/CD implementation report

## Status and review

Status: in_progress. Independent review and maintainer acceptance pending.
Explicit assignment: continue P0-14 with subagents; prepare Phase1 documentation
separately and automate review-roadmap publication after recorded human acceptance.

## Git and environment

Base: `65043aa87804d7a9e775bf255a5e557f29fd82f5`, branch `codex/p0-14-ci` in
the existing Windows checkout. Two unrelated imported archive files remain untracked
and excluded. No existing tracked user changes. Implementation revision pending.

## Pre-implementation audit

All twelve P0-14 hard dependencies have source-bound independent maintainer
acceptance. P0-11 handoff4ea4c48/sourcee22ea15 and worker validationad5ee42 are
preserved; their acceptance is recorded on main. CR-0001 foundational closure is
accepted; no tenant/source/consent requirements are reopened. Phase0 remains active,
12/16 accepted (75%); P0-09 feasibility is blocked and is not a P0-14 dependency.

No `.github` workflows existed. Existing Make/uv/pnpm commands, real isolated
PostgreSQL/worker harnesses, public snapshot generator and operator locks are reused.
Shared RabbitMQ still used root health CLI; the known startup cookie race was fixed
only in its disposable test overlay. Source fix will preserve the three shared
readiness probes and their bounds. Runtime worker enablement is separately gated.

Read-only GitHub API: private repository, default main, current operator has admin;
Actions enabled. Main branch-protection endpoint returned403: private repository
requires GitHub Pro or visibility change. Neither policy, plan nor visibility was
changed. Existing formatting debt must be recorded rather than rewriting immutable
applied migration history. Baseline checks and exact final results follow below.

## Implementation plan and ownership

- CI subagent owns workflows/check tooling/scanner configuration and CI guide.
- Test subagent owns strict pytest evidence validation and negative regression tests;
  independent review follows source sealing. Heavy VM checks run sequentially.
- Phase1 planning subagent owns only provisional reconciliation and draft pack; this
  separately authorized documentation run does not authorize Phase1 code.
- Root owns metadata publisher, shared healthcheck, roadmap/public projection,
  report/manifest and integration. No acceptance, app deployment, live provider
  processing, branch-protection replacement or persistent development orchestrator.

## Contracts, migrations and rollback

No schema or source-fact changes planned. Metadata publisher must read trusted main
as data using installed accepted code, preserve last valid snapshot on failure,
take operation→snapshot locks, and preserve runtime release/deployment markers.
Read-only repository credential stays on the VM; no provider/prod secrets in PR CI.
Installation/activation requires independent source review. Rollback disables only
the dedicated publisher and restores its saved public snapshot under the same locks.

## Test evidence

Pending actual local, isolated Linux, hosted CI, scanner fault and publication checks.
Unexecuted checks are not passes. Existing Linux-only verification cannot be replaced
by Windows shims. Branch policy403 is a real platform limitation.

## Documentation impact assessment

Policy: `docs/implementation/DOCUMENTATION_LIFECYCLE.md`.

| Trigger | Document | Action / owner |
|---|---|---|
| CI checks/scanners | CI guide, README, CONTRIBUTING | create/update with actual commands and triage |
| Automated public metadata | publisher runbook, review runbook | source/credential/lock/rollback boundaries |
| Shared startup race | WORKERS guide, risk register | source fix evidence; retain rollout gate |
| Coordination/evidence | this report, manifest, Phase0 README/ROADMAP | actual state only |
| 75% planning milestone | Phase1 reconciliation/pack/planning report | separate documentation review; no phase approval |

Required documentation checks pending final diff.

## Rolling-wave planning assessment

Baseline65043aa; actual12/16=75%, projected13/16=81.25% if P0-14 accepted.
PLAN-01-001 is now authorized as a bounded Phase1 documentation run; reconciliation
is provisional until accepted Phase0 closure. PLAN-02-001 receives an N+2 contract
assessment. Phase0 closure, approved reconciled Phase1 pack and explicit execution
authorization remain mandatory. No next implementation task is dispatched.

## Handoff / unresolved work

CI evidence, scanner triage, actual runner availability, independent review,
publisher rehearsal/installation gate and final planning artifacts pending.
No completed status or deployment is claimed.
