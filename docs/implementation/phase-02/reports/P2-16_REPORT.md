# P2-16 — Personal and Household Today interfaces

Actual authorized publication is complete: source07038f7, schema0043,
review/synthetic, six healthy services, private/public hosted browser checks pass,
existing financial rows/security/human credentials preserved and Phase2/P2-16
roadmap17of52 published. See [actual release evidence](../../review-environment/P2-16_PUBLICATION.md).
The correction's actual full test source remainsdcdc5e7 below. Phase acceptance
and deferred load testing retain their separate boundaries.

## Post-completion review correction

Maintainer authorized correction, full regression, main integration and deployment
to the existing review/synthetic host. Review base is
8613f58852ec04ffbdb99509e0f22746384538bf, branch codex/p2-16-review-fix.
The original review regression reproduced a stale Safe to Spend card after the
selected plan disappeared from a successful refresh (16 existing focused cases
passed, the added removal case failed). Original verification below remains
historical evidence, not proof that this additional case was covered.

The controller now binds liquidity to the current authority, source and saved-plan
revisions, selected plan and conditional-income choice. Missing or changed proof
withholds the previous card immediately. An unchanged healthy refresh preserves
the same DOM; aborted/late responses cannot restore a removed plan's calculation.
No backend financial semantics, consent, migration, timeout or scanner threshold
changes. Rollback is a compatible application-source rollback retaining the schema.

Local focused check: `node apps/web/node_modules/vitest/vitest.mjs run --root
apps/web tests/today-analytics.test.tsx` passes 23 cases, including removal, plan/
evidence/authority/source changes, unchanged refresh and late replies. An actual
browser removal regression was added. Full source-bound native checks and rollout
evidence are pending and will be appended after execution; no new pass is inferred.

Documentation impact: update this report and the Today contract for the corrected
display boundary; append actual deployment evidence to the existing release
documentation. Phase planning/status/acceptance remain unchanged. This is a
compatible P2-16 correction, not a new task or independent Phase2 acceptance.

### Actual correction verification

The pending checks above are now complete on frozen clean implementation
`dcdc5e75d6f0a00fc1aa004c3d7de98eab532c7d` in
`/srv/fincopilot/p216-review-fix-verification`. All six stages exit0; the five
sanitized pytest receipt/XML pairs were revalidated against the unchanged source.
Private custody: `/srv/fincopilot/deployment-records/`, prefix
`p216-review-fix-dcdc5e7-1796918462`; status JSON has complete=true.

| Actual command/profile | Result |
|---|---|
| `scripts/ci-check.py python` |1581unit cases/100.80s, zero omissions; mypy192modules, lint/format,168repository checks (1existing Windows-only omission),22bootstrap,26infrastructure; exit0 |
| `scripts/ci-check.py web` |189cases/25files, generated/API/client/web types, ESLint and production build; exit0 |
| `verify-backend.py --isolated-only --migration-checks` |Clean1/3.30s, actual0006dump/restore to0043 upgrade1/1.86s; privacy restore prepare1/21.13s, suppress/verify, presentation/staff quarantine and database-loss readiness503/liveness200; exit0 |
| `verify-workers.py --task-checks` |368restricted PostgreSQL/RabbitMQ cases/865.28s, no failures/errors/skips; exit0 |
| `verify-tenant-frontend.py` |21actual browser cases/1.4min, including the new disappeared-plan removal scenario and unchanged-focus conditional rendering; exit0 |
| `verify-tenant-identity.py` |Actual OIDC/PKCE/registration, A/B/session/CSRF, revocation, scoped Owner/recipient/privacy, exact money/unknowns and protected forced reauthentication; exit0 |

The first native invocation refused an untracked operator `.venv` symlink before
starting any test. It was replaced only in this owned checkout by an ignored
directory with dependency links; committed source bytes did not change. The
successful source-bound run above is separate from that preparation refusal.
No assertion, deadline, scanner threshold, migration or approved load-test deferral
was weakened. All owned test resources were removed; live review runtime remained
unchanged throughout regression. Subsequent closure metadata changes documentation
only; it does not relabel these tests as a run at another commit.

Current step completion remains implementer_verified under the approved plan.
Main publication and the explicitly authorized review/synthetic rollout follow
the guarded release/backup/maintenance procedure and receive separate actual evidence.

