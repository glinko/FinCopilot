# P1-12 — Incremental synchronization

Status: in_progress. Continuation selects exactly one full Phase1 task after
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
clean/recovery/database-loss evidence; product source remains identical to that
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

Phase0 now16 scoped task acceptances with retained follow-ups; Phase1 eleven,
projected twelve only after verification. Approved mandatory denominator is still
unknown, so no50/75-percent milestone/phase acceptance. Phase2/3 specifications
remain provisional; PLAN-02-001/03-001 remain. Reliable re-reading and explicit
gaps must feed later deterministic analytics without implying complete history.
No material plan departure currently required. Stop after this one verified step
or actual decision; do not implement P1-13.
