# P1-18 — Domain Event System

Maintainer acceptance confirmed 2026-12-07: «Принял. Запуш, слей в main,
продолжай 19». Accepted branch tip:
`d31c8d4ecf2057db701a9ad5083a87ce6938afa3`, with verified executable core716c2db
and test revisionb2bc556 as recorded below. Push/main integration and exactly
P1-19 are authorized by this new instruction; deployment is not authorized.
Historical execution and publication evidence below remains unchanged.

Status: completed, implementer_verified at `b2bc55647895e04917238c992531219ad941f80e`. Explicit assignment 2026-12-07. Maintainer accepted P1-17
at `d4f1764ef6350e46d4caf7db499b4f997c928333` in the same invocation.
Base: that revision; branch `codex/p1-18-domain-events`, worktree
`C:/Users/admin/.codex/worktrees/p116-history-integration/FinCopilot`.
Exactly one task; no agents, push, merge, Actions, application deployment,
infrastructure provisioning or provider activation.

## Pre-implementation audit and baseline

Read current AGENTS, vision, execution/lifecycle/planning/step policies, Phase1
§§1.9.3/1.22, task/manifest, accepted CR-0001 closure, accepted tenant/consent
contracts and actual P1-08/10/11/15/16/17 implementations and reports. Existing
provider outbox is transactional but only bound to provider runs; webhook worker
has recoverable leases and restricted opaque notification consumption. Reuse
these boundaries; adapt the existing outbox without replacing legacy rows.
Existing manual Mock finance paths legitimately have no provider binding/run.
Preserve all 25 accepted migrations and source/bank/attribution invariants.