## Final integrated completion — 2026-12-10

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md). The maintainer explicitly
requested P2-15 integration and completion of this ordinary step; required checks
now pass, with no unresolved scope decision. This is not independent phase acceptance.

Product/backend/test source:1516fb54fb31893b7da23a4500af6ae1df1ea6b3.
Browser/OIDC source:4e495e6d1a496bd1139c9b01096c9a4bfd2fb8d8;1516fb5 changes
only a comment's formatting in an integration test. Apps/packages/scripts/workers/
infrastructure/locks are byte-identical; those actual browser results are not
relabelled as a run at a different commit. Native source remains frozen separately
at1516fb5 and all five receipt/XML pairs were verified against that unchanged source.

| Actual command / profile | Exit | Actual result |
|---|---|---|
| scripts/ci-check.py python |0|1581units/112.27s, zero skips;192mypy modules;289format checks,93unchanged debt;168repository checks(one existing Windows-only omission),22bootstrap,26infrastructure |
| scripts/ci-check.py web |0|182cases/56.55s across25files; web/client types, ESLint, actual OpenAPI/generated drift checks and production build pass. One existing unused-variable warning retained |
| verify-tenant-frontend.py |0|20actual browser cases/1.3min: responsive320/390/768/1440, keyboard/200% CSS zoom, source/currency/plan/conditional/filter/focus/scroll and404/409/503. Mobile390/desktop1440 screenshots inspected |
| verify-tenant-identity.py |0|Actual isolated Keycloak/OIDC/PKCE, registration, current tenant/Owner/recipient/privacy; Today unknown available cash and Household removal of personal records. Owned resources cleaned |
| verify-backend.py --isolated-only --migration-checks |0|Clean1/3.98s; actual0006 pg_dump/restore then p216_0043 upgrade/idempotence1/1.63s; stable IDs/history/nulls/exact currency/ACL/RLS |
| Same protected privacy/restore profile |0|Prepare1/23.15s, actual suppression/verification, staff quarantine and principal presentation roundtrip pass; stopped DB readiness503/liveness200 |
| verify-workers.py --task-checks |0|368actual restricted PostgreSQL/RabbitMQ cases/860.92s, zero failures/errors/skips; strict union includes P2-15, P2-26 and both new plan-picker identities, plus exact owned-DDL roundtrips |
| Pinned Gitleaks8.30.1 incremental c6100b7..1516fb5 |0|No findings, redacted report; not a runtime CVE/container/dependency certification |

Native private custody: /srv/fincopilot/deployment-records/
p216-final-1516fb5-1796905859-{unit,migrations,workers}; stage logs and status JSON
share that prefix. Complete=true, all four stages exit0. Receipt profiles unit,
backend-clean, backend-recovery, backend-privacy-restore and workers-task-checks
have exact current source/tree/validator/identity/counter proofs and no diagnostics.
All protected predecessors and earlier failed logs/receipts remain intact.
The first final Python attempt correctly failed on one missing space in a comment;
1516fb5 fixes only that formatting, without removing a check or changing assertions.
The known generated next-env.d.ts build delta was restored only after exact byte
comparison; unexpected source deltas are refused by the operator pipeline.

All owned criteria described below now have actual current evidence: F2-001/003/005,
F2-024/025/050, HH-BASE-01, LIQ-01/02 and UI-01 within the defined CLASSIC scope.
Real PG cases establish financial calculations and current authorization; synthetic
browser fixtures establish display/controller behavior. This separation is deliberate.
MOD-04/full cross-task story acceptance stays at integrated Phase2/P2-27/P2-50;
the task explicitly conditions second-presentation support on its availability.
No MODERN shell, broader sharing, planning editor or Review workflow is claimed.

Documentation lifecycle: current Today/API/access/recovery/frontend handoffs,
generated contracts, manifest, public acceptance/limitations and README/ROADMAP/
phase pointers are updated together. The empty merge and plan-list revisions are
sealed only after successful verification; all43 earlier hashes remain unchanged.
Rollback keeps the compatible schema and restores application source; no applied
migration, financial data or financial decision history is rewritten or dropped.

