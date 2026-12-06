# Maintainer decision: advisory task dependencies

Decision date: 2026-12-05. Authority: explicit maintainer instruction in the
development conversation accepting P0-09 and P0-14 in their current implementation,
requesting recommended dependencies, publication, branch consolidation, CI and P0-16.
Reviewed repository checkpoint: `8ada042` (P0-14 implementation inherited from
`81423d24dc9ebcb18472e9ffdd472118809fe98d`).

## Effective coordination rule

Task dependencies and start dependencies describe recommended sequencing and
interfaces to inspect. They do not automatically prohibit implementation or
review of independent work when a predecessor has open follow-ups, is awaiting
review or has incomplete evidence. Inspect the actual needed interface and proceed
where technically possible; report concrete missing capabilities and affected scope.
Use `blocked` only for an actual obstacle to the assigned work, with its reason
and next action. Accepted tasks with residual work remain `completed`; track the
residual work in their reports and follow-up register. Never turn missing evidence
into a passing result. Explicit maintainer acceptance remains required for completion.

This decision supersedes conflicting task-order/hard-dependency dispatch rules in
AGENTS, execution/planning/documentation protocols, manifests and task specifications.
Existing schema version 1, dependency lists and status vocabulary are retained;
only coordination semantics change. No scheduler or implementation automation is added.

Financial correctness, tenant/source authorization, consent, synthetic-only data,
secret handling and real operational prerequisites still apply. Phase authorization
and deployment remain separate decisions. Scanner severities, thresholds and failed
results remain unchanged. Accepted residual findings are not assertions of safety.

## Acceptance and follow-up

P0-09 acceptance is reaffirmed for existing sandbox evidence only. Further Quiltt,
Plaid and FinGoal research remains FOLLOWUP-P009-01; unavailable provider functions
and commercial/data rights remain unverified.

P0-14 is accepted at the checkpoint above for the current synthetic configuration,
including Debian updates/system-linked Psycopg. Prior `blocked` status is superseded.
FOLLOWUP-P014-01 covers remaining runtime vulnerability findings (last local scan:
61 High matches / 17 CVEs), operator platform support and hosted browser compatibility.
Owner: maintainer/security owner. Revisit during Phase 1 planning and before expanded
exposure, live-provider/customer use or deployment; new critical findings or an actual
security/financial regression require immediate assessment. This does not prevent
P0-15 implementation or the P0-16 evidence review.

P0-15 retains `in_progress`: implementation exists but its report explicitly lists
missing new-demo E2E/clean-setup evidence. No acceptance of P0-15 is inferred from
the question whether it was fully implemented. P0-16 is explicitly assigned and may
collect these gaps into its closure recommendation without a task-order stop.

Publication and all-branch consolidation into main plus branch/main Actions are
authorized. This instruction does not authorize deployment or Phase 1 implementation.

## Publication scope

At `8ada042`, every fetched origin branch and every local branch is an ancestor
of HEAD. Fast-forwarding main to this history consolidates them without duplicate
merge commits or deleting branches. Remote changes must be rechecked before push.

## Subsequent P0-16 acceptance and P1-01 assignment

The maintainer subsequently instructed «P0-16 принят. Поехали дальше» after the
P1-01 next-step proposal. See [record](phase-00/P0-16_ACCEPTANCE.md): P0-16 is
accepted at bfc08ae and the bounded P1-01 source audit is authorized. This supersedes
the earlier statement above that no Phase 1 work was yet authorized. Preserve the
rest of the scope boundaries and actual failed/missing evidence. Explicit assignment
of P1-01 takes precedence over automatic earliest-incomplete-phase selection;
P0-15 follow-ups do not reroute this run or require redundant permission.


## Subsequent step/phase acceptance rule

The maintainer accepted P1-05 at009fec3 and explicitly removed mandatory independent
acceptance of normal Phase1+ steps when there are no questions/departures from the
approved execution plan. STEP_ACCEPTANCE_POLICY.md is authoritative for this
change; independent phase acceptance remains mandatory. This supersedes earlier
per-step review stops without waiving actual checks, source/consent invariants,
material-change decisions, independent phase closure or deployment authorization.


## Subsequent P0-15 maintainer confirmation — 2026-12-06

The maintainer confirms acceptance of the existing P0-15 implementation while
reporting its stale roadmap status. [Current acceptance record](phase-00/P0-15_ACCEPTANCE.md) supersedes
only the current effect of the earlier in_progress/separate-acceptance wording.
Phase0 now16/16 scoped task acceptances; F16-01/02 and failed security/browser
checks remain explicit. No missing check is relabeled passed or new deployment,
phase authority or production readiness inferred. The earlier15/16 record was
correct at its recorded checkpoint; no historical acceptance date is fabricated.