Windows baseline, API/domain from this worktree on PYTHONPATH:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -m pytest -q tests/backend/unit`:
exit1, 602 passed, 2 skipped, 2 platform failures (`os.O_NOFOLLOW`, `fcntl`).
No product failure inferred from unavailable POSIX APIs; the native Linux parity
run remains required. No test skips/assertions/platform guards changed.

## Plan and reconciliation

- Reuse immutable existing outbox; add a versioned, minimal internal envelope,
  source/workspace/purpose/authorization proof and per-aggregate monotonic order.
- Emit at existing database mutation boundaries in the source transaction;
  rollback must also remove the event. No historical backfill or arbitrary
  user-supplied event publisher.
- Add opt-in fixed-purpose receipt subscriptions and fenced durable delivery.
  Dispatch commits bounded leases before broker I/O. Worker gets opaque IDs only,
  checks its principal, current authorization and source revision, and records a
  deduplicated receipt, without financial SELECT/DML or actor impersonation.
- Verify rollback, crash windows, duplicates/reordering, concurrent dispatch,
  lease recovery, source deletion, revoke/regrant and cross-tenant/principal
  substitution on isolated synthetic PostgreSQL/RabbitMQ. Native existing
  600/900s budgets, clean/upgrade/recovery and financial regressions unchanged.
- Maintain DOMAIN_EVENTS schema/replay/consumer contract, runbook and source-bound
  report. No future analytics/AI consumers, public HTTP/UI or live enrollment.

## Documentation and rolling-wave planning

Retain PLAN-P1-HISTORY-001/HIST-01–07, no invented history capability/cadence or
paid submission. P1-19/20 consume database-first source/quality references, not
bank payloads in messages; P1-21 owns production retention/export/erase/restore
suppression; P1-22 owns provider cost budgets. PLAN-02-001 and PLAN-03-001 remain
proposals, no next-phase implementation authority. Current Phase1:17 closed,
26 visible tasks; approved mandatory denominator/progress remains null.
Documentation required: event architecture/runbook, task/report/manifest, roadmap
and phase handoff after verification. Independent P1-26 phase gate preserved.

## Validation, acceptance and handoff

Final source-bound validation and delegated step closure are recorded below; failed candidates remain historical evidence.

Failed candidates preserved, not acceptance evidence: `d113cfb` native quality
exit0/613 units; backend1 exit1/120 passes due a nullable test UUID lacking an
explicit SQL cast. `9e63df8` quality exit0/613 units; backend2 exit1/123 passes,
1 enumerated broker omission: correction event proof captured the old bank head.
Existing finance writers insert history before switching the head. Corrected
emission to use the initial history insert and subsequent current-head update,
with posted/allocation-review transitions in that same transaction. Final native
checks remain required; original25 migrations and all financial writers intact.

`2951799` quality exit0/613 units; backend3 exit1/127 passes,1 enumerated broker
omission: direct operator workspace owner change/restore does not advance the
existing optimistic API version. Added an independent monotonic workspace event
generation, included in the new event proof, rather than weakening the negative
test or changing existing API versions. Protected upgrade comparison requires
the exact initial generation1 while preserving every original workspace field.

`380a6dd` quality exit0/613 units; backend4 exit1/198 passes,43 exact broker
omissions plus teardown error. New task negatives passed, but maximum24-month
demo removal exceeded the unchanged SQL timeout57014; the follow-on cleanup FK
error is not a passing result. Replaced per-transaction DELETE proof/emission
with one statement transition-table insert of exact minimal tombstones; absent
current source authority is represented by NULL proof and terminal suppressed
receipt deliveries. No reset limit/fixture/assertion is relaxed. Added actual
bulk deletion/replay coverage and required CI identities for core event cases.

`716c2db` quality exit0/613 units; backend5 exit0:343 passes/78 exact broker
omissions,444.56s; clean1/2.61s, recovery1/1.26s, protected0026 restore and DB-loss
checks pass. Workers5 exit1/314 passes: the old page-rollback test assumed the
entire outbox was initially empty, ignoring8 legitimate setup domain events.
Changed only that broker test to compare the complete outbox before/after failure
(all fields, both envelope kinds), keeping zero facts/pages/checkpoints and
actual SQL22001 rollback. This is stronger than filtering/removing setup events.
No executable source, migration, harness, other test or timeout changed. Repeat
native quality/full-worker checks at the test revision; retain the unchanged
core backend5 evidence with exact source/test-scope equivalence checks.

Inspection of the existing `run_page` failure path confirms that
`worker.sync_failed` separately commits one terminal run update after page
rollback. Its required `sync.failed` envelope is legitimate, not a leaked bank
write. The final test preserves every pre-existing outbox row byte-for-value,
requires exactly one added version1 control envelope bound to `hint.run_id`, and
still requires zero observations/pages/checkpoints/transactions. It permits no
other new envelope. Executable source and broker-omitted test bodies stay equal
to716c2db; final quality/full broker evidence is required at this test revision.


## Remaining failed test candidate

`19c4e53` quality6 exit0/613 units; workers6 exit1/314 passes,358.13s.
Exact equality correctly exposed the single separately committed `sync.failed`
control event. Final b2bc556 requires this exact run-bound event plus unchanged
prior rows, with no failed-page bank effects. No source/harness/timeout changed.

## Final validation and closure

Verified test revision: `b2bc55647895e04917238c992531219ad941f80e`; executable/migration core716c2db8ec144f4910b1175b3aefb6a2b99a01c4. No implementation changes after this
matrix; closure/publication metadata is committed separately. Closure follows
STEP_ACCEPTANCE_POLICY.md: approved plan retained, no unresolved decision or
deviation. This is implementer verification, not independent phase acceptance.

Native existing isolated VM, fixed common resource lock, pinned CPython3.12/
PostgreSQL/Redis/RabbitMQ test tooling, synthetic records and non-bypass app/worker
roles. Exact commands were invoked sequentially by protected
`/srv/fincopilot/deployment-records/p118-verify5.py` (core backend) and `p118-verify7.py` (final quality/full worker) in
`/srv/fincopilot/p015-verification`; logs `p118-python7-0.log`,
`p118-backend5-0.log`, `p118-workers7-0.log` in that protected directory.

| Command / check | Exit | Actual result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python` | 0 |613 units;117 typed modules; lint/format/repository/contract/guard checks pass;108 old debt files unchanged |
| `python3 scripts/verify-backend.py --isolated-only` at unchanged core716c2db | 0 |343 pass,78 exact broker omissions,444.56s current profile; clean1/2.61s, recovery1/1.26s |
| Protected restore and DB loss in that same backend command | 0 |0006 dump/restore upgrade/idempotence to0026; owner/ACL, stable IDs/history/nulls/exact currency totals and runtime RLS preserved; isolated DB-loss readiness503/liveness200 |
| `python3 scripts/verify-workers.py` | 0 |421 pass,zero omissions,741.07s; actual broker/entrypoint/persistent delivery and existing real crash/retry/revocation regressions; installed source hashes verified |