Planning assessment:17listed completed/32pending/3partial. Mandatory denominator
and percentage remain unapproved/null, so no50/75% planning trigger or independent
phase closure is inferred. Existing Phase3/4 deferrals remain. P2-31/38/41 partial
states and all predecessors remain unchanged. No next-task dispatch, production
provider activation, public runtime deployment or main merge occurred here.


## Integration resumption — 2026-12-10

Final metadata revision a62cc32 is natively validated in a separate closure
checkout:29progress cases/9.44s, sanitized snapshot generation, repository hygiene,
redacted incremental secret scan and formatting all exit0.45migrations are sealed;
287current Python files checked and93unchanged debt files retained. Product,
packages, scripts, tests, workers, infrastructure and dependency locks are byte-
identical to1516fb5. The original frozen verification checkout and five receipt
pairs remain untouched. This receipt paragraph changes documentation only.

### Integrated implementation / verification checkpoint

Implementation559c991 integrates main8e4c7a7 into the existing branch. Subsequent
dd00750 corrects only the browser's accessible combobox selector; b0fd234 and
4e495e6 finish scoped form/focus styles and the explicit mobile saved-plan test.
The current product/test source is4e495e6d1a496bd1139c9b01096c9a4bfd2fb8d8.
The native integration checkout is frozen at that revision, separately from the
sealed P2-15/P2-26 verification roots and all historical receipts.

Actual checks so far: pre-freeze Ruff and strict mypy pass192source modules;
35focused Today unit cases pass. The initial182case web run has181passed/1failed:
its explicit stale-state fixture used a generic freshness-required code, so it was
corrected to an actual stale code without weakening rendering assertions. Current
TypeScript passes after explicit period/page bounds and runtime validation of JSON
tuples widened by openapi-fetch. These early runs are not final receipt exports.

At dd00750,19actual browser scenarios and the actual isolated Keycloak/PostgreSQL
identity/privacy/Owner/recipient workflow pass. The latter now checks Today's
unknown available cash and Household's inability to inherit personal source facts.
At4e495e6,20actual browser scenarios pass, including the mobile saved-plan primary
zero/reserve-shortfall and separate dated future-income scenario, retained open
details/scroll after focus, filters/drafts, foreign source data and404/409/503.
The ready-liquidity browser fixture proves transport/display behavior only;
actual calculation/eligibility proof belongs to the real PG profiles below.
Final mobile390/desktop1440 screenshots were inspected after form/focus styling;
320/390/768/1440 and200% CSS zoom have actual browser assertions. This is not an
OS/browser zoom or assistive-technology certification.

The first browser attempt at559c991 retained18passed/1failed: exact label lookup
could not select the already correctly named accessible combobox. Only the locator
changed; assertions stayed. Original failed logs are retained. The first command
using an Alembic INI failed because this repository uses programmatic configuration;
the actual migration_head() then returned the single p216_0043. Root-only uv sync
was corrected to --all-packages before current imports; no dependencies changed.

Final actual unit/web/clean/upgrade/restore/PG-broker profiles are pending at this
checkpoint. No completion is claimed by this interim subsection. They run in the
existing shared lock, with no source mutation or reduced timeouts/identity sets.

### Owned criteria and subsequent consumers

F2-001/HH-BASE-01 use current Owner Personal/Household only; actual OIDC selection
and backend source/tenant/consent tests cover removal rather than inherited grants.
F2-003/F2-005 reuse actual canonical-account exclusion/qualified same-tenant Unified
producers; this task creates no duplicate merge or freely spendable Unified cash.
F2-024/F2-025 retain null/known-zero/current/available/debt/credit separation; exact
cases include test_actual_cash_zero_available_and_credit_capacity_have_separate_owner_groups
and test_actual_available_null_zero_and_reflected_hold. LIQ-01/02 retain the actual
test_actual_conditional_income_cannot_replace_primary with primary0/shortfall200
and conditional400, plus browser presentation of those exact server-style values.
F2-050/UI-01 cover errors, stale qualifications, late replies and current filters;
new plan-list cases require actual Owner/foreign/consent/worker/raw-table boundaries.

