# P2-01 — Repository reconciliation and roadmap decision

## Status and authority

Status: completed. Verified implementation:9aca5c8f692fa98680cd0f701d574fe01626cabf.
Closure route: implementer_verified under
[step policy](../../STEP_ACCEPTANCE_POLICY.md), after actual checks.
The maintainer accepted Phase1/P1-26 at26c49d2364cade12761fc5719c082f5e41da2830,
authorized push/main integration and explicitly assigned P2-01 against the current
plan. Load testing remains deferred. This is authority for this reconciliation;
it is not agent acceptance of Phase2 or automatic execution of the other51 steps.

## Git and environment

Base: ccbeb12c6235449f9d2b1f9380ab41544e23aff3, pushed main after recording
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

## Implemented result and DOC evidence

DOC-01: supplied independent Phase1/P1-26 acceptance at26c49d2 resolves to an
actual Git commit; mainccbeb12 records it. All26 predecessor states/reports and
public acceptance entries are present. Scope/financial code is unchanged from
accepted full P1 tests; runtime remains separately published b055940/0032.

DOC-02: refreshed14 specification reconciliation rows from TBD to actual source
seams, classified reuse/adapt/missing future slices and pinned all52 task specs,
case mappings, global acyclic dependencies and closure reachability of all51
predecessors. P2-25 remains Plaid, P2-52 independent phase closure. Corrected its
stale test anchor #p2-38 to #p2-52; all mapped case IDs are present in their specs.
Removed the stale37-step header and rejected baseline deferral sentence, retaining
ADR-024. Section2.15.4 already matched the accepted baseline and was preserved.
No new ADR or unresolved material decision was needed.

DOC-03: current future register preserves early Phase3 MAIL-01/HH-01/OPS-UI-01,
Phase5 AI, Phase7 production mail and Phase8 advanced household/preferences.
Internal registration L1 versus actual provider/delivery L2 and release L3 remain
separate. Phase3 provisional scope is retained; no phantom pack or external
activation. Existing PLAN-04-001 records the later missing predictive specification.

The exporter now recognizes an explicitly completed phase with all displayed
steps accepted, while mandatory/progress remain null for unapproved denominators.
Tests cover active/unaccepted and completed P2-01, unchanged pending future steps,
visible-only future pack, missing recorded closure and reopened closure/checkpoint.
The existing fail-closed checkpoint guard is preserved. This changes curated
status only, not financial reads, roles, source consent, pricing or provider scope.

## Actual checks

Native existing-host runs use isolated clean source clones and the established
resource lock, synthetic-only code/fixtures, no load/DB/broker/provider workload.

| Check | Source / command | Exit | Actual result |
|---|---|---|---|
| Baseline projection/infrastructure | ccbeb12; pytest progress_snapshot + roadmap_publisher + review_release |0|56 passed,24 subtests |
| Baseline repository | ccbeb12; unittest discover tests/repository |0|165 tests, one disclosed Windows-only omission |
| Full unit |9aca5c8; python -m pytest -q tests/backend/unit |0|853 passed,65.11s, no omissions |
| Release/publisher |9aca5c8; pytest tests/repository/test_roadmap_publisher.py tests/infrastructure/test_review_release.py |0|31 passed,24 subtests,1.88s |
| Repository |9aca5c8; python -m unittest discover -s tests/repository -q |0|165 tests,3.253s, one Windows-only omission |
| Hygiene/syntax |9aca5c8; python scripts/check_repository.py --syntax |0|No errors; binary reference assets excluded from heuristic text scan |
| Actual API equivalence |9aca5c8; python scripts/export-openapi.py --check |0|No OpenAPI/client change |
| Style |9aca5c8; Ruff check and format --check exporter + progress test module |0|Pass |
| DOC/source audit |python deployment-records/p201-verify.py 9aca5c8... |0|DOC-01/02/03 true;52 specs/mappings;51 closure predecessors;32 immutable migrations; source equivalence |