The backend5 matrix remains applicable: final source/harness/migration blobs equal716c2db; AST comparison proves only the already enumerated broker-only page-rollback test changed, now verified by the full worker profile. No backend rerun at the final test revision is claimed.

P1-18-TEST-001: actual rollback/idempotent source retry, corrected bank-head ordering,
concurrent claim, bounded10-attempt poison handling, expired lease/reclaimed token,
ambiguous publication injection, duplicate/reordered receipts and persistent real
broker startup/repeated delivery. Injection is not described as an OS-level
dispatcher kill; existing full worker crash/restart tests remain executed.
P1-18-TEST-002/003: actual worker principal/DB role, forged tenant/subscription/
event/claim, direct financial/private-table denial, consent/owner/membership/
namespace/principal/subscription change-restore, in-flight receipt-before-revoke
serialization and physical bulk deletion negatives. Source F1-008/010/029/031/035
are covered at the task boundary plus existing integration regressions; no full
production erasure promise is inferred from these tests.

Exactly25 prior migration hashes/financial writers preserved;0026 is pinned only
after verification. No reset/scanner assertion, amount, fixture, deadline or
600/900s aggregate budget weakened. New statement-level deletion capture keeps
the unchanged maximum24-month reset tests. Default-disabled subscriptions, no
financial writer/SELECT grant, raw bank payload, public event producer or actor
impersonation. Receipt scope never grants Accountant access under ADR-021.

## Documentation impact and handoff

| Trigger | Artifact | Disposition |
|---|---|---|
| Versioned envelope, proof, replay and delivery | architecture/DOMAIN_EVENTS.md; development/WORKERS.md | Maintained schema/catalog, fixed receipt scope, operator/replay controls and source-only activation boundaries |
| Shared provider outbox extension | architecture/PROVIDER_STORAGE.md; INITIAL_HISTORY_SYNC.md; providers/FINGOAL_ENRICHMENT.md | Legacy run-bound rows/keys retained; new envelopes do not submit provider calls or duplicate enrichment |
| Additive schema and protected restore |0026, exact initial generation fixture, immutable baseline | Bank facts untouched; forward repair/protected restore only; downgrade deliberately fails |
| Verified step/current planning | task/report/manifest/acceptance log, README/ROADMAP, progress curation |18 closed steps,26 visible, no approved denominator/percentage; actual progress publication recorded separately |
| HTTP/client/environment | Existing interfaces and placeholder examples | No transport/env/dependency change; no speculative endpoints/clients/roles |

Required task documentation checks passed; no new ADR/material decision needed
for this compatible implementation of the approved event foundation. Rolling-wave
assessment:18 verified steps after closure, mandatory denominator unknown;
PLAN-P1-HISTORY-001/HIST-01–07 and proposed PLAN-02/03 preserved. No next-phase
implementation authority inferred. P1-19 remains pending for a fresh invocation:
database-first qualified freshness/coverage/uniqueness/reconciliation. P1-21 owns
production retention/export/erasure/restore suppression of new metadata; P1-22
owns paid usage/budgets. A future consumer must use independently authorized
repositories and actual recipient/purpose checks, not treat a receipt as a grant.