USR-04-AC1–3 and USR-06-AC1–3 own the current workspace/setup/account selection and
designation consumer, reusing guarded existing forms and provider restrictions;
new provider/registration enrollment remains its separately mapped tasks.
USR-07-AC1–3 / USR-08-AC1–3 consume explicit current qualification, dates, currency,
coverage, null/partial observations and canonical source links. Actual imported
provider/worker states retain their existing API and later integration owners.
USR-09-AC1–3 preserve tenant/context authority and safe switches; Business/Unified
new dashboards remain P2-17. USR-15-AC1–3 display the common exact server engine's
observations; complete charts/comparisons/drill-down remain P2-18.
USR-17-AC1–3/MOD-04 own the CLASSIC consumer and shared PresentationView DTO/URL/
authority/data-revision identity here. Actual MODERN activation/full Phase2 parity
remains P2-27/P2-50 under the task's explicit "when available" condition. No whole
cross-task story or independent phase acceptance is declared by this checkpoint.

Maintainer explicitly requested integration of merged P2-15 and completion of this
step. Base is c6100b7 on the same branch; fetched main is8e4c7a7, with verified
P2-12/P2-14/P2-15 source and their separate scoped follow-ups retained. Historical
preliminary results below remain unchanged and are not current integrated proof.

Reconciliation: reuse actual Owner analytics POSTs, lifecycle/insight and liquidity
producers, generated client, current account designation/setup and shared P2-26
presentation contract. UI must preserve qualified observations, exact Money,
separate current/available cash/debt, server readiness, coverage and evidence.
No freshness/calendar/insight policy is configured by a browser. CLASSIC completion
is this task; future integrated MODERN parity remains P2-27/P2-50, not its activation.

Integration first joins sealed p226_pref1 and p215_0042 with an empty merge revision;
neither parent/body is rewritten. Union both strict evidence case sets and source
checks, regenerate combined OpenAPI/client, and repeat actual native clean/upgrade/
restore/full regression profiles. No lower thresholds, omissions or fake receipts.

Implementation plan: actual per-period/currency/account analytics selection,
source-current read/unknown/error/denied/conflict states, optional saved-plan
liquidity with separate conditional income, current/captured insights and evidence,
and responsive first-run/account designation. A bounded current-Owner saved-plan
picker is a compatible missing read interface, not new planning semantics. Add it
through current plan authority functions with no raw runtime table grant, test its
foreign/source/worker boundaries and preserve existing data in an additive revision.

Documentation gate: update Today handoff, access/API/migration-recovery descriptions,
report/manifest/public snapshot and current phase summary together. Future-phase
deferrals remain; listed completion remains below50% with no approved mandatory
percentage. No Phase2 acceptance, other task dispatch or review deployment follows.

## Historical preliminary record (superseded by final completion above)

Status at that checkpoint: in_progress; preliminary interface delivery. Date: 2026-12-10.
Maintainer explicitly requested continued interface development in the same branch,
while the other agent completes P2-15 and integrates its P2-12/P2-14 work.
This is not task completion, phase acceptance, MODERN activation or deployment.

## Baseline and coordination

Base `40335855ac38c245efe80c762c06869fbbb64c7d`, clean branch
`codex/p2-26-presentation-preference` in the existing p226 worktree.
Fetched origin/main still48aabe4. The maintainer reports P2-12/P2-14 completed and
P2-15 active; their unpublished source/evidence is not yet available here. Their
stale main manifest flags are preserved, not reset or silently accepted.
P2-26's tested dde832c source, receipts, sealed migration and accepted completion
remain intact. No merge/reparent of migrations, backend/OpenAPI/client generation,
dependency upgrade, P2-15 implementation or shared review changes in this slice.

Selected task: P2-16, explicitly assigned preliminary UI mode under the advisory
dependency policy. Actual missing interface: P2-15 analytics transport/readiness,
liquidity and insight envelopes. Do not guess those contracts or complete P2-16
using mock outputs. P2-27 follows a verified CLASSIC Personal slice and remains
unstarted/MODERN unavailable.

## Reconciliation and bounded plan

Read task/phase/design references, story mapping, execution/documentation/planning
policies and P2-26 handoff. Reuse the existing tenant/workspace selector, generated
AccountView/TransactionView/CashSummary types, existing scoped DemoPanel loader,
exact Money renderer, canonical account/history routes and design tokens.

1. Prepare responsive Personal/Household Today components with actual legacy
   account/recorded cash observations; these are not available cash or planning.
2. Bind every displayed DTO to the active tenant and authorized workspace scope;
   reject malformed/foreign/duplicate identities, clear on denial or scope change,
   and retain healthy refresh DOM without restoring stale responses.
