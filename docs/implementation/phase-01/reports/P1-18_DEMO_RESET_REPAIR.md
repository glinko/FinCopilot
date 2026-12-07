# P1-18 follow-up — large synthetic demo reset performance repair

Status: completed, maintainer_accepted at8008b4a. Reset repair verified; the
historical overall regression retains one OIDC E2E failure. Explicit maintainer assignment2026-12-07: repair the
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

## Profiling and compatible repair

Accepted baseline7597e83 (no executable change) profiled with the existing isolated
backend harness selecting only the failing maximum24-month multiple_businesses
case. Three diagnostic runs are not full regression: target passes34.14s,
fails33.25s/57014, passes31.33s. Only owned test DB role was instrumented using
auto_explain; no timeout/resource increase. Sanitized plans/functions only, no
raw records/parameters copied to reports. Protected reset-profile[2/3].log.

API's actual SQL limit is1500ms, lock1000ms/idle5000ms. One outer demo_reset call
accumulates all RI checks and deletion triggers: measured version deletion
393–490ms, parent deletion495–708ms and other cleanup187ms in one run.633 parent
rows cause633 invocations of each relevant FK checker. Batched tombstones account
for90–200ms, not a solitary missing-index failure. Total wall time varies across
the unchanged0.50-CPU test PostgreSQL budget and crosses the outer1500ms deadline.

0028 adds one fixed128-row internal deletion batch, reusing exactly the original
environment/instance/verified tenant/actor/Owner/registered Mock namespace gates
and locked source roots. The service runs batches and the unchanged legacy
finalizer under one existing savepoint/transaction; no batch commits/retries.
Locks prevent new account/transaction inserts, so each successful batch reduces
a finite remaining set. No dataset/fixture reduction or aggregate/SQL timeout
increase. Original27 migrations and original event/delete/finalizer functions
stay unchanged. Service formatting is required for its changed legacy debt file.

A private forced-RLS marker and deferred completion constraint reject COMMIT
until the finalizer removes the dataset/marker together. Even direct app-role
batch calls cannot commit partial removal. Workers/public receive no EXECUTE;
app receives only fixed batch execution and no table DELETE/marker access.
Markers cannot survive a committed transaction, adding no retained financial
record or new duration/right. Failed finalization restores all bank facts,
minimal tombstones/streams and the dataset through the savepoint. Deferred
constraint failure also aborts direct SQL partial commits. Downgrade fails closed;
use reviewed forward repair/protected restore with a compatible application.

New real PG cases cover direct partial COMMIT denial and actual final-stage SQL
failure after multiple completed batches with a live outer transaction. Existing
six maximum24-month/persona projections, other owner/tenant/unregistered-source
negatives and exact tombstones/suppression cases remain unchanged. Worker profile
now audits installed synthetic.service and explicitly checks missing EXECUTE on
quality/reset/guard functions; two new case identities are mandatory CI evidence.
Local Ruff/mypy121 modules pass; full native evidence remains pending.

## Current full-regression checkpoint

Executable/test revision29cfd54c0dd9855c7f7d3eae9fa313dc57b32bff.
Original complete profiles, not the diagnostic/focused adapter, are invoked
sequentially by `/srv/fincopilot/deployment-records/reset-verify.py` in the existing
isolated checkout; logs reset-{python,web,backend,rabbit,workers,identity,browser}-0.log
in deployment-records. Resource contention retries only, no assertion/failure
retry or deadline increase. Native Python exit0:639 units16.91s,121 typed modules,
121 formatted files and107 unchanged old debt files (the changed synthetic
service is now formatted; baseline mappings unchanged). Web exit0:97 tests,
lint/TypeScript/OpenAPI/client checks and optimized Next build. Full PostgreSQL,
broker/worker and isolated identity/browser profiles are still running/pending;
no result inferred. No source edit after this test revision, only documentation.

Candidate29cfd54 full backend exited1:136 passes/one broker omission,119.95s,
then new direct-partial-commit test received42702 instead of required23514 and
fixture cleanup failed. The batch variable `connections` conflicted with the
implicit whole-row name of app.connections. Renamed all new batch arrays to
v_connection_ids/v_account_ids/v_transaction_ids, consistent with the accepted
finalizer. This is not a passing guard/reset result; the exact23514 expectation
and all fixture/source/timeout limits remain intact. Repeat native Python/full
backend and subsequent profiles on the corrected source. Web97/build/schema
evidence remains applicable only with verified unchanged web/client/API contracts.

