# P2-01 — Repository reconciliation and roadmap decision

## Status and authority

Status: in_progress. Closure route: implementer_verified under
[step policy](../../STEP_ACCEPTANCE_POLICY.md), after actual checks.
The maintainer accepted Phase1/P1-26 at26c49d2364cade12761fc5719c082f5e41da2830,
authorized push/main integration and explicitly assigned P2-01 against the current
plan. Load testing remains deferred. This is authority for this reconciliation;
it is not agent acceptance of Phase2 or automatic execution of the other51 steps.

## Git and environment

Base: ccbeb12 (resolve full hash in final evidence), pushed main after recording
independent Phase1 acceptance. Branch: codex/p2-01-reconciliation.
Worktree: C:/Users/admin/.codex/worktrees/p201-reconciliation/FinCopilot; clean at
entry. Original dirty user checkout and all other worktrees are preserved.
Runtime remains b055940/schema0032 review/synthetic, not this documentation source.

## Pre-implementation audit and scope

Read actual policies, P2-01/DOC-01–03, current52-step manifest/test matrix,
Phase1 accepted43-item audit/handoff and reports, accepted ADR-024/025/026,
Phase2 specification/reconciliation and the bounded future delivery register.
Closed CR-0001 tenant/source/consent separation remains authoritative.

Reuse canonical financial/domain models, scoped local repositories, protected
interpretations/allocations, readiness, domain events and privacy controls.
Inspect existing API/RLS/consent/provider/UI seams; classify reuse, compatible
adaptation, missing future component or actual conflict. Pin the accepted delta,
verify all52 specs/mappings/dependencies/closure coverage, and consolidate concrete
follow-ups without turning recommended sequencing into artificial blockers.

Observed documentation drift: phase spec still says37 tasks, its reconciliation
matrix is TBD, and an old P2-12 acceptance sentence permits deferral already
rejected by ADR-024. Replace these with source evidence; do not reopen decisions.
The progress exporter marks an uncounted phase in_progress even after explicit
phase acceptance. Adapt only its status projection, preserving unknown denominator
and null percentage; test that visible/pending tasks do not become accepted.

## Plan and validation

1. Record baseline projection/infrastructure/repository checks on Linux and actual
   migration/API fingerprints; do not rerun load or claim a fresh financial suite.
2. Refresh the specification/reconciliation/README and roadmap against the accepted
   implementation; preserve52 IDs, P2-25 Plaid, P2-52 closure and ADR-025/026 scope.
3. Implement the small phase-status projection correction and meaningful transition/
   negative tests; keep source/runtime/provider activation unchanged.
4. Verify DOC-01/02/03, current projection/schema/dependency/test ownership, scoped
   unit/repository/style and source equivalence. Record failures and exact results.
5. Close only P2-01 under the existing delegated step policy if checks pass and no
   unresolved question remains. No P2-02 code, migration or new financial surface.

## Documentation impact and planning horizon

Update this report, task spec/manifest, Phase2 reconciliation/spec/README, ROADMAP,
public curated status and roadmap operations note when affected. Preserve Phase1
acceptance and all historical reports. No new ADR is required for implementing
already accepted scope decisions. This52-step task inventory is not approval of
a mandatory denominator. Phase3 retains its provisional draft with named early
MAIL-01/HH-01/OPS-UI-01 and actual-provider follow-ups; broader authoring remains
deferred. Phase4 remains conceptual in the roadmap: record the missing standalone
predictive specification as a later planning proposal, not a current blocker or
permission to implement it.

## Migration, rollback and boundaries

No schema/API/client/financial/permission/provider contract change. All32 applied
migrations must stay immutable. Reverting the exporter/docs restores prior metadata
behavior; atomic roadmap publication retains its prior valid pair. No service
deployment, financial DB reset, new resource, external/paid send or provider
experiment is part of this step. Existing performance/provider/privacy/security
limits remain visible and constrain only affected uses.

## Evidence

Baseline and final checks pending; no planned command is reported passed.
