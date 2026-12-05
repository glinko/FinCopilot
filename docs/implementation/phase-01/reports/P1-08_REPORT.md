# P1-08 — Scoped provider storage

Subsequent independent outcome: maintainer accepted P1-08 at
`f7dd34ea2c265ff30f9f7227bd50dbff5f59b412`, 2026-12-05, with its recorded
runtime/rights limits. See [acceptance log](../ACCEPTANCE_LOG.md). The original
review checkpoint below is preserved as submitted evidence.

Status: `review`. Invocation: maintainer «Принято. Продолжаем» after P1-03.
Base: `f480e5fdecb85bd97f4eb5a729d59c8abe5132ef`.
Branch: `codex/p1-08-provider-persistence`; one task, no subagents.
Final verified implementation: `9cd6de7426677abea42ad76c336228f0fa5958e0`;
report/status-only changes follow this source. Storage/authorization deliverables
are ready for independent review; no runtime provider activation is claimed.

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

Independent enrichment selects a configuration, with an optional actual source
binding only when one exists. It does not require a fabricated external Profile,
bank connection or account at an enrichment-only processor. Embedded enrichment
must match the actual acquisition binding/configuration; external processing still
requires explicit approval and known-disabled upstream processing. Optional actual
integration provenance is separate from transport/configuration identity.

All new tables FORCE RLS. Configuration/profile metadata is server-only. Scoped
metadata reads require selected tenant, actual source ownership/membership,
active profile/config/namespace, verified binding and existing financial consent.
Runtime has no new DML grants. A fixed source-lock gate reuses current ownership,
consent and namespace locks, pins binding/profile/configuration generations, and supports Mock/synthetic
only. Sandbox write rights are not inferred from Phase0 consent. No gateway change.

Configuration/profile/binding identity and existing proof cannot be relabeled.
Revoked state is terminal. Checkpoint/readiness revisions advance exactly once;
run authorization snapshots cannot be changed. Config disable/re-enable changes
generation so preexisting work cannot resume as if it had current authorization.
New lifecycle mutations emit minimal transactional operator audit events through
the existing audit mechanism. No new admin financial access or raw audit writer.

## Test evidence and checkpoint

First native source `3c998fb`: `uv run --frozen --no-sync python scripts/ci-check.py python`
returned 0: 336 backend units, repository/infrastructure suites, Ruff/format,
strict typing and frozen source/lock checks. Then
`uv run --frozen --no-sync python scripts/verify-backend.py --isolated-only`
returned 0: current 118 passed/20 allowed broker-only skips (138 collected),
clean 1 passed, recovery 1 passed. Protected pg_dump/restore from0006 to p108_0012,
source/owner/ACL/history/null/exact-currency fidelity, database-down readiness503/
liveness200 and nonce-owned cleanup passed. No shared services changed.

Review added lifecycle audit, immutable run snapshots, route-target read checks,
pending→posted external aliases, explicit unknown readiness and exact profile/config
generations. This is why native checks are rerun at final code `43896c0`.
The intermediate source's Linux Python profile returned 0, 336 units passed with
zero skips; PostgreSQL then passed126/20 allowed broker skips plus clean/recovery.
Final source `9cd6de7426677abea42ad76c336228f0fa5958e0` additionally corrects
enrichment-only configuration modeling and adds its no-fake-Profile/no-bank-binding
test. Its Linux Python profile returned0 (336 units, no skips, 72 source files
typed). Final PostgreSQL harness returned0: current127 passed/20 allowed broker
skips (147 cases), clean1 passed, recovery1 passed, protected restore/upgrade,
database-loss503/liveness200 and owned-resource cleanup passed. All19 new P1-08
database cases executed and passed; none was skipped. This final evidence applies
to the code above, not only the earlier checkpoints.

| Command / environment | Exit / observed result |
|---|---|
| Windows `.venv/Scripts/python.exe -m pytest tests/backend/unit -q` | 1: 333 passed, 2 failures (`O_NOFOLLOW`, `fcntl` unavailable), 1 platform skip. No assertions weakened; native profile above passes all336 |
| Windows `.venv/Scripts/python.exe -m ruff check` and `ruff format` on changed Python | 0, clean |
| Windows `.venv/Scripts/python.exe -m mypy --platform linux apps/api/src/fincopilot_api packages/financial-domain/src/fincopilot_financial_domain` | 0, 72 files. Earlier API-only invocation failed with31 domain import/derived typing errors; corrected to prescribed joint source scope |
| Windows `.venv/Scripts/python.exe scripts/export-openapi.py --check` | 0, existing OpenAPI unchanged |
| Windows `.venv/Scripts/python.exe scripts/check_repository.py --syntax` | 0, 513 text files at checkpoint, no heuristic findings |
| Safe-YAML/AST inline validation | 0: Phase0/1 16/26 unique tasks, schema/status/spec/report paths and DAGs; 12 migration revisions, one head p108_0012 |
| New PostgreSQL `test_provider_storage.py` cases via final native current profile | 0, all19 executed/passed: isolated role/RLS/privilege, scope, provenance/history, alias, route, replay/atomicity, audit, coverage, lock/revocation/generation and enrichment-only scenarios |
| `git diff --check` | 0 |

Native receipts: `/tmp/fincopilot-p108-python.log`,
`/tmp/fincopilot-p108-postgres.log`, `/tmp/fincopilot-p108-final-python.log`,
`/tmp/fincopilot-p108-final-postgres.log`; final receipts at source9cd6de7:
`/tmp/fincopilot-p108-reviewed-python.log`, `/tmp/fincopilot-p108-reviewed-postgres.log`
in the existing private verification
environment. Tracked-only bundles transfer no ignored provider credentials.
No hosted Actions, provider requests, shared migrations or deployment launched.