3. Reuse one existing read path rather than adding another financial engine or
   extra background account/transaction fetches. Keep synthetic activation/reset
   available as separate tools and retain Business/Unified legacy behavior.
4. Present explicit partial/unknown observation timing, separate currency/legal
   ownership, exact amounts and canonical detail links. New financial aggregates,
   Safe to Spend and insights remain visibly unavailable until actual P2-15 binding.
5. Verify frontend contracts, accessible error/loading/empty/partial/denied states,
   responsive layouts, stale reply rejection and unchanged context/scroll behavior.
   Native browser checks use isolated test resources and the shared resource lock.

No database/state/storage change, financial calculations, new sharing writer or
source permission. Rollback is a compatible source revert; P2-26 stays applied
and its migration/receipts are preserved. No financial browser storage.

## Documentation and phase planning

Required: focused Today presentation handoff, this report, own manifest status and
truthful public progress summary/limitations; API producer documents remain owned
by P2-15. Material shared-interface changes require integration after publication.
USR-04/06/07/08/09/15/17 remain criterion-level obligations; this slice does not
declare those whole stories implemented or approve TAN/TAD draft criteria.

Current branch has13of52listed completed steps, no approved mandatory percentage.
P2-16 remains in_progress and adds no completion. No50/75% milestone/phase closure.
Existing Phase3 provisional planning/Phase4 gap and maintainer deferrals retained.
Downstream P2-17/18/19/20/27/50 consume actual API results after integration; no
automatic task chain or status changes to another agent's work.

## Verification and continuation checkpoint

Initial Git clean; origin fetched and isolated current branch confirmed. Native
baseline/frontend evidence and actual new checks will be recorded below. No new
test was claimed passing at task entry. Next integration gate is actual P2-15 source/client
availability, followed by real analytics/financial/security/browser evidence before
P2-16 completion. Partial UI readiness is not that acceptance.

Native baseline at4033585: seven existing demo-panel/workspace-isolation/navigation
cases pass (6.32s). Preliminary current-source checks:166frontend cases pass
(54.16s, including19new Today cases), TypeScript exits0 and ESLint exits0 with
the pre-existing unused `error` warning in review-profile.mjs. Production/browser
and final source-bound validation results will be appended after execution.

Implemented: [Today presentation handoff](../../../architecture/TODAY_PRESENTATION.md),
runtime DTO validation, Personal/Household cards, exact Money, partial/unknown
observations, loading/error/empty states and preserved synthetic controls.
An equivalent scope-object refresh must not enter the load-effect identity;
the regression test checks retained DOM and unchanged financial request count.
The browser fixture adds explicit test-only records/denial/foreign payloads;
it does not establish real authentication, financial authority or P2-15 support.

## Criterion-level disposition

| Required obligation | Preliminary disposition |
|---|---|
| F2-001 / HH-BASE-01 | Current single Owner Personal/Household observations only; no new family grant. Actual identity/DB UI result is recorded separately below. Full analytics remains outstanding. |
| F2-003 / F2-005 | Existing server canonical-account exclusion and Business/Unified preview reused; no new aggregate/deduplication engine. Full dashboard evidence deferred to integration. |
| F2-024 / F2-025 | UI never substitutes current balances or credit for available cash; unknown remains unknown. Actual liquidity/credit-limit scenario acceptance awaits P2-15. |
| F2-050 | Unit coverage rejects malformed/foreign replies and hides prior facts on failure. Real browser denial/source validation result recorded below. |
| UI-01 | Bounded loading/error/empty/partial/unknown, exact Money, late-response and equivalent refresh cases; responsive/keyboard/200% CSS-zoom evidence below. Actual producer stale/denied/conflict semantics and full assistive-technology acceptance remain outstanding. |
| LIQ-01 / LIQ-02 | Not run as integrated Today criteria: real P2-12/P2-15 envelope not available on this branch. No invented estimate. |
| MOD-04 / USR-17 | CLASSIC preliminary presentation only; P2-26 preference is preserved. MODERN remains unavailable/P2-27, with no parity claim. |
| USR-04/06/07/08/09/15 | Partial presentation contribution only, not whole-story or criterion acceptance. First-run account selection/designation and actual analytics/insight integration remain in this task's continuation. |