Corrected source52fb9322dbf2b352ffb9888732ca2d59fc876181:
native Python exit0,639 units17.71s/121 typed modules/121 formatted files/107
unchanged debt files; full backend exit0,361 passes/79 exact broker omissions
479.59s,440 collected identities, including both new guard/rollback cases and
all unchanged maximum24-month scenarios. Clean1/2.89s and recovery1/1.63s pass;
protected0006→0028 pg_dump/restore/upgrade/idempotence, owner/ACL/stable IDs/history/
nulls/exact currency totals/runtime RLS and isolated readiness503/liveness200 pass.
Original broker cold-start/cookie/three diagnostics exit0. Full worker/identity/
browser profiles remain running/pending; no omissions or final result inferred.

After the initial successful web build only its known generated next-env.d.ts
append appeared in the owned VM checkout. Under the common lock, verified exact
original blob/two references and five Next-generated lines, archived that generated
file privately, then restored only the original blob before source checkout.
No user file/reset/clean was used. Web inputs, API routes/contracts and client
must remain byte-equivalent to tested29cfd54; only SQL variable names changed
before the corrected native backend profile.

Full worker52fb932 exited1,129 passes104.61s: the new ACL introspection by function
name requires schema app USAGE, intentionally unavailable to the worker. This is
a test-query error, not a reason to grant access. Resolve the three function OIDs
through pg_catalog and assert count3/all EXECUTE false, preserving the original
direct runtime denial. No role/schema/function grant changes. Repeat full worker
and native quality at the test revision. Successful full backend/clean/recovery/
restore/rabbit evidence remains source-equivalent: only this enumerated broker-
only test function changes, with no executable API/migration/harness change.

Final full worker source2d240798100d378c8e52c7fbeffc870ded3a9879:
native Python exit0/639 units16.78s,121 typed modules, all guards/lint/format;
full installed-source PostgreSQL/RabbitMQ profile exit0/440 passes,zero skips,
788.97s within the unchanged900s limit. This includes all prior79 broker cases,
new128-row/partial-COMMIT/finalization rollback checks, exact tombstones and
actual worker ACL denial through OID metadata plus direct runtime denial.
Identity/browser profiles are next; no overall all-profile completion yet.

## Final result and actual full regression

Implemented/migration core52fb9322dbf2b352ffb9888732ca2d59fc876181; final
test revision2d240798100d378c8e52c7fbeffc870ded3a9879. The only intervening
test change is the enumerated broker-only ACL query; all API/migration/harness
blobs match52fb932. Web/client/transport inputs match tested29cfd54. Final source
equivalence checks are recorded separately after metadata validation. Failed
candidates/profiles above remain failures, never retrospective passes.

