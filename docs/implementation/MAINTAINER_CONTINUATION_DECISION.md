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
