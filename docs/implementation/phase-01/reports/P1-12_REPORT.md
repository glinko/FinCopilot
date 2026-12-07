# P1-12 — Incremental synchronization

Status: completed; implementer_verified under STEP_ACCEPTANCE_POLICY.
Verified implementation/tests: `edfe27f4940a958052c195119fedd8c68c030eb3`.
Continuation selects exactly one full Phase1 task after
explicit P1-11 maintainer acceptance. Base8d16ea82177fde500ea18845ad2358ba8a9c7988,
branch codex/p1-12-incremental-sync. Two untracked user transfer files preserved.
No live implementation claim/competing run found; only root AGENTS applies.

## Audit, dependencies and baseline

Inspected vision, current Phase1 specification1.8/1.9.3/1.23, P1-12 spec/pack/
manifest, execution/step/planning/documentation protocols and report template,
accepted ADR-014/016/017/018/019, closed CR-0001 and P1-10/11 source-bound reports.
P1-10 verified inbox/durable ready hints and P1-11 guarded atomic page execution
are reusable actual interfaces. Nineteen migrations are pinned and unchanged.

Windows baseline `.venv/Scripts/python.exe -m pytest
tests/backend/unit/test_initial_sync.py tests/backend/unit/test_webhook_verification.py -q`:
exit0,53 passed. Native P1-11 product1518d2e has496 units,296 actual PG/broker,
clean/recovery/database-loss evidence; product source before this task matched that
baseline. Later acceptance projection5-case native checks pass at2f2fc71.
Existing main CI preview/history-alert failures remain, not newly passing checks.

Authorized Quiltt Sandbox configuration is separately recorded in the
[provider receipt](../../../providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md).
Finicity/MX/history enabled, separate test Connector, MX enrichment off. No test
bank/Profile linked and no app boundary/provider key/worker activated. Actual
new-upstream E2E remains a follow-up, not a P1-12 prerequisite or fictional pass.

## Plan and reconciliation

Reuse the P1-11 writer, per-page checkpoint/observations/issues/outbox, immutable
source proof, leases and exact normalizers. Append0020 without editing0019 or
any predecessor. Add owner-enrolled immutable-proof polling policies, minimal
idempotent refresh signals and pinned run-to-signal barriers. Generic verified
successful notifications, explicit local refresh and periodic reconciliation
request overlapping all-available reads; no unverified date filter/change cursor.
Concurrent signals remain durable past the current run's captured barrier and
trigger a subsequent pass; an active initial/history import delays, not drops them.

Shared source/configuration cooldown and bounded circuit-breaker state protect
other runs from bypassing Retry-After. Extend only the fixed claim/failure/commit/
pending seams, with revoked private predecessor grants. Fixed source rights apply
at scheduling, every acquisition and commit; stale consent/generation cannot
resume. Terminal/exhausted policy work needs explicit current-owner intervention.

Incremental work gets its own opt-in bounded Celery queue and explicit periodic
poll command. No installed timer/service, public endpoint, automatic vendor refresh,
new SDK/dependency, paid call or infrastructure change. Current Quiltt refresh
mutation remains unsupported; a local refresh rereads available bank data only.

Changed existing facts remain durable reconciliation gaps pending P1-13's actual
identity/order/removal evidence. New facts and all page metadata/checkpoints/outbox
commit atomically; no unstable snapshot deletion or overwritten user decisions.
The polling acknowledgement advances only after a durably complete page traversal;
late acknowledgement/recovery can replay work but cannot skip unpersisted facts.

## Validation, migration and rollback

Required: real PG/broker lost/duplicate/out-of-order notifications, polling without
a webhook, in-flight coalescing/initial-work overlap, restart/lease expiry, failed
page/checkpoint rollback, shared429/circuit cooldown, owner/tenant/principal/consent
negative cases. Native fresh0020 and protected0006 restore/upgrade, unchanged19
pins, regressions and secret/diff checks. Exact commands/results follow when run.
Stop opt-in polling/consumers for rollback; preserve state/history. Additive forward
repair or protected isolated restore, never destructive downgrade/reset.

## Documentation impact and planning

Create incremental/checkpoint/concurrency/recovery contract and extend operations
runbook. Update bank/notification/storage and security privacy/source-cooldown data
handoffs, setup and task coordination. API/client stays unchanged if no HTTP API
changes. No new retention duration, consent purpose, provider right or accepted
ADR is invented. P1-13 handles source revisions/removal, P1-18 outbox delivery,
P1-19 readiness, P1-20 UI, P1-21 privacy/restore, P1-22 global prices/budgets.

Phase0 now16 scoped task acceptances with retained follow-ups; Phase1 twelve
verified closed steps. Approved mandatory denominator is still
unknown, so no50/75-percent milestone/phase acceptance. Phase2/3 specifications
remain provisional; PLAN-02-001/03-001 remain. Reliable re-reading and explicit
gaps must feed later deterministic analytics without implying complete history.
No material plan departure currently required. Stop after this one verified step
or actual decision; do not implement P1-13.

