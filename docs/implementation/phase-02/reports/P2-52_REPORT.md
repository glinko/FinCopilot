# P2-52 · Phase 2 review and handoff

**Review · 2026-12-21.** No phase acceptance. The maintainer accepted
[P2-24](P2-24_REPORT.md#maintainer-acceptance--2026-12-21) and requested
parallel review, then accepted P2-30 at d91bb9ea for observed results. Direct Plaid and load testing
move to Phase 3 under the [reconciliation](../../../phases/PHASE_02_RECONCILIATION.md#phase-2-exit-scope--2026-12-21). This review does not start Phase 3.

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
| PHASE-01 | Open. Fifty-one completed steps and P2-52 in review. Independent evidence review and explicit phase acceptance at a named revision remain necessary. No automatic next phase. |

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

## Earlier decisions before P2-30 acceptance

P2-30 was open at the initial review. Preserve the separate
[direct backlog](../PLD-DIRECT-01.md), load deferral, image findings and
the historical Unified delay. Before closure, reconcile outstanding
exceptions against the phase definition of done and the current CI results,
then obtain independent phase acceptance at an identified revision. Do
not treat planned L2/L3 work, missing provider proof or an incomplete
security gate as a passing result.

## Exit assessment · 2026-12-21

Three independent source reviews of e0c0ddb164c903f20bc4d467972b36c94df4245b
covered finance, access and provider evidence. No new mandatory financial,
identity or internal authorization defect was reported. The P2-24
regression remains bounded by its recorded scopes. The Linux repository
suite on e0c0ddb1 ran 341 tests with one skip. Both staff drivers matched
the files exercised on the isolated VM byte for byte.

### Checklist cross-reference

Numbers follow the original 53 items in [§2.26](../../../phases/PHASE_02_FINANCIAL_ANALYTICS.md#226-definition-of-done)
in source order. The [index](P2-52_INDEX.md) links each step to its report.

| Items | Evidence and disposition |
|---|---|
| 1–3, 48 | P2-01, predecessor acceptance and DOC-01/02 above. No changes to Phase 1 acceptance. |
| 4, 37, 41, 47 | Open for CI disposition, and independent acceptance of this handoff. |
| 5–17 | P2-02–09 and [financial review](P2-52_FINANCIAL.md). Exact money, scope, identity, transfers, debt, refunds, attribution and observed comparisons. |
| 18–26 | P2-10–14 and P2-20. Recurrence, commitments, conservative liquidity and deterministic insights retain incomplete-input and revision rules. |
| 27–32, 36, 42–43 | P2-15–21, P2-24 and P2-27. Recipient limits and both Owner presentations. Retain the Future and accessibility boundaries in the financial review. |
| 33–35, 39 | P2-22, P2-24 and [access review](P2-52_ACCESS.md). Synthetic fixtures, consent, source authorization and protected restore. External lifecycle evidence is separately outstanding. |
| 38 | P2-23 observability and protocol retained. Measurement transferred to Phase 3. |
| 40, 44 | [Route matrix](P2-52_PROVIDERS.md) and [P2-30](P2-30_REPORT.md). Managed Plaid is scoped, direct work transferred, MX and Finicity accepted within the observed scope. Outstanding hosted proofs move to Phase 3. |
| 45–46, 49–53 | P2-31–51, [story ledger](P2-51_STORIES.md), registration and management matrices and TAA-08 above. Preserve actual L0/L1 boundaries and future L2/L3. |

### Final GitHub checks inspected

[Main b3e3d500](https://github.com/glinko/FinCopilot/actions/runs/50818558453)
differs from [27e586a4](https://github.com/glinko/FinCopilot/actions/runs/50750517660)
only in six documentation files. Neither run includes the local P2-52 test
changes. Inspected both via gh run view, job logs and check annotations.

* Quality and isolated OIDC/browser passed in both runs. Secret history
  and dependency audits passed. The API image gate failed in both, with
  2 Critical and 79 High findings. No fixed versions were listed in the
  latest summary. This does not prove absence of mitigations. Keep the
  gate intact. The final required-check failure aggregates upstream status.
* The earlier database and worker job passed. The [latest job](https://github.com/glinko/FinCopilot/actions/runs/50818558453/job/156834819979)
  exceeded the 45-minute job limit during worker verification. PostgreSQL
  passed 1,006 with 83 designated broker skips, plus golden, clean, recovery
  and privacy restore. No final worker result for that run. The functional
  golden replay provides no PERF-01 capacity evidence.
* Engineering follow-up: separate the job budgets or right-size the outer
  limit without changing SQL timeouts or assertions, address the image
  findings and verify the intended candidate. No manual Actions run,
  security waiver or change to workflow limits in this review.

### P2-30 scope decision

The maintainer accepted [P2-30](P2-30_REPORT.md#maintainer-acceptance--2026-12-21)
at d91bb9ea for the observed synthetic routes. The
[Phase 3 owner](../QUILTT_MX_FINICITY_SANDBOX_PLAN.md#phase-3-handoff)
inherits all unverified Quiltt capabilities. The previous review of
50 references and unconfirmed provider evidence remains historical.
Only P2-52 now awaits independent phase acceptance.

## CI candidate and readiness for decision

Candidate 44bf00eb48455c09a49b5099828cf94573d1db9b, branch
codex/p2-52-completion-review. Base d91bb9ea. The later main-only
b3e3d500 documentation audit remains on main. This branch contains
the P2-52 staff checks. No application, image, role or schema change.

* The workflow covers the existing sequential command budgets with a
  150 minute job limit. No SQL timeout, test, command limit, permission
  or required job was removed.
* The maintainer requested lower blocking severity in synthetic CI.
  [Policy](../../../operations/CI.md#synthetic-review-policy--2026-12-21)
  pins 81 API Debian findings from job 156834820510. Review treatment
  expires 2027-01-22 UTC. Each match must still be explicitly unfixed.
  Strict scans and manual defaults remain unchanged. This is a temporary
  exception, not remediation of the 2 Critical and 79 High matches.
  No production clearance. Remove the review selection and baseline to
  retire it. Do not add future findings by default.
* Windows Ruff check and format on scripts/ci-check.py and
  tests/repository/test_security_image_summary.py passed. Python pytest
  -q --tb=short tests/repository/test_security_image_summary.py
  tests/repository/test_ci_controls.py exited 0 with 29 passed, three
  platform skips and 60 subtests. Linux python -m unittest discover
  -s tests/repository -p 'test_*.py' ran 346 with one platform skip,
  exit 0. Historical Linux inventories passed the API/web sentinel checks.
  The older 61-finding report did not qualify for the new baseline.
* A fresh local Grype attempt was stopped during the database download
  to preserve review disk space. Removed the temporary database and
  verified all six services healthy. No fresh image result inferred.
  A successful hosted run on the candidate is still required before
  claiming the CI fixes verified end to end.
* Updated acceptance audit matched all 52 specification case lists,
  94 graph nodes, 51 ancestor references and the review row. Local
  review-sync.generate gives P2-30 with 51 completed and P2-52 in review.
  python scripts/check_repository.py --syntax and git diff --check passed.
  Pending independent phase acceptance must name the candidate and
  acknowledge the remaining image risk. No Phase 3 execution implied.