| Command / profile | Exit | Actual result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python` at2d24079 |0|639 units16.78s;121 typed modules; repository/guard/lint/format pass,107 unchanged debt files |
| `.venv/bin/python scripts/ci-check.py web` at29cfd54, unchanged web inputs |0|97 tests; lint/types/OpenAPI/generated client/optimized Next build pass |
| `python3 scripts/verify-backend.py --isolated-only` at52fb932 |0|361 pass/79 exact broker omissions,479.59s;440 collected cases; all six maximum24-month/persona projections and resets pass |
| Clean/recovery/restore/database-loss stages of that backend command |0|Clean1/2.89s; recovery1/1.63s;0006→0028 protected restore/upgrade/idempotence, owner/ACL/stable IDs/history/nulls/exact money/runtime RLS; readiness503/liveness200 |
| `python3 scripts/verify-rabbitmq-health.py` at52fb932 |0|Actual cold broker/cookie ownership/three diagnostic probes pass |
| `python3 scripts/verify-workers.py` at2d24079 |0|440 pass/zero skips788.97s; real DB roles, broker, workers, installed source hash audit, crash/retry/revoke/delivery regressions |
| `python3 scripts/verify-tenant-identity.py` at2d24079 |1|Real isolated OIDC flow fails at explicit synthetic enrollment and A/B selection, generic Error; no all-green identity claim |
| `python3 scripts/verify-tenant-frontend.py` at2d24079 with normal coordinator tool PATH |0|12 Playwright contract-preview cases,1.1m; this uses a synthetic session fixture and is not hosted OIDC evidence |

All complete profiles were executed, not silently replaced by focused selections.
Full worker/identity ran through reset-verify3.py; after identity failure, the
remaining preview ran independently through reset-browser.py with the same tool
PATH. Protected logs reset3-{python,workers,identity}-0.log,
reset2-{backend,rabbit}-0.log, reset-web-0.log and reset4-browser-0.log. Initial
standalone preview invocation without the coordinator's tool PATH failed with a
generic suppressed prerequisite error; configured rerun passes all12 without
source/fixture/test changes. No new browser/identity source changes were made.

The hosted OIDC failure is separate from the repaired reset: its reported step
precedes workspace/financial seeding/reset, and identity/session/tenant/web/harness
inputs are unchanged by this repair. The precise assertion/control failure is
not established from the sanitized generic diagnostic. Do not claim a particular
root cause or baseline success without evidence. Main's earlier hosted CI failure
remains historical, not proof of an identical cause. Next bounded follow-up:
diagnose the synthetic enrollment/A/B E2E control/selection step; no authorization
or consent rule should be loosened to pass it. Owner: maintainer/assigned E2E repair,
before independent phase acceptance or a rollout requiring this identity evidence.

## Scope, safety and documentation review

The canonical reset uses SQL batches containing at most128 rows. All batches
and existing finalization share one atomic savepoint/transaction.
SQL1500ms/lock1000ms/idle5000ms and full600/900s test budgets/resources remain
unchanged. No original27 migration, original event/proof/finalizer function,
source fact, fixture size, money assertion, security grant or scanner threshold
was weakened. New0028 has no direct table DELETE/marker grant to app/worker;
worker EXECUTE is actually false, and partial COMMIT raises required23514.
Finalization failure after multiple batches restores exact source/history/outbox/
stream/dataset fingerprints while the outer transaction remains usable.

Documentation lifecycle: updated synthetic operation contract, domain-event
atomicity handoff, access control and retention/WAL/backup boundaries; task report,
P1-19 acceptance/log/manifest/pin and current README/roadmap/public metadata.
No HTTP/OpenAPI/client/env/dependency change; public endpoint/CLI remains unchanged.
Marker cannot survive logical COMMIT; no physical-erasure claim. Downgrade fails
closed: use a compatible reviewed forward repair or protected restore.0028 is
unpublished and unpinned pending repair review;27 accepted migrations stay pinned.

P1-19 is accepted,19 closed/26 visible, no numerical denominator/phase acceptance.
All HIST proposals and PLAN-02/03 remain. P1-20 is not started; P1-21/22 and
independent P1-25/26 integration/phase handoff retain their scope. No new phase or
task batch. The repair is submitted for review with actual remaining OIDC E2E
failure; no overall all-green-regression/CI claim. No push/merge, Actions,
application/schema deployment, provider operation or new infrastructure.
Live application remains8e9ca1c/schema0022 review/synthetic. Progress-only
publication and final metadata checks, if completed, are recorded below.

Final historical secret scan initially flagged the public prose `fixed128-row`
after the words authenticated service in commit032b093 line193 as generic-api-key
(entropy3.58496). This is the12-character batch-size description written in this
report, not a credential. Rephrased current prose and recorded only that exact
historical finding fingerprint in .gitleaksignore, following its existing reviewed
false-positive convention. No file/rule/commit allowlist or detector/entropy/
scanner threshold change. Actual adjacent generic-key/canary detection remains
required; final scan result is recorded after rerun.

## Final metadata validation and progress-only publication

At committed metadata ddc7da0caa9be5dba2c4368ed2b3dc2424f41c04, exact executable/
migration/test diff against tested2d24079 is empty. Final native checker exited0:
core52fb932 equivalence plus AST proof of only the enumerated broker-only ACL
test change; unchanged web29cfd54 inputs; current OpenAPI check passes. All27
accepted migration digests and baseline mapping entries match; new0028 remains
unpinned for review, and107 unchanged debt files are distinguished from the
newly formatted service. Phase manifests/schema/paths/cycles and P1-19 completion,
P1-20 pending/P1-26 independent gate verified; HIST plan/proposals preserved.
39 progress/publisher tests plus12 subtests pass4.36s. Unchanged pinned scanner/
generic-key/canary controls pass; historical task-delta Gitleaks scan has zero
findings after the single reviewed prose fingerprint (not a full CI/image scan).
Windows repository hygiene exit0/666 text files, no link/syntax/heuristic errors.

Standing progress-only refresh actually completed2026-12-07T23:04:27.565398Z:
source ddc7da0, previous85455ba; Phase1/checkpointP1-19,19 closed/26 visible,
mandatory/progress null, deployed reader stale=false and canonical HTTPS200.
Actual deployed API validated/read the snapshot. All six service IDs/images/
start times and release/deployment markers remain exactly unchanged. Protected
prior snapshot/state and receipt:
`/srv/fincopilot/deployment-records/reset-ddc7da0c-publication/`.
No app migration/deployment;0028 is local source only. Main/origin remain the
previously accepted c7b98a8, with their historical security/hosted CI failures.
Stop at this repair review; remaining OIDC E2E is visible, not a passing check.


## Maintainer acceptance and next bounded assignment

Maintainer accepted reset tip8008b4a2026-12-07 and assigned the remaining OIDC
registration/A/B E2E repair.0028 now pinned; original evidence stays historical.
No deployment/phase approval or P1-20 inferred.
See [OIDC repair](OIDC_TENANT_E2E_REPAIR.md).