## Acceptance mapping

| Obligation | Evidence / remaining review |
|---|---|
| P1-08-TEST-001 clean/nonempty Phase0 upgrade and recovery | Final real current/clean/recovery harness at9cd6de7 passed, with exact canonical/owner/ACL/history/currency/null preservation |
| P1-08-TEST-002 source-compound refs, privileges, triggers, concurrent revocation | Final19 database cases passed, including config/profile/consent/source lock races, immutable history, re-enable snapshot invalidation and processor without a fake bank Profile |
| P1-08-TEST-003 unauthorized/stale/revoked/cross-tenant | Runtime non-bypass, tenant-admin without Owner, identical actor in another tenant, stale generation, revoked consent/source, direct DML and Sandbox-as-synthetic denials |
| F1-014 amount correction | Existing version/allocation writers unchanged; canonical revision/allocation history preserved by upgrade/restore and financial regression |
| F1-028 multiple currencies | No new money calculation/store; existing exact per-currency facts/totals/nulls preserved by migration/recovery |
| F1-029 consent revoked during sync | Storage-level source/consent locks and denied raw DML; actual new provider late-commit integration belongs to P1-11/12/21/25, not claimed complete here |
| F1-037 permission changes | Current metadata RLS and source snapshot checks deny revoked/foreign/stale contexts; no new authorization cache. Token/session/callback consumers remain P1-04/07/20/21 |
| Documentation/migration/compatibility | Storage/privilege/recovery contract and security inventory updated; no existing application source, API or applied migration changed |
| Independent acceptance | Pending maintainer review at final source; implementation agent does not accept its work |

## Migration and recovery

No applied migration edited, no financial values/UUIDs/history rewritten, no
automatic grant/backfill/merge of provider references. Old sources are retained.
Empty new metadata is safe; consumers must explicitly provision reviewed bindings.
Downgrade fails closed. Use protected restore before adoption or reviewed forward
repair after new history exists; never drop provider history to roll back code.

## Documentation impact assessment

| Trigger | Document / action | State |
|---|---|---|
| New provider storage/privileges/recovery | `docs/architecture/PROVIDER_STORAGE.md`, extension map: entity mapping, exact boundaries, lock order, restore/forward-fix | Done |
| New restricted metadata/audit/control rows | `DATA_CLASSIFICATION.md`, `ACCESS_CONTROL.md`, `CONSENT_MODEL.md`, `DATA_RETENTION.md`, `THREAT_MODEL.md` | Done; no new consent purpose or retention duration |
| P1-03 acceptance and selected P1-08 scope | Acceptance log, historical P1-03 review outcome, ADR-016 accepted design status, manifest, current pack/spec/report | Done |
| Planning/progress/source changes | Roadmap, public metadata, Phase1 reconciliation | Done; no speculative completion percentage |
| API/client/environment/setup | Existing API/client/env/README inspected; no new API, dependency or secret input | No changes needed |
| Consumer financial/processing policies | Finer consent, taxonomy, lifecycle/delete, actual enrichment/delivery/sync algorithms | Deferred to explicit existing owner tasks; no speculative handlers created |

No new cloud store, framework, dependency, orchestrator or security-package work.
Documentation checks passed for the implemented scope. Incident/compliance/setup
documents require no new policy: no jurisdiction, external data flow, service,
credential, dependency or operational exposure was added. Existing provider-rights
and production approval gates remain unchanged.

## Rolling-wave planning and handoff

P1-04 profile lifecycle, P1-10 verified webhook ingestion, P1-11/12 sync/checkpoint
writers, P1-13 cutover reconciliation, P1-15 enrichment, P1-18 delivery, P1-19
readiness and P1-21 lifecycle must implement reviewed writers and semantics.
P1-08 is storage, not an enabled dispatcher or a claim of easy live migration.

Phase1 has three accepted tasks; full-pack denominator/optionality remains
unapproved, so no percentage or 50%/75% milestone is fabricated. Phase2 analytics
and Phase3 business drafts remain provisional; source identity/revision/readiness
handoff is preserved. Existing P0-09/P0-14/P0-15 follow-ups remain separate.
Current accepted count is3; projected count is4 if P1-08 is independently accepted.
PLAN-01-001 and existing P1-DEC consent/retention/provider-rights questions remain
their existing owner decisions, without automatically blocking unrelated work.
No additional phase pack or feature is implemented by this run.

## Known limitations and review outcome

- No active-route pointer, full provider dispatcher, source cutover, token issuer,
  provider mutation, webhook verifier, event delivery or financial ingestion writer.
- Runtime new-table DML stays denied until reviewed task-specific fixed writers
  exist. `provider_lock_source` alone is neither permission nor a persistence API.
- Sealed cursor storage is a schema boundary; actual encryption/key handling is
  P1-12. External-event digests are storage metadata, not signature verification.
- Labels/confidence/schema/model/freshness may be null. No fabricated confidence,
  balance, coverage, price, token or provider capability is introduced.
- P1-21 must implement ordered descendant deletion/export and restore suppression;
  no customer-data retention or erasure guarantee. Trusted maintenance remains
  privileged and separately authorized. No live/customer data used.
- Broker-only scenarios require their separate harness; permitted skips are
  visible, not converted to passes. No broker implementation changed here.

P1-08 stops at review. Maintainer acceptance must identify the final review source;
do not infer it from green tests. Treat p108_0012 as immutable after acceptance
and pin its accepted bytes alongside the migration baseline when recording that
acceptance. No merge, deployment, hosted Actions or second implementation task was
performed by this run. Next proposed task: P1-04 profile lifecycle using this schema.