No push/main merge, Actions, application deployment, provider purchase/activation,
new live subscription/scheduler or new infrastructure. Application remains
8e9ca1c/schema p114_0022, review/synthetic; source schema0026 is not deployed.
Independent P1-26 phase review/acceptance remains mandatory. Stop after P1-18.

## Subsequent attention item from P1-19 verification

2026-12-07: the unchanged accepted main c7b98a8 full native profile reproduced
SQL57014 in `test_maximum_24_month_demo_imports_and_resets_for_each_persona[multiple_businesses]`
during `app.demo_reset`,290 pass/64 exact broker omissions before fail-fast,
398.98s. P1-19 source118cf97 full backend and worker profiles reproduce it too;
see [P1-19 evidence](P1-19_REPORT.md). The precise slow statement/root cause is
not yet established. Original successful source-bound P1-18 matrices above remain
historical facts; no acceptance is erased or dependency marked blocked. Accepted
P1-18 now carries this performance follow-up before a0026+ application rollout
and final phase integration. Repair/profiling needs its own bounded assignment;
statement limits, fixtures and assertions remain unchanged. Live review app is
still p114_0022; no0026 rollout was made by this invocation.

The maintainer subsequently assigned this repair after accepting P1-19.
Additive0028 now verifies the authenticated bounded reset under the unchanged
1500ms SQL limit: full current361/79 exact broker omissions and full worker440/
zero skips pass, plus clean/protected restore. Original event/finalizer functions
stay unchanged; source-only repair remains under review and is not deployed.
Separate hosted OIDC enrollment/A/B E2E failure remains; see the complete
[repair evidence](P1-18_DEMO_RESET_REPAIR.md). Historical failed/full successful
P1-18 profiles retain their original revisions/results; no task is reopened.

## Final committed metadata and progress-only publication

Closure metadata revision `4dac044c461651988728d5e6246202f0c8de745c` passed the
native protected `p118-final-check.py b2bc55647895e04917238c992531219ad941f80e`:
exit0; source/core/harness and broker-only AST equivalence; all26 immutable
migration pins (old25 unchanged), unchanged108 debt baseline, schema1 manifest
IDs/paths/DAG,16 foundation/18 Phase1 closures, P1-19 pending, independent P1-26
gate, HIST proposals and null numerical denominator retained. Actual snapshot/
publisher checks:39 pass,12 subtests,4.63s. Unchanged scanner binary/policy/canary
passes; redacted Gitleaks `eef4c36..HEAD` has zero new findings. Local
`python -X utf8 scripts/check_repository.py --syntax` exits0,656 text files,
zero errors; this heuristic is not a security certification.

Progress-only command, exit0:
`/srv/fincopilot/p015-verification/.venv/bin/python
/srv/fincopilot/deployment-records/p118-publish.py
4dac044c461651988728d5e6246202f0c8de745c`.
The first system-`python3` invocation lacked the project module and exited1 at
import before staging/writes; the project-venv invocation above succeeded.

Actual publication2026-12-07T20:12:10.438121Z (15:12 America/New_York), source
`4dac044c461651988728d5e6246202f0c8de745c`, previous
`97f3828af8ce249ee515bf4379f6c34a597c3224`. Current deployed reader:
Phase1/checkpointP1-18,26 visible tasks/18 closures, mandatory/progress null,
stale=false. Canonical `https://fincopilot.rootnode.cv/roadmap/` returns200 with
normal TLS verification. Actual deployed API parsed the staged committed
snapshot before replacement; operation/sync locks, ancestry and rollback guards
were retained. Protected previous pair and minimal receipt:
`/srv/fincopilot/deployment-records/p118-4dac044c-publication/`.

All six review service IDs, image IDs, start times, health and release/deployment
marker hashes are unchanged. No financial DB read/write/migration, application
restart/deployment, worker/provider activation, schedule change or GitHub action.
Application remains the separately recorded8e9ca1c/p114_0022 review/synthetic
release; new source schema0026 is not deployed. Publication/receipt metadata
does not change the verified executable or test revision.
