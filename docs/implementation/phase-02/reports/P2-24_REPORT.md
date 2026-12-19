# P2-24 · Integrated synthetic journeys

In progress, started 2026-12-18. Branch codex/p224-synthetic-e2e,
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
P2-25 direct Plaid deferral. P2-30 waits on the maintainer's support request.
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

P2-24 remains in progress. In particular, repeat the applicable hosted
journeys when authorized, after billing confirmation for MX and Finicity
and separate resumption of direct Plaid. The six database scenarios and
authenticated browser sample are complementary. They do not establish
a complete six-by-two presentation matrix across every context. Retain
native zoom, assistive technology and remaining criterion-level follow-up
in the index. No acceptance of those gaps or Phase 2 is implied.