## Source and test custody

Application implementation is pinned by26cf4ddc1ee4a3311421c1c285af1404467d907d.
41ae0a4 changes only a negative browser locator: Next's route announcer is also
`role=alert`, so the test now requires the visible snapshot-specific alert and
still requires zero source figures/links. The original26cf4dd browser log retains
14passed/2failed (ambiguous selector); those failures are not relabeled as passes.
Desktop1440/mobile390 synthetic screenshots from the passing presentation scenario
were inspected: readable cards, separate currencies/unknowns, no clipped controls.
The200% check uses CSS zoom, not an OS/browser zoom accessibility certification.

Native source is isolated at `/srv/fincopilot/p216-verification`; source revision
and clean Git were checked before harness execution. Private logs/screenshots are
outside published customer data. The p226 sealed source/evidence is unchanged.
The first rerun at41ae0a4 was safely refused by the shared lock while the other
agent's p215-focused-native profile ran; no lock bypass or process interference.

## Actual verification results

Native pinned Node24.22.3/pnpm10.34.9; isolated Linux worktree, synthetic data only.
Logs below are private operator records under `/srv/fincopilot/deployment-records/`.

| Command / profile | Actual result |
|---|---|
| Existing baseline `vitest run tests/demo-panel.test.tsx tests/workspace-isolation.test.tsx tests/navigation.test.tsx` at4033585 |7passed /6.32s, exit0 |
| `pnpm --filter @fincopilot/web test` after implementation |166passed across24files /54.16s, exit0;19new Today cases |
| Frozen26cf4dd `vitest run tests/today-overview.test.tsx` |19passed /3.36s;41ae0a4 changes only the browser locator, no application/unit source |
| Web TypeScript and ESLint, repeated on frozen41ae0a4 | Both exit0; one unchanged review-profile.mjs unused-variable warning, zero errors |
| Native `pnpm --filter @fincopilot/web build` | Exit0,22pages; production Docker build independently checks final application source |
| Client `typecheck` / `check:generated` | Both exit0; generated TypeScript matches local OpenAPI. No backend/schema change |
| `pytest -q tests/backend/unit/test_progress_snapshot.py` |29passed /10.56s, exit0 |
| `scripts/review-sync.py --output <private>` | Exit0, validated snapshot, nine phases and unchanged accepted P2-26 checkpoint. P2-16 in_progress; no invented percentage |
| `node --test tests/browser-contracts/tenant-progress.test.mjs` |8passed, zero skips, exit0 |
| `scripts/check_repository.py` | Exit0,1019text files, no errors; heuristic hygiene only |
| `scripts/verify-tenant-frontend.py`,41ae0a4-r2 |16actual Playwright scenarios pass /1.2min, exit0, no skips. Existing13regressions plus Today responsive/scope/refresh, foreign-envelope rejection and404denial. Owned resources removed |
| Gitleaks8.30.1 incremental4033585..26cf4dd | Exit0, no findings; no whole-history/container/dependency scan claim |
| `scripts/verify-tenant-identity.py`,41ae0a4 | Not run: shared compact-VM lock held by the separate P2-15 verifier; refused before creating identity resources. Added real Today assertions remain unverified |

Initial failed browser selector and lock refusals remain in their original logs;
the successful rerun is `p216-preview-41ae0a4-r2.log`, not an overwritten failure.
Final lint/type logs use `p216-frozen-*-41ae0a4.log`. Full backend/worker/migration
suites were not repeated for this UI-only partial slice: unchanged accepted
P2-26 evidence is preserved, not represented as a new P2-16 acceptance run.

## Continuation boundary

Keep P2-16 in_progress. P2-15 integration, complete financial/readiness/selection
states, actual identity-backed Today results, mandatory matrix closure and MODERN
parity remain outstanding. Retry the existing identity command when its normal
resource lock is free; do not bypass it or change another agent's tests.
No main merge, financial data migration, shared-runtime deployment, tenant grant,
provider activation or P2-27 dispatch occurred in this change set.

The identity retry waited up to45seconds for the normal shared lock, timed out
without launching the harness, and left the P2-15 verifier untouched. This is an
explicit pending test, not a failing authorization result or passing acceptance.
Source delivery can be reviewed/integrated separately; full P2-16 closure cannot.
