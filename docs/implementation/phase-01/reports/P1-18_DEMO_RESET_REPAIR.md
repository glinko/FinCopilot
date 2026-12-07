# P1-18 follow-up — large synthetic demo reset performance repair

Status: in_progress. Explicit maintainer assignment2026-12-07: repair the
large-demo reset timeout and run full regression without increasing SQL timeouts.
One bounded repair, no P1-20. P1-19 separately accepted at17792b5; original focused
and failed full-profile evidence preserved in its report. No phase acceptance,
push/merge/Actions/application deployment or infrastructure change authorized.

## Audit, baseline and plan

Base17792b52a01ec1f5a0ec2709e95bf4f5327cd5ee, clean owned integrated worktree
`C:/Users/admin/.codex/worktrees/p116-history-integration/FinCopilot`, branch
codex/fix-demo-reset-timeout. Original root checkout's design/roadmap/untracked
changes remain untouched. Read root instructions, execution/documentation/
planning protocols, infrastructure policy, accepted CR closure, existing event/
synthetic contracts, source migration0026 and accepted P1-19/previous profiles.
No nested agent instructions. No agents or new infrastructure.

Actual known baseline: accepted-main c7b98a8 fails the maximum24-month
multiple_businesses reset57014,290 passes/64 exact broker omissions398.98s;
118cf97 full backend306/65 skips415.82s and worker371/zero skips562.48s fail the
same case. No passing new full baseline inferred. Existing SQL/600s/900s budgets,
0.50-CPU PostgreSQL and all persona/24-month fixtures stay unchanged.

Plan: profile only nonce-owned synthetic test resources; isolate the slow nested
reset statement/trigger with sanitized diagnostics; add the smallest compatible
repair through additive0028 (27 accepted migrations immutable), preserving exact
deletion scope, atomic rollback, minimal per-record tombstones, subscription
suppression and tenant/Owner/consent controls. Test the failing boundary and
event/revocation/foreign-source negatives, clean/upgrade/protected restore, then
unaltered full Python/web/backend/worker regression. No weaker assertions,
fixture reduction, SQL/session timeout increase or scanner threshold change.
Rollback/forward-fix and actual evidence will be recorded after inspection.

## Documentation and rolling-wave impact

Maintain domain-event/synthetic operation contracts, source-bound repair report,
P1-19 acceptance/log/manifest and roadmap/public curation. No new graph task,
HTTP/OpenAPI/client/environment/dependency/retention change planned.19 closed
steps/26 visible; denominator remains unapproved. HIST-01–07 and PLAN-02/03
remain proposals; P1-21 privacy, P1-22 usage, P1-25/26 final integration/phase gate
retain ownership. No phase promotion or live-data rights inferred.

## Validation and closure

Pending profiling, compatible repair and actual full regression. No fix or
success claimed before execution.