## Intermediate verification

edfe27f native `.venv/bin/python scripts/ci-check.py python` exited0:497 units,
zero unit omissions; source type/lint/format/frozen-lock and repository/infrastructure
checks pass. Windows14 initial/cursor units and102-source Linux-target mypy pass;
initial unused test import was removed before the clean lint rerun. Twelve new
actual integration cases are collected, not yet claimed passed. The strict worker
manifest includes all twelve; ordinary backend has55 exact broker omissions,
which must all execute with zero omissions in the actual worker profile. No skip
is converted into passing evidence. Worker image source hash audit matches edfe27f.

Actual OpenAPI export check exited0; no HTTP schema or generated client change.
New0020 remains unpinned until actual PostgreSQL/recovery verification succeeds.

Actual native worker run atedfe27f4940a958052c195119fedd8c68c030eb3:
`python3 scripts/verify-workers.py` exited0,308 passed in576.82s; strict worker
JUnit308/zero omissions and installed-source audit passed. All twelve new cases
and296 prior cases ran against real restricted PostgreSQL/RabbitMQ/prefork workers.
Nonce-owned test containers/network cleaned; live review unchanged. Protected
diagnostics: deployment-records/p112-workers1.log. Current/clean/protected recovery
verification at the same source is running, not yet claimed passed.

## Delivered components and criterion mapping

New0020 migration adds FORCE-RLS policies/requests/source and provider cooldowns,
fixed Owner enrollment/status/request/stop, current-principal polling and private
wrappers around the accepted page worker seams. incremental_sync.py is the small
internal Owner API; initial_sync.py adds the separate authenticated stream kind.
worker/initial_sync.py adds a dedicated queue/task and opt-in polling command.
No public financial API, direct bank SDK, dependency or infrastructure change.

| Obligation | Actual sourceedfe27f evidence |
|---|---|
| F1-011, P1-12-TEST-001 | Due reconciliation with no webhook imports new available facts idempotently; a fresh pass starts from the beginning |
| F1-010/012 | Old notification times do not order bank facts; changed unordered snapshot stays an explicit gap; page failure leaves barrier/checkpoint safe |
| Event coalescing | Duplicate local intent is one receipt; requests during acquisition stay beyond the captured barrier and trigger another pass; active initial work delays but retains them |
| F1-034/035, P1-12-TEST-002 |37-second Retry-After survives cancellation/new run/different binding; five transient attempts open the bounded shared breaker, close polling and cannot be bypassed by fresh enrollment |
| Recovery/delivery | Real persistent incremental queue, process crash after first page commit/before ACK, redelivery and duplicate ready notification complete without duplicate financial effects |
| F1-029/038, P1-12-TEST-003 | Actual Owner/tenant/principal/private helper/direct-read denials; consent/config/principal revocation before poll has no effect; regrant cannot resume old proof |
| Financial/page invariants | Existing canonical identity/exact money/history/user decisions preserved; late bad metadata rolls back entire page; no snapshot deletion or fictitious completeness |
| Compatibility | Same page writer and schemas reused,19 predecessor pins unchanged, source/API/client/lock boundaries retained; clean/recovery matrix follows |

tests/backend/integration/test_incremental_sync.py exercises the twelve cases;
the probe supports the real incremental consumer. Existing P1-11 simulated-clock
recovery now advances both its per-run and new shared deadlines; assertions and
actual rate limits are retained. The new unit proves an initial cursor cannot
be reused as incremental. CI evidence lists enumerate all55 broker-only ordinary-
backend omissions, with none permitted in the actual worker profile.

New incremental contract and extended sync operations runbook describe the exact
barrier/cursor, stop, cooldown and recovery semantics. Provider storage/inbox,
access, consent, data inventory/retention/threat model and README were updated.
Bank facts/reconciliation, retention/export and priced global usage remain their
existing downstream tasks; no new duration, consent purpose or real-data right.
Actual configured Finicity/MX receipt stays separate from unverified app use.

## Final native database and recovery receipt

The intermediate pending statements above describe earlier checkpoints and are
superseded by these actual results at verified source
`edfe27f4940a958052c195119fedd8c68c030eb3`:

| Command / profile | Environment | Actual result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python` | Existing isolated native Linux verification checkout | Exit0;497 units, lint/type/format/frozen-lock and repository/infrastructure gates pass |
| `python3 scripts/verify-workers.py` | Restricted PostgreSQL, RabbitMQ and actual prefork consumers | Exit0;308 passed, zero omissions; installed source hash audit matches |
| `python3 scripts/verify-backend.py --isolated-only` | Nonce-isolated synthetic PostgreSQL/Redis | Exit0; current253 passed/55 exact broker omissions; clean1 passed; recovery1 passed |
| Protected nonempty0006 backup/restore and upgrade, within backend harness | Separate source and restored databases | Upgraded restored copy to p112_0020; idempotence, owner/ACL fidelity, stable IDs/history/nulls/exact currency totals and runtime RLS pass; original source unchanged |
| Database-loss probes, within backend harness | Only nonce-owned test PostgreSQL stopped | Bounded sanitized readiness503 and liveness200 pass |
| OpenAPI export check | Local existing environment | Exit0; no HTTP schema/client change |

Protected logs on the existing dev VM: `deployment-records/p112-python1.log`,
`p112-workers1.log`, `p112-backend1.log`. All55 ordinary-profile broker omissions
executed in the strict308-case worker profile; they are not substituted for passes.
Harness cleanup removed only its own test containers/network. Nineteen predecessor
migration hashes are unchanged;0020 is now pinned as the twentieth immutable
migration after actual PostgreSQL/restore verification. Format debt is unchanged.

## Completion and next handoff

Close as implementer_verified under STEP_ACCEPTANCE_POLICY: the approved plan is
unchanged, mandatory task checks pass and no unresolved decision remains. This
is delegated step completion, not invented human/independent phase acceptance.
P1-26 remains an independent phase gate. Twelve Phase1 steps are closed; no
unapproved percentage denominator or Phase2 execution authority is inferred.
P1-13 remains pending for a fresh continuation. Its work includes authoritative
source revisions/removals and identity reconciliation; unordered changed facts
currently remain explicit gaps rather than overwriting accepted facts.

No poller, consumer, receiver, vendor subscription or new bank link is activated.
No GitHub push/main merge/Actions or application deployment was performed for
P1-12. Existing runtime remains the separately published P1-10 review/synthetic
release. New Sandbox aggregator configuration is verified separately; actual
Finicity/MX application use and fallback E2E remain FOLLOWUP-QUILTT-MULTI-01.
The committed projection and secret-delta verification receipt will be appended
after committing this metadata, without changing the tested application source.


## Committed metadata and secret verification receipt

Metadata checkpoint `f03f483804cbaf979a42797a0ee1ad54bfb336b1` retains the
verified application/tests/tooling of edfe27f unchanged. Local
`.venv/Scripts/python.exe scripts/check_repository.py --syntax` exited0 (607
text files); `-m pytest tests/repository -q` exited0,99 passed/21 platform-specific
omissions/41 subtests. The native Python gate already covers the Linux versions.
Safe-YAML manifest schema, unique IDs/status/spec/report paths, dependency graph,
Phase0 sixteen scoped completions, Phase1 twelve and P1-13 pending checks pass.
P1-26 independent review remains enabled. All20 migration hashes verify; all19
predecessors and110 legacy-format debt entries remain unchanged.

On the clean committed native checkout, `ci-check.py::check_format` exited0:
90 files formatted,110 unchanged legacy debt,20 immutable migrations.
`ci-check.py::verify_secret_scanner` exited0: the public-hash allowance remains
scoped and adjacent generic/synthetic canaries are detected. Gitleaks8.30.1
`git --config .gitleaks.toml --redact=100 --no-banner
--log-opts=8d16ea82177fde500ea18845ad2358ba8a9c7988..HEAD` with restricted JSON
report exited0, zero new findings. Existing four full-history alerts remain
FOLLOWUP-SECRET-BASELINE-01; this is not a full-history/security-green claim.

`review-sync.generate` plus `ProgressSnapshot.validate_consistency` on the clean
committed native tree passed: Phase0 sixteen scoped acceptances, Phase1 twelve-
step narrative, only approved Phase0 public pack, no Phase1 percentage, P1-12
acceptance bound to edfe27f. Native `-m pytest
 tests/backend/unit/test_progress_snapshot.py -q` exited0,5 passed, zero omissions.
The first disposable verification helper used the wrong dictionary key
`acceptances` instead of actual `acceptance`; it stopped with KeyError after the
successful scanner checks. Correcting that helper (outside tracked source) made
the full final check pass; no application/test/projection assertion was weakened.

This receipt is documentation-only. New source remains local. The live roadmap
publisher follows main and cannot publish these local changes until separately
authorized integration; no live roadmap update is claimed here.


## Subsequent maintainer confirmation and roadmap publication

Maintainer accepted aec8f28 with «Принято»; original tested source remains edfe27f.
The accompanying portal correction published newer development metadata at9003bd3
on2026-12-07 while retaining the P1-10 application/runtime. Current phase is now1,
accepted checkpointP1-12. See the [separate publication receipt](../../review-environment/reports/ROADMAP_PHASE_TRACKING_FIX.md).
Original no-publication statements above describe this task's earlier completion;
this later metadata-only operation is not P1-12 application deployment.
