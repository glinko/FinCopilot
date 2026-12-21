# P2-24 · Integrated synthetic journeys

Completed for synthetic integration. See [step disposition](#step-disposition).

Historical baseline, started 2026-12-18. Branch codex/p224-synthetic-e2e,
p225-plaid/FinCopilot. Clean base 9ad34c72, acceptance record 6bf1f914.
Test revision 2fa090fdbc0a7a4f6bbf99209e073d5248a7200a, followed by
a6bc7158a82301cead01e6a169a4c23f4a9949fa (repository test corrections only).
No change to the application, roles, public runtime, data model or migrations.
Rollback is removal of the test changes and their evidence requirements
together. No branch merge, deployment or phase transition.

## Scope and evidence contract

Use the [190-case index](P2-24_COVERAGE.md), [story ledger](P2-51_STORIES.md)
and [registration matrix](P2-51_REGISTRATION.md) for individual obligations.
The index lists where to look. Only runs recorded below provide new evidence.
The Phase 0 foundation is closed. P2-16–22 provide authorized selections,
analytics, evidence, lifecycle, event and privacy services. The maintainer
accepted [P2-23](P2-23_REPORT.md) with measurements deferred. Preserve the
P2-25 direct Plaid deferral. At baseline P2-30 awaited support. See the December 19 update below.
No hosted connection, payment, remote data import, provider activation or
load test belongs to this run. Earlier Quiltt-Plaid proof remains historical.
MX and Finicity tests use local doubles only. No new family grants. No
automatic membership or staff access. ADR-014, 021–023, 027–028 and the
isolated identity decisions remain in force. Phase 3 planning stays deferred.

## Changes

* New test_phase_two_demo_scoped_analytics activates and repeats each
  persona with seed 224 and a fixed November 2026 cutoff. One month per
  profile, three for freelance income. Reconcile posted transaction
  multiplicities, exact money and currency against generated source data
  through bounded Owner analytics windows. Verify evidence identity, other
  actor denial, workspace segregation, two genuine equal purchases, a
  receipt gap, the common supplier across separate businesses, and reset
  back to baseline. Synthetic truth stays in the test process.
* The CI validator now requires the six named test identities in both
  backend-current and workers. Substitution with unrelated passing cases
  of identical count fails the evidence test. The two repository fixtures
  also track the existing hosted route argument and the 101-case provider
  suite instead of its obsolete 39-case predecessor.
* Added financialPresentation to the real tenant-identity flow. In-memory
  comparisons cover the exact large negative transaction, cash observation,
  availability and four metric cards. The two presentations must agree
  on this authorized view. Check focus and readable reflow at 320, 390,
  768, desktop and 640 CSS pixels. The last is a 1280px layout equivalent
  at 200%. No native zoom, screen reader or all-context parity claim.

## Execution

Windows worktree and isolated Linux test VM. No remote CI. Where indicated,
launchers adjusted only the disposable test environment. Preserve the VM
lock, private network, generated credentials, role checks and cleanup. The
application source matches P2-23. Reused API test 65c6a831246c and worker
test 5b4a9e4ae6e4 with checkout code, tests and scripts mounted read-only.
Browser runs used the fingerprint-matched web image. The first run used
API base 2863c3ce70f8 with read-only API and domain sources. For capture
checks a private test image 21ca67aa422f was assembled locally without
network from the verified f44463c6 API image plus exactly the eight changed
API files. Verified hashes in the container and retained image fingerprint
checks. Unchanged disposable Keycloak policy image 54a562cc5b4d, issuer
JAVA_OPTS_APPEND=-XX:TieredStopAtLevel=1. No shared tag replacement.

* Focused PostgreSQL at 2fa090fd. In-memory verify-backend.py isolated
  harness selected only
  `tests/backend/integration/test_synthetic_demo.py::test_phase_two_demo_scoped_analytics`.
  Compared JUnit to DEMO_PERSONA_IDENTITIES with no skips, errors or
  failures. 6 passed, exit 0. Isolated database loss returned readiness
  503 and liveness 200. Cleanup succeeded.
* `pnpm --filter @fincopilot/web exec vitest run --maxWorkers=2` at
  2fa090fd exited 0, 716 passed in 63 files.
* `python scripts/verify-tenant-identity.py` at 2fa090fd exited 0,
  11 groups including both new financial view checks, real isolated
  OIDC/PKCE, explicit A/B sessions, household and two businesses,
  revocation and admin denial, granted recipient, Redis expiry, isolated
  export, membership and mobile privacy. Resources removed.
* `python -m pytest -q -p no:cacheprovider --tb=no --show-capture=no tests/backend/unit`
  at a6bc7158 on Linux exited 0 with 3,653 passed.
* `python -m unittest discover -s tests/repository -p 'test_*.py'`
  on Windows initially failed with eight CLI fixture errors and one
  obsolete expected count. After correction 338 tests ran, 29 skipped,
  exit 0. On Linux the first run failed in two formatter tests for lack
  of a checkout-local .venv/bin/python.

  Linked the locked environment's bin, lib and pyvenv.cfg inside the
  ignored local environment. Repeat exited 0 with 338 tests run, one
  platform skip. Test fixtures only. No hosted CLI invocation.
* Checked that the 190 IDs in the task and coverage index match exactly
  with no duplicates. All named suite paths resolve. This structural check
  cannot establish that every test passed.

### Isolated registration and management at a6bc7158

Each mode uses `python scripts/verify-tenant-identity.py` with the indicated
flag, local issuer, synthetic clients and isolated capture. No provider
secrets, real messages, social applications or external callbacks.
The table records run outcomes only, limited to L0/L1.

| Mode | Exit | Scope |
|---|---:|---|
| --platform-registry | 0 | Organization administration, grants, invitations, settings, publication, protected statistics and presets. |
| --social-google | 0 | Owned Google adapter fixture. |
| --social-apple | 0 | Owned Apple adapter fixture. |
| --social-facebook | 0 | Owned Facebook adapter fixture. |
| --broker-lifecycle | 0 | Isolated broker linkage, recovery paths and session boundaries. |
| --phone-lifecycle | 0 | Synthetic verification and contact lifecycle. |
| --email-action-expiry | 0 | Expired native reset and contact actions. |
| --email-lifecycle | 0 | Recovery, credential changes, issuer restart and subsequent tenant regression. |
| --customer-enrollment | 0 | Verified signup and explicit enrollment. |
| --capture-delivery | 0 | Test inbox flow, registration and subsequent financial and membership regression. |

All ten flagged modes cleaned up their disposable resources. Real Google,
Apple, Facebook, email and SMS integration is outside these results.
TR-04/05/06/07/21 require future L2 checks and TR-24 requires L3. The
management and privacy journey does not establish new production access,
a verified live aggregator, or independent acceptance of Phase 2.

`node --check apps/web/tests/tenant-identity.mjs`, web package ESLint and
Prettier checks of tests/tenant-identity.mjs and
`pnpm --filter @fincopilot/web run typecheck` exited 0.
### Database, queue and restore at a6bc7158 · 2026-12-19

* `python scripts/verify-workers.py` with the isolated worker launcher and
  all nodes from sorted BROKER_TESTS, following the [P2-51 focused
  procedure](P2-51_REPORT.md). Checked JUnit names, count and absence of
  skips/failures/errors against all 83 required cases. 83 passed, exit 0.
  This run does not duplicate the entire application suite inside a worker.
* `python scripts/verify-backend.py --isolated-only` via the source-mounted
  launcher, selecting current, clean, recovery and privacy-restore.
  In the in-memory launcher only, collect all failures and allow 7200 s
  for the outer current process. It finished in 2018.35 s, within the
  standard 2400 s. No SQL, application timeout or assertion change.
  Current passed 1,006 with 83 designated broker cases skipped and validated
  against the evidence rules. Those 83 passed above. Current includes
  the six new cases, so the initial six are not added to the total.
  The dedicated 10,000-record provider replay was excluded as a volume
  exercise under the maintainer's load deferral. It is distinct from the
  small F2-006 financial fixture. No P1 load or PERF-01 measurements.
* Clean migration, recovery and privacy restore each passed one case.
  Verified restored upgrade through p229_0070, ownership, grants, history,
  exact currency totals, isolation and reconciliation of revocations,
  privacy suppression and presentation. Isolated PostgreSQL stop returned
  readiness 503 and liveness 200. Runner exit 0. Owned containers, networks
  and volumes removed. Removed only the dedicated P2-24 API image after
  checking its ID and confirming there were no containers using it.

### Disposition

Ruff check and format on the five changed Python files, OpenAPI comparison,
generated client check, repository syntax and local progress projection
passed. Local snapshot has 48 completed, 3 in progress, 1 pending, current
accepted checkpoint P2-23. No public sync performed.

At the initial checkpoint P2-24 remained in progress. In particular, repeat the applicable hosted
journeys when authorized, after billing confirmation for MX and Finicity
and separate resumption of direct Plaid. The six database scenarios and
authenticated browser sample are complementary. They do not establish
a complete six-by-two presentation matrix across every context. Retain
native zoom, assistive technology and remaining criterion-level follow-up
in the index. No acceptance of those gaps or Phase 2 is implied.

## Owner matrix and accessibility follow-up · 2026-12-19

Base ae385d21, same worktree and branch. Test changes ccab1977 through
83d48585. No database, runtime or provider changes. The maintainer has
since reported that Quiltt confirmed free Sandbox extended history and
enabled settings now include history for both providers and MX Enrichment.
See [P2-30](P2-30_REPORT.md) for the revised hosted handoff. No hosted
calls in these checks. Direct Plaid and load tests remain deferred.

### Reproduction and boundaries

* Run `python scripts/verify-tenant-identity.py --demo-matrix-native`
  with the locked project tools on Linux. The native extension needs
  Xvfb, xauth, dbus-run-session, at-spi2-registryd on PATH, libXtst,
  GTK 3, AT-SPI bindings and Orca importable by /usr/bin/python3, with
  their schemas. The isolated VM used a private temporary runtime
  extracted from Ubuntu packages with memory-backed settings and the
  pinned Playwright Chromium. No service installation or real desktop
  input. The ordinary --demo-matrix option does not prove native zoom
  or speech generation.
* As with the earlier run, a local launcher reused the web image after
  checking its production source fingerprint and the API image after ID
  and dependency checks. It mounted the current API and domain source
  read-only, set the disposable issuer's JVM tier limit to 1 and ran
  the script with the indicated argument. Fresh database, realm, cache
  and gateway. No changes to SQL deadlines. No GitHub Actions or shared
  deployment.
* The driver enables Modern on the temporary issuer stack before
  registering six distinct synthetic users. It checks zero initial
  workspaces, explicit enrollment, the activation receipt and exact Owner
  catalogue. Both modes visit the same selections in opposite screen
  order. Compare Today balances, Understand reports and Review records
  against API responses. Future checks the empty planning state and scope
  boundaries. After each persona, confirm reset of that dataset and an
  empty Owner catalogue. Only the profile, presentation and types of
  visited contexts leave the comparison. R/demo_matrix rejects missing,
  duplicate, shortened or over-disclosing output and mixed hosted modes.
* At 83d48585 the extended Salaried personal checks used keyboard focus, Enter,
  equivalent chart and table links, review details, local scrolling and
  widths 320, 390, 768 and desktop. Native Ctrl+plus from 1280 × 900 must
  reach a 640 × 450 CSS viewport and devicePixelRatio 2 before restoration.
  Orca's Chromium speech generator checks the actual focused AT-SPI button
  name and role on chart, table and Review. No audio recording or manual
  screen reader session. At that revision other profiles got scoped financial comparisons
  and Review table semantics, not a repeat of that extended assistive
  technology sequence.
* Diagnostic attempts exposed missing rollout setup, merged Xvfb output,
  an unstable locator for the planning selector, and intermittent failed
  reads around rapid transitions and background verification. PostgreSQL
  logged advisory lock timeouts during diagnostics. The driver now waits
  for the page's API activity to settle and separates speech checks from
  evidence comparison. The exploratory five-profile run correctly failed
  the completeness check. None of these attempts count as a full pass.
  These changes do not establish that rapid concurrent navigation can
  never produce a 503.

### Verification log

* First full native run at 83d48585 exited 0. Six users, 12 profile/mode
  pairs and 36 verified selections across Today, Understand, Review and
  Future. The temporary stack was removed. The detailed speech, zoom and
  keyboard sequence in this revision was limited to Salaried personal.
* Windows `pnpm --filter @fincopilot/web test` exited 0 with 724 tests in
  63 files. The eight new component cases cover the Understand and Review
  surfaces. `pnpm --filter @fincopilot/web lint` and
  `pnpm --filter @fincopilot/web typecheck` exited 0. Existing unused
  variable warning in tests/review-profile.mjs:211. At 59adc7b9,
  `pnpm --filter @fincopilot/web exec eslint` and the corresponding
  `exec prettier --check` on tests/{demo-matrix,financial-accessibility,tenant-identity}.mjs
  and tests/{understand-view,review-inbox-view}.test.tsx both exited 0.
* Windows `python -m unittest discover -s tests/repository -p 'test_*.py'`
  at 83d48585 ran 340 tests, 29 platform skips, exit 0. No changes to
  application code, database, issuer policy, unit or component tests
  between 83d48585 and 59adc7b9.
* Review follow-up 59adc7b9 requires every Review transaction to have an
  in-scope source workspace, includes that workspace in the parity check
  and requires a populated Review table. It extends the Review keyboard,
  speech, responsive and zoom sequence to every selection. The dedicated
  Understand chart/table sequence remains on Salaried personal.

### Current disposition

Historical checkpoint, superseded by the [integrated rerun](#synthetic-integration-follow-up).

The second complete native run at 59adc7b9f280f6ca684e4663e435d6a87bf3e3af
exited 0. All 36 selections in the coverage table passed, including the
expanded source, zoom, keyboard and Orca assertions on Review. Both
Salaried personal presentations passed the matching Understand drill-downs.
The disposable identity resources were removed. Linux repository unittest
discovery at this revision exited 0 with 340 tests run and one platform skip.

Ruff check and format --check on the changed Python files,
`python scripts/export-openapi.py --check`,
`pnpm --filter @fincopilot/api-client run check:generated`,
`python scripts/check_repository.py --syntax` and local review-sync.generate
exited 0. The local projection retains P2-23 and 48 completed steps.

This completes the requested synthetic Owner matrix and targeted accessibility
follow-up. P2-24 stays in_progress for the separate hosted journeys and
catalogue reconciliation. Do not infer full UI-01 conformance across all
screens, platforms or manual assistive technologies. Direct Plaid and load
tests remain deferred. No hosted MX or Finicity attempt, phase acceptance,
push, public roadmap synchronization or deployment.

## Synthetic integration follow-up

On 2026-12-20 the maintainer assigned remaining unconfirmed hosted
capabilities to P2-30, retaining the direct Plaid and load deferrals.
Branch codex/p230-extended-sandbox, p225-plaid/FinCopilot, clean base
1bdb24c3ef00a45e6e97178dabddfbacf95cef49. Test commits 1d90b0c2 and
ff0aeb5d54a651e5c0e1c629bb99be674345189e. Reuse the six database journeys,
existing isolated issuer, broker and restore procedures. No application,
schema, authorization, consent, financial, infrastructure or API change.
Revert the two test changes together with the evidence and status update
if necessary. Existing next-phase planning and independent phase review
remain separate.

### Coverage and accessibility

* Reconciled the [index](P2-24_COVERAGE.md) against the specification and
  acceptance matrix. A repository test checks identical membership with
  multiplicity across all three, with 190 unique assigned IDs. This counts
  assignments, including explicit exceptions, not passing external tests.
* Extended apps/web/tests/demo-matrix.mjs and financial-accessibility.mjs.
  Per distinct workspace selection, compare a nonempty USD period, exact
  net amount and first page of up to 25 contributing transaction links
  with the authorized cash flow response. Verify matching chart and table
  drill-downs by keyboard, focus, narrow layout, native zoom and generated
  Orca speech. Check the refreshed scope and cash groups before starting.
  scripts/verify-tenant-identity.py requires a matching Understand receipt
  for every Review selection. tests/repository/test_demo_matrix.py rejects
  missing or incomplete evidence. Only context types leave the page driver.
* Early attempts exposed unreadable disposable bind mounts and a browser
  absent from the AT-SPI tree. Made tracked test inputs readable inside
  the protected checkout and enabled GTK accessibility in the ephemeral
  display. A minimal browser button check confirmed Orca speech generation.
  Subsequent runs stopped waiting for a table article on Salaried and
  for a table evidence response on Freelancer. The original timing did
  not establish a server error. The driver now waits for the next real
  periodic cash flow refresh and a settled page, and requires successful
  evidence POST responses for both actions. No mocked response, skipped
  selection, session suppression or application timeout change.
* Linux VM, python3 scripts/verify-tenant-identity.py --demo-matrix-native,
  using the isolated launcher with Java TieredStopAtLevel=1 for the test
  issuer, private Chromium, Xvfb and Orca. Verified the two browser files
  against ff0aeb5d during the run. Exit 0, six personas, all 36 selections
  on Modern and Classic including both businesses and the two separate
  personal contexts in Family. Disposable resources removed. Speech
  generation is not manual audio evaluation or universal UI conformance.

### Regression on the integrated sources

* Linux .venv/bin/python -X utf8 -m pytest -q -p no:cacheprovider --tb=no
  --show-capture=no tests/backend/unit at 1bdb24c3, 3,663 passed, exit 0.
  Production sources and backend tests unchanged at ff0aeb5d.
* Linux nice -n 15 .venv/bin/python -m unittest discover -s tests/repository
  -p 'test_*.py' at ff0aeb5d, 341 run, one platform skip, exit 0.
  Windows pytest -q --tb=short tests/repository/test_demo_matrix.py,
  three tests and 81 subtests passed. Ruff check and format --check passed.
* Windows pnpm --filter @fincopilot/web exec vitest run --maxWorkers=2,
  724 passed across 63 files. node --test tests/browser-contracts/*.test.mjs,
  189 passed and four skips. python -X utf8 scripts/export-openapi.py --check,
  pnpm --filter @fincopilot/api-client run check:generated, web typecheck
  and web lint exited 0. Existing unused variable warning in
  apps/web/tests/review-profile.mjs:211. Final changed browser files
  formatted with Prettier and checked by ESLint.
* Retain the ten individual L0/L1 issuer runs at a6bc7158 above. No
  registration, issuer, messaging or administration source changes since
  that revision. Changes to runtime sources since then concern initial
  sync, Quiltt clients and SDK integrity. No new L2 or L3 results.

* At ff0aeb5d on the Linux VM the private p224reg.py current launcher
  ran scripts/verify-backend.py --isolated-only with current, clean,
  recovery and privacy-restore, collecting all failures. Reused test
  dependency image 65c6a831246c and mounted the checkout's API, domain,
  backend and evaluation tests and scripts read-only. Source hash audit
  passed. The first current process hit the 2,400 second outer budget
  without a result. Repeated from scratch with a 4,800 second outer
  allowance and 5,400 second disposable runner lifetime in memory only.
  The repository's normal 2,400 second budget remains a timing risk on
  this VM. No SQL, assertion or application timeout changes.
  Exit 0, 1,006 passed in 2,430.30 s, 83 expected broker skips verified
  by the evidence checker. Clean, recovery and privacy restore each passed
  one test. Protected restore through p229_0070 verified ownership and
  grants, history, revocations, privacy, membership and presentation.
  Isolated PostgreSQL loss gave readiness 503 and liveness 200.
* At the same revision p224reg.py workers ran scripts/verify-workers.py
  with worker test dependencies 5b4a9e4ae6e4, read-only source mounts and
  pytest nodes from sorted BROKER_TESTS. Installed worker, telemetry and
  analytics job source audits passed. Compared JUnit case names exactly
  with the required set and checked no failures, errors or skips.
  All 83 passed in 552.49 s, exit 0. Disposable resources removed.
  The 10,000-row golden replay and performance measurements remain deferred.
* Linux python3 scripts/verify-tenant-identity.py with the same isolated
  issuer. First attempt pointed to headed Chromium only and failed at
  launch. After selecting Playwright headless shell 1255, one Unified
  cash flow request returned 502 at 10,006 ms through the 10 s test
  proxy. A fresh complete run with the normal headless environment
  (without GTK/AT-SPI overrides) passed, exit 0, same proxy and application
  limits. This does not establish the cause of the intermittent delay.
  Monitor Unified latency on the VM. Verified registration, explicit A/B
  selection, household and both businesses, Unified, exact money, recipient
  minimization, denial and revocation, management and mobile privacy.
  Removed the disposable stack.

### Step disposition

Completed by implementer_verified under the step policy at ff0aeb5d for
the approved synthetic scope. No fresh bank login or external call.
Keep unconfirmed hosted capabilities in [P2-30](P2-30_REPORT.md), including
extended completeness and same-attempt fallback. Direct Plaid remains
deferred under PLD-DIRECT-01. The provider appendix in the coverage index
preserves individual outcomes and missing evidence. Load measurements
remain deferred. No independent Phase 2 acceptance or release readiness
is implied.

Local review-sync.generate produced checkpoint P2-24 with 50 of 52
listed steps closed. python -X utf8 scripts/check_repository.py --syntax
and git diff --check 1bdb24c3 passed.

### Maintainer acceptance · 2026-12-21

The maintainer accepted d3504a0f for the synthetic scope. P2-30 retains
unverified provider capabilities. Direct Plaid and load tests remain
deferred. This decision authorizes starting P2-52, without phase approval.