Protected logs/receipt: /srv/fincopilot/deployment-records/p201-*-9aca5c8.*;
operator helper p201-verify.py. API/domain matchfc799d7; UI/client matchfb063a1.
Accepted actual PG/broker531, original genuine restore/OIDC and financial F1-001–040
remain source-bound predecessor evidence, not newly executed tests in this step.
No financial/schema/query/worker interface changed to require those heavy replays.

Retained failures: the first baseline operator attached a .venv symlink before
source export, which correctly rejected it. Correct ordering uses the existing
interpreter and attaches/removes the expected path only for repository checks;
canonical source remains clean. First full units at7b376f5 had852 passes/one new
negative-test failure: reopening the active checkpoint correctly raised ValueError.
The test now asserts that rejection, then uses a still-accepted earlier checkpoint
to inspect incomplete-phase display. The guard was not relaxed; the complete
853-case rerun passes. No failed attempt is relabelled as passing.

## Documentation, limitations and handoff

Specification/reconciliation/README/task/manifest/matrix/ROADMAP/public projection
and roadmap operations note are updated together. All52 IDs, test ownership and
accepted ADR-024/025/026 are retained. No migration/API/client or new store; rollback
reverts exporter/docs and the prior compatible frozen progress pair. Existing app,
source facts, grant/token/consent semantics, services and applied history stay intact.

Performance/1M remains deferred; provider-hosted/commercial/live-business rights,
review privacy activation, repeated-erasure restore and P0 security/CI follow-ups
keep their recorded owners/conditions from P1-26. Missing future analytics models,
coverage proofs, tenant/operations/registration writers are assigned future slices,
not hidden prerequisites or features claimed implemented by this reconciliation.

Current visible count is Phase1 closed26, Phase2 closed1/52; a mandatory denominator
and percentages are unapproved. No50/75-percent milestone is asserted. Phase2 is
reconciled at this source, not independently phase-accepted. Broader Phase3 authoring
and Phase4 predictive detail remain future planning, not this step's extra work.

P2-01 closes under delegated ordinary-step policy because its authorized scope,
actual DOC checks and documentation are complete, with no unresolved material
question. Next task is P2-02 authorized analytics scope/evidence, on a new explicit
invocation. Do not dispatch it in this run. No external credentials/actions are
needed from the maintainer for this completed reconciliation.

## Metadata publication

Final completion-state checks at58d253e passed60 tests/24 subtests in9.40s,
exit0. The frozen101281-byte snapshot has SHA-256
56af3e3a84a34175a73628fae55c16521730528331de43bb09d19710745544ac.
The actual deployed API parsed these bytes and read the published snapshot with
stale=false. Publication succeeded2026-12-09T00:23:24.376278Z (December8,19:23
America/New_York), source58d253e2570f234f7b7dc48a1f22cf95cbc2c8e3.

Observed transition: prior43eec823 Phase1/P1-25 to Phase2/P2-01;26 accepted
Phase1 tasks and completed phase,1 accepted of52 Phase2 tasks,51 pending, both
mandatory percentages null. Only P1-26 and P2-01 advancement was permitted by
the inspected one-off publisher; all other task status/acceptance records stayed
unchanged. Source ancestry, frozen SHA, actual parser/reader, operation/snapshot
locks, protected prior pair, atomic replacement/rollback and normal HTTPS200
were verified. Six healthy container IDs/images/start times and release/deployment
marker hashes compare unchanged. Runtime remains b055940/0032 review/synthetic;
no application deployment, financial read/write, provider/worker/privacy activation
or schedule change.

Protected prior pair/minimal receipt:
/srv/fincopilot/deployment-records/p201-phase-entry-metadata-58d253e2-publication/.
Inspected stdlib-only publisher: deployment-records/p201-metadata-publish.py;
closed log: p201-metadata-publication.log. Its approved delta is explicit and
does not allow a later task to inherit blanket acceptance. Final task-delta
Gitleaks scan and whitespace check pass; no full-history vulnerability/CI claim.
The receipt-only report append does not change the frozen published source.

## Subsequent maintainer confirmation

The maintainer accepted81cc99ffd592f9af2b27a158ba74df024bb9d3f7 and authorized
continuation with parallel agents where feasible. Existing verification and
load deferral remain unchanged; this does not self-accept Phase2 or deploy code.
