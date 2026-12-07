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
