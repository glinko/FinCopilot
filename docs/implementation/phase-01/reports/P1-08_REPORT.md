# P1-08 — Scoped provider storage

Status: `in_progress`. Invocation: maintainer «Принято. Продолжаем» after P1-03.
Base: `f480e5fdecb85bd97f4eb5a729d59c8abe5132ef`.
Branch: `codex/p1-08-provider-persistence`; one task, no subagents.

## Selection, audit and baseline

P1-03 accepted at base. P1-04 needs missing persistent bindings, so P1-08 is the
next technically eligible foundation task; advisory dependencies do not stop
independent work. P1-01 accepted at 17f4119. No other live claim was found in the
working tree; two unrelated root transfer files are preserved untracked.
Read root AGENTS (only applicable instruction file), execution/lifecycle/planning
protocols, vision, roadmap, Phase1 specification/reconciliation/pack, P1-04/08,
P1-01/02/03 evidence, accepted ADR-014/015/016 and closed CR-0001 snapshot.

Baseline Windows: `.venv/Scripts/python.exe -m pytest tests/backend/unit/test_provider_routing.py tests/backend/unit/test_quiltt_client.py -q`
returned 0, 39 passed. Existing native isolated worktree was clean at b7d5f87.
Read-only capacity check: 14GiB free disk, ~3.7GiB available RAM. Existing isolated
test harness is reused; no provisioning, live-stack migration or provider call.

## Reconciliation and scope

Reuse existing accounts/transactions/versions/allocations/classifications/balances,
tenant/source owner checks, consents, worker state and immutable Mock namespaces.
Adapt with additive source keys. Add only missing reviewed ingestion/composition
metadata. Do not duplicate canonical financial stores, invent consent purposes,
retention durations, category rules, or expose profile-wide sessions. Detailed
lifecycle/financial writers remain their consumer tasks, not speculative APIs here.

Implementation: append `p108_0012` after p011_0011. Separate configuration/profile/
source binding, scoped account/transaction references, append-only account route
revisions, sync run/checkpoint, verified inbox metadata, outbox metadata,
source-revision enrichment and readiness primitives. No secret/token/raw financial
payload column. Cursor is bounded sealed bytes; encryption/key lifecycle belongs
to P1-12 and no runtime cursor writer is granted here.

All new tables FORCE RLS. Configuration/profile metadata is server-only. Scoped
metadata reads require selected tenant, actual source ownership/membership,
active profile/config/namespace, verified binding and existing financial consent.
Runtime has no new DML grants. A fixed source-lock gate reuses current ownership,
consent and namespace locks, pins binding generation, and supports Mock/synthetic
only. Sandbox write rights are not inferred from Phase0 consent. No gateway change.

## Checks and review checkpoint

Pending real PostgreSQL migration, isolation, immutable identity/history,
cross-scope FK, duplicate processing, replay and source-revocation tests plus
affected regression suites. Windows Ruff/format and migration mypy passed.
No passing database result is claimed yet. No Actions or deployment launched.

## Migration and recovery

No applied migration edited, no financial values/UUIDs/history rewritten, no
automatic grant/backfill/merge of provider references. Old sources are retained.
Empty new metadata is safe; consumers must explicitly provision reviewed bindings.
Downgrade fails closed. Use protected restore before adoption or reviewed forward
repair after new history exists; never drop provider history to roll back code.

## Documentation impact and planning

Update database/privilege/recovery mapping, security classification/access/retention,
pack/report, source reconciliation, roadmap/public metadata and acceptance log.
P1-04 profile lifecycle, P1-10 verified webhook ingestion, P1-11/12 sync/checkpoint
writers, P1-13 cutover reconciliation, P1-15 enrichment, P1-18 delivery, P1-19
readiness and P1-21 lifecycle must implement reviewed writers and semantics.
P1-08 is storage, not an enabled dispatcher or a claim of easy live migration.

Phase1 has three accepted tasks; full-pack denominator/optionality remains
unapproved, so no percentage or 50%/75% milestone is fabricated. Phase2 analytics
and Phase3 business drafts remain provisional; source identity/revision/readiness
handoff is preserved. Existing P0-09/P0-14/P0-15 follow-ups remain separate.
Final documentation/test/criterion mapping and independent review are pending.
