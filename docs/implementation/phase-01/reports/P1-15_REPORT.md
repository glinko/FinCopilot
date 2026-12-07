# P1-15 — FinGoal enrichment

Status: in_progress. Explicit continuation after accepted P1-14 main integration
and successful existing review/synthetic deployment. Baseeef4c36, branch
codex/p1-15-fingoal-enrichment; one implementation task, no subagents. User transfer
artifacts and historical branches/worktrees preserved.

## Audit, baseline and plan

P1-11 and P1-13 are implemented/accepted; current bank/source/version and canonical
identity guards are verified atf13a2e569 with529 units/339 real PG/broker cases.
Current task baseline: Windows selected client/sync/provider tests exit0,68 pass.
Reuse fixed Quiltt version/selected FinGoal DTOs, exact bank facts, actual Owner/
consent/Profile inventory proof, append-only route/enrichment storage and outbox.
Bank-only acquisition stays independent of enrichment availability.

Implement a bounded prepare/read/commit service, explicit local embedded-enrichment
route choice, immutable result revisions and scoped history. Recheck current
source, route, canonical/local bank revisions and normalized bank identity before
adopting results. Confirmed transaction aliases may carry original source results
to a canonical transaction only with both source authorities and equal bank facts.
No new direct FinGoal submission, background consumer, public write API or upstream
setting change. Append0023; all22 predecessor migrations remain immutable.

Use only selected category, recurring, tags and provider wrapper time. Confidence,
merchant/model version and unselected fields stay unknown. State completeness is
coverage of selected fields, not proof of the provider's whole processing status.
Profile insights are not requested: their field/rights contract is unverified;
subset-authorized scopes must never obtain Profile-wide behavioral attributes.
P1-16 owns internal taxonomy; this task preserves raw provider evidence and never
overwrites bank facts, allocations or user-confirmed classifications.

Official Quiltt FinGoal guide and GraphQL reference checked2026-12-07. Existing
P1-02 actual owned synthetic experiment verified168 FinGoal records/categories,
144 tagged records and no supplied confidence; recurring remained null. Add opt-in
current selected-schema/contract verification using existing protected Sandbox
configuration; never treat historical/live-unavailable evidence as a fresh pass.

## Documentation/planning

Maintain FINGOAL_ENRICHMENT field/rights and lifecycle contract, provider note,
source/API handoff and task report/manifest. Fourteen steps are closed, no approved
mandatory denominator or phase acceptance inferred. PLAN-02-001/PLAN-03-001 retain
future reconciliation: Phase2 consumes qualified enrichment and P1-16 taxonomy;
no raw tags imply business purpose/deductibility or advertising rights. Current
main Actions quality/PG jobs pass; security history and hosted repository-snapshot
follow-ups remain explicit in the P1-14 publication receipt, outside this step.

## Evidence, closure and handoff

Implementation, required actual SQL/security/contract tests, migration recovery and
final checks pending. No completion, new live enrichment or phase acceptance claimed.
