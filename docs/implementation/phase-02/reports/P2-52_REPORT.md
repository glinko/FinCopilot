# P2-52 · Phase 2 review and handoff

**In progress · 2026-12-21.** No phase acceptance. The maintainer accepted
[P2-24](P2-24_REPORT.md#maintainer-acceptance--2026-12-21) and requested
parallel review while P2-30 remains open. Direct Plaid and load testing
are deferred. This review does not start Phase 3.

## Revisions and release boundary

* Worktree p225-plaid/FinCopilot, branch codex/p2-52-completion-review.
  Independent financial, access and provider inspections pinned d3504a0f.
  Integration b4d864b2 retained main's three audits and recorded acceptance.
  The [main CI](https://github.com/glinko/FinCopilot/actions/runs/50750275920)
  rejected Ruff formatting in tests/backend/integration/test_privacy.py.
  Main 27e586a4 reformatted only that test. Python AST equality and Ruff
  check passed. No changes to runtime sources across these revisions.
* Review deployment on 2026-12-21 used the separate progress publisher.
  Compared 3da163c8 with b4d864b2. Differences were documents, test drivers
  and tests only. The source checkout passed 341 repository checks with
  one platform skip counted in that total. The initial nonblocking lock
  was busy. Retried under both operation and snapshot locks after release.
  Verified the installed reader at b4d864b2, P2-24, 50/52, fresh, unchanged
  release markers and six unchanged services. Public /roadmap returned 200.
  Profile review/synthetic and existing app release review-p225-progress-3da163c
  retained. No new image, schema, access grant or provider activation.
  The later CI-only formatting change leaves the published content intact.
* P2-52 changes only isolated browser checks and review documents. No product
  contract change, new data collection or migration. Revert these tests and
  the related review records together if needed. No rollback of accepted work.

## Mandatory review cases

| ID | Evidence and disposition |
|---|---|
| DOC-01 | [P1-26](../../phase-01/reports/P1-26_REPORT.md) records explicit maintainer acceptance of Phase 1 at 26c49d2364cade12761fc5719c082f5e41da2830. |
| DOC-02 | [Index](P2-52_INDEX.md) and [matrix](../TEST_ACCEPTANCE_MATRIX.md) reconciled. [ADR-024](../../../decisions/ADR-024-phase-02-04-planning-boundary.md), [025](../../../decisions/ADR-025-phase-02-review-decisions.md) and [026](../../../decisions/ADR-026-phase-02-registration-and-tenant-management.md) are accepted. Conservative Safe to Spend belongs to Phase 2. |
| DOC-03 | [Financial handoff](P2-52_FINANCIAL.md) and [identity handoff](P2-52_ACCESS.md) retain MAIL-01, HH-01 and OPS-UI-01 for early Phase 3, Phase 4 forecast separation, Phase 5 AI, Phase 7 production mail and Phase 8 advanced preferences. Reconcile the provisional Phase 3 draft and missing Phase 4 specification before their respective planning approvals. |
| PROV-01, PLD-09 | [Provider review](P2-52_PROVIDERS.md) distinguishes managed read/replay, deferred direct work and missing independent origin and lifecycle proof. PLD-03 and PLD-09 stay unverified. No inference of unsupported configuration. |
| MOD-04 | [Financial review](P2-52_FINANCIAL.md) covers all 36 Owner selections and the limits of Future coverage. [Story ledger](P2-51_STORIES.md) preserves criterion-specific scopes. |
| PRIV-01 | [Privacy review](P2-52_FINANCIAL.md) and [access review](P2-52_ACCESS.md) separate scope erasure, restore, immediate revocation, retention of administrative records and external confirmation. Retain the outstanding hosted lifecycle limits. |
| R2-LEVEL-01, R2-GUARD-01 | [Registration](P2-51_REGISTRATION.md), [management](P2-51_MANAGEMENT.md) and [access review](P2-52_ACCESS.md) cover assigned simulated L0/L1 only. TR-04/05/06/07/21 are future L2. TR-24 is future L3. |
| PHASE-01 | Open. Fifty completed steps, P2-30 and P2-52 in progress. Independent evidence review and explicit phase acceptance at a named revision remain necessary. No automatic next phase. |

## Verification record

A read-only Python audit used yaml.safe_load on phases 0–2 and
graphlib.TopologicalSorter across normal and start dependencies. All 94
nodes resolved without cycles. Matched the case multisets of the 52
specifications against their matrix sections, checked each producer report
and matched completed states with public acceptance records. All 50 recorded
references passed git merge-base --is-ancestor against 27e586a4. The
[index](P2-52_INDEX.md) records the individual paths. The [access review](P2-52_ACCESS.md)
reconciles 104 accepted criteria plus the separate draft population.
Assignment coverage alone does not certify a test result.

The [synthetic regression](P2-24_REPORT.md#regression-on-the-integrated-sources)
and isolated issuer receipts retain their original revisions and limitations.
The [main rerun](https://github.com/glinko/FinCopilot/actions/runs/50750517660)
passed history secret detection and dependency checks but failed the API
image gate with 2 Critical and 79 High findings. No fixed versions were
listed for those 81 findings. Do not treat this as a clean security result
or lower the threshold. Track separately from provider evidence.

## TAA-08 · Paired browser evidence

Local test commit b5fd716dccee5293c5ee4e611509a8b270f5f832. The isolated
ff0aeb5d checkout ran with exactly the two changed browser drivers from
this commit. No application or launcher drift. Reused the same signed-in
principals, tenant, delegation, date range and source scope. Only the
disposable issuer fixture enabled both layouts. No public settings changed.

* Linux python3 scripts/verify-tenant-identity.py --platform-registry via
  the isolated P2-24 launcher with test issuer JVM TieredStopAtLevel=1.
  First paired search run and final extended post-revocation run both
  exited 0. The stack was removed after each run.
* [Staff driver](../../../../apps/web/tests/staff-readiness.mjs) compared
  account and transaction items and rendered fields, including exact
  transaction amounts, across Classic and Modern. Three eligible rows
  for the administrator, one for the specialist. Foreign organization or
  excluded source and customer filters returned 404. Revocation denied
  both. Modern cleared open results on revalidation. Classic refused
  access after switching and reloading. This checks persisted modes,
  not a live switch with results still displayed or live redaction in
  an already open Classic tab.
* pnpm --filter @fincopilot/web exec eslint and prettier --check on
  tests/platform-registry.mjs and tests/staff-readiness.mjs passed.
  node --test tests/browser-contracts/*.test.mjs passed 189 with four
  skips. Python scripts/check_repository.py --syntax, git diff --check
  and local review-sync.generate passed with P2-24 as the last accepted
  checkpoint and 50 closures. Main CI Python and web quality passed
  on 27e586a4. No manual provider request or load run.

## Remaining decisions

Keep P2-30 open for its unconfirmed capabilities. Preserve the separate
[direct backlog](../PLD-DIRECT-01.md), load deferral, image findings and
the historical Unified delay. Before closure, reconcile outstanding
exceptions against the phase definition of done and the current CI results,
then obtain independent phase acceptance at an identified revision. Do
not treat planned L2/L3 work, missing provider proof or an incomplete
security gate as a passing result.
