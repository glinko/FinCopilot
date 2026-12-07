# P1-18 — Domain Event System

Status: in_progress. Explicit assignment 2026-12-07. Maintainer accepted P1-17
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

Pending implementation and actual native evidence. No closure claimed.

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
