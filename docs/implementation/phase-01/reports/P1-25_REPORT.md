# P1-25 — Integration matrix and synthetic load evidence

Status: review, with further load testing explicitly deferred by the maintainer
on2026-12-08. Functional/security evidence is ready; performance is not all green.
Assigned by the maintainer after accepting P1-21/22/24;
the root coordinator also owns publication/deployment and the separately selected
optional P1-23 lane. This report does not accept Phase1 or authorize Phase2.

## Baseline and ownership

Owned branch `codex/p1-25-integration-load`, worktree
`C:/Users/admin/.codex/worktrees/p125-load/FinCopilot`, base
`9e386715177c55a8098488ca23fecce5e6065dee`; clean at entry. Original checkout
changes are preserved. No existing migration/API/privacy contract, shared native
harness, manifest, roadmap or generated client is owned by this lane. P1-23 owns
manual/CSV implementation and reserved0032. Root integrates and executes native
checks sequentially under the existing VM lock.

Read the effective task/dependency/step amendments, execution/documentation and
phase planning protocols, P1-25, Phase1§1.28, traceability, HIST-01–07 and accepted
batch reports. The CR-0001 closure and accepted tenant/source/consent separation
remain authoritative. Stale Proposed/hard-dependency prose is not a new blocker.

Recorded baseline at the accepted batch:784 Linux units,524 real restricted
PG/RabbitMQ cases, exact10000 two200-page replays, hosted OIDC,12 preview cases,
clean migration and genuine privacy dump/restore. Exact revisions/commands/logs
are retained in P1-21/22/24 reports; these are inherited evidence, not a new run.

## Reconciliation and implementation plan

Reuse the accepted domain, sync writer/reader protocol, webhook gateway, restricted
database roles, authenticated HTTP fixtures and privacy lifecycle. Add an explicit
F1-001–040 source/test/layer matrix and bounded, separately selected load profiles:
25000 records through the actual writer;100 logical source connections;1000
verified events;1000000 canonical aggregate rows;50 authenticated API clients.
Record timing, actual geometry, faults, exact results, query plans and resource
footprint. No default monetary rate, SLO or enlarged SQL timeout is invented.

The aggregate capacity fixture is setup, not an end-to-end ingestion result.
Measure the identical10000-row fixture footprint before selecting capacity for
1M. Root supplied current host6GiB,4.3GiB available and6.2GiB disk free with review
live; these supplied figures require root's fresh native validation. This lane
does not resize/provision resources or run SSH/native tests.

Add a repeated privacy erasure/regrant/restore regression and preserve a concrete
fail-closed result if the existing recovery contract cannot replay that history.
Do not turn unsupported behavior into passing evidence or change privacy semantics.

HIST-02 range optimization and HIST-04 enrichment reuse remain proposed; this
task tests adopted behavior rather than implementing those optimizations. Current
local zero-call history, protected exports/journal and real restore are reusable.
Whole-volume encryption/TLS/custody, commercial rights, production retention and
RPO/RTO remain separately evidenced/limited; accepted P0-09/P0-14 follow-ups do
not automatically stop independent synthetic work.

## Validation and documentation impact

Initial owned checks and new test execution are pending. Local source imports
must prepend owned `apps/api/src` and `packages/financial-domain/src` because the
installed editable environment otherwise points to the original checkout.
No native, provider, Actions, push, main merge or deployment was run by this lane.

Create the task-specific F1/load matrix and this report. Root owns links/current
manifest/roadmap, harness profiles and final integrated evidence. No migration is
planned; rollback removes test/documentation artifacts and retains all accepted
product/authority history. Phase2/N+2 proposals remain planning, with no invented
mandatory denominator or phase authorization.

## Early capacity candidate

New explicit `p125_load_cases.py::test_capacity_ten_thousand_before_million`
requires `FINCOPILOT_P125_PROFILE=capacity` on the existing fresh owned harness.
It creates the EUR account through the real authorized service, seeds10000
canonical rows with every constraint/trigger enabled in25-row transactions, and
checks the actual restricted two-currency aggregate and10000 created events.
The maintenance setup uses a local1500ms statement budget, never an increased
application/worker SQL timeout. This is aggregate fixture setup, not a claim of
provider ingestion throughput. The separate25000 case uses the actual writer.

Capacity output records before/after pg_database_size, heap/TOAST versus index
and total size for transactions/versions/event streams/outbox, actual WAL LSN
growth, setup time and the exact fixture file hash. A conservative planning
envelope is baseline DB + twice projected relation growth + all projected WAL
unrecycled. It is explicitly not a guaranteed filesystem bound; the selected
owned volume remains the enforced resource ceiling. Root must examine the
actual result and available capacity before authorizing/provisioning1M storage.
The technical receipt is private `/tmp/p125-capacity.json`; root copies it before
the disposable profile is destroyed.

Actual first small local helper checks:9 passed/3.00s, exit0. Ruff initially found
one import ordering issue and one unused import; corrected without changing
assertions. No capacity/PG/load pass is claimed before root native execution.

## Five workload profiles prepared

The explicit module now collects capacity plus all five required workload cases.
100 logical source connections are offered together with three actual execution
slots; observed peak is reported, not renamed100 physical DB sessions. The25000
profile retains two complete500-page writer passes and exact IDs/versions/events.
Protected reference aggregation uses250-row keyset statements within one current
authority transaction, preserving per-statement limits instead of an unbounded
million-row reconciliation expression. The1M profile requires the exact fixture
hash capacity receipt and root's owned-volume byte budget before any setup.

The50-client case uses50 independent authenticated ASGI HTTP clients against the
real BFF/PG app, with provider acquisition forbidden and the existing API P95
target500ms. It measures in-process internal API latency, not network/TLS latency.
The1000-event case signs10 batches of100 events and uses actual RabbitMQ and the
real notification CLI. It retains the existing ACK P95 target2s and records actual
notification completion lag; that is not an invented exact processing-start time.
No bank facts are inferred from a webhook and no external provider is loaded.

Actual helper rerun9 pass/2.17s; source collection/checks remain distinct from
native load evidence. Root supplied baseline CI
[run48135580488](https://github.com/glinko/FinCopilot/actions/runs/48135580488)
at4895818: Python/web quality passed; three test/security jobs failed during image
build before tests because libc6-devu5 required exact libc-dev-binu5 while candidate
wasu6. This is not a domain-test failure. Root owns the minimal builder-only
companion pin and signed-APT/fresh-build verification, still pending at this note.
Root also verified the helper9/1.52s and758-file syntax checks independently.

## Matrix and repeated-erasure candidate

[The task matrix](../P1-25_TEST_MATRIX.md) and versioned JSON now preserve all40
source obligations verbatim with51 exact selector references/49 distinct cases.
Actual local pytest collection expanded four parameter families, rather than
guessing their IDs. A separate source/JUnit validator rejects catalog drift,
missing cases, failed/skipped evidence, duplicate identities and XML entities.
Its synthetic XML unit passes do not establish native F1 execution; root must
combine source-pinned unit/worker/golden artifacts and installed-source hashes.

The explicit repeated-erasure case executes two real Owner jobs with regrant/new
data between them, then injects an older authority/job SQL state. It requires the
known40001 replay conflict and continued API/worker quarantine. This is a passing
security-negative candidate, not successful operational repeated recovery, not a
real dump/restore, and not a contract change. Test cleanup reverses only the fault
injection to the already-verified live completed state. The accepted P1-21 known
limitation remains visible; P1-26 must retain it in phase handoff. No migration
or privacy function is modified. Actual native execution remains pending.

Current small local tests19 pass/10.56s; explicit native load/privacy collection7
cases/0.77s. Ruff initially reformatted two new files; no assertion was weakened.
The new capacity/aggregate profiles also retain a real app-role/RLS EXPLAIN
structural summary without predicates, UUIDs or raw plans. Error rates and
throughput are actual technical measurements, not monetary estimates/SLO claims.

Coordinator later reports signed APT simulation and fresh test image build both
exit0 at `a0de1cf60bd7917733d11e572ebd4de6c3865d7e`; the builder companion pin fixes
the real build prerequisite. No successful rerun of the failed GitHub jobs is
inferred. After that build root measured5270736896 filesystem bytes free and
retains4GB reserve. No1M setup/run or new capacity is authorized by this report.


## Root native checkpoint — 2026-12-08

Accepted batch published separately at4895818/schema0031, six healthy review/synthetic services. P1-25/P1-23 remain unpublished in their integration branch. Signed APT/exact companion simulation and fresh test builda0de1cf both exit0; no runtime glibc upgrade or lowered security threshold.

Initial capacity24dce4a stopped at installed_source beforepytest: operator checkoutumask077 caused a testfile0600 inside the nonroot image. Failed receipt preserves cleanup_verified=true. Canonical tracked source modes restored under the shared lock; no ignored secret/testconfig files changed. New exact installed-code and test hash guards stay enforced. No capacity/load pass is claimed yet.

After a real P1-23 namespace UUID prerequisite fix, source860d1e1 executes7manualPGcases plus `p125_privacy_cases.py::test_two_live_erasures_then_old_authority_replay_stays_quarantined`:8pass28.19s, zero skips, strict exactJUnit evidence, database-loss503/200 and cleanup pass. The privacy case verifies safe quarantine of the known conflicting replay, not successful repeated-snapshot automatic recovery. New `--task-checks` is explicit isolated-only; original default regression profiles remain and now additionally require all7manual identities.

Current root combines all final helper/matrix files, closed protected-plan/error-rate validation and the P1-23 changes.41small units pass14.39s;15CI-evidence repositorytests/0.922s and12load-harness tests/0.167s pass; Ruff/hygiene781files pass. Actual fullLinux unit attempt before route-inventory update was809pass/1inventoryfailure55.11s, fixed targeted1pass; final combined rerun pending. Capacity now runs source8df19d9 using the matching immutable installed-source image and existing golden768MiB/512MiB limits. No1M capacity,50-clientSLO or other load result is yet established.

Connection latency starts after semaphore admission; total elapsed/throughput includes queue waiting. Protected EXPLAIN rows/cost are estimates, never actual execution statistics. Preserve these measurement boundaries, historical provider limitations and unresolved full repeated-erasure recovery in phase handoff.


## Measurement transport defect and verified unit/frontend checkpoint

Capacity-v3 atb273cfd has pytest_exit_code0 but observations_count0. Closed diagnostic identifies ValueError/Incomplete load measurements at observation_validation; no failed/skipped XML problem and ownedcleanup=true. The harness incorrectly relies on human pytest stdout lines for structured metrics. Preserve the failed receipt; no numeric capacity or1M fit is inferred. A fixed private bounded structured measurement channel is being implemented without changing datasets, SQL/task deadlines, closed schema or strictJUnit requirements.

Full nativeLinux825units/58.35s pass with strict source-bound evidence/no skips; web126/110.41s and productionbuild pass, TypeScript0errors, ESLint0errors/oneunchangedwarning. NativeLinuxmypy passes142files and actualOpenAPI matches. The earlier plainWindowsmypy OS-attribute mismatch is recorded in P1-23, not silently called a pass. Full PG/broker/golden/restore/OIDC/load results remain pending.

## Bounded SQL geometry and explicit checkpoint test model

Root reports capacity-v5 passed at8786566:10000-record setup36.1069s,
projected relation growth2620620800 bytes, baseline DB16586419 bytes and
actual generated WAL43237608 bytes. The unchanged conservative projection is
9581588819 bytes. These are coordinator native measurements, not a new execution
by this lane and not proof that1M fits or passes. Earlier failed capacity receipts
remain failures. A genuine restricted fold/setup statement timeout motivated this
bounded test-only adaptation; per-statement/SQL/pool limits are unchanged.

Assigned revision from8786566 now uses the shared test budget module's50-row
reference page and10-row setup batch in all three maintenance fixture callers.
The fold iteration bound and actual RLS EXPLAIN limit follow the same constant.
All target counts10000/25000/100/1000/1000000/50, both complete writer replays,
double aggregate fold, exact money/events/IDs and existing SLO assertions remain.
The setup writer itself, product APIs, migrations and privacy contracts are not
edited by this lane.

The1M test keeps the exact raw capacity geometry/helper hash checks and verifies
the shared `minimum_volume_bytes` for `FINCOPILOT_P125_BUDGET_MODEL` (default
conservative). For explicitly selected checkpoint-bounded execution it reads actual
PG settings, including max/min WAL64/32MiB, fsync/full-page writes on, archive mode
off and no replication slots, and records the verified settings/model/minimum.
It never sets server configuration. Root alone schedules the disposable hard-capped
PG3256MiB/tmpfs3000MiB candidate after live memory checks, fixed1GiB reserve and
768MiB low-memory watchdog; this candidate is not a successful1M run. No unrelated
image/history pruning, production resource change or task/SQL timeout increase is
authorized by this test patch. Native retry remains pending here.

Local owned-source validation against the peer's exact shared module661c081:
`python -m pytest -q tests/backend/unit/test_p125_bounded_load.py tests/backend/unit/test_p125_load_support.py`
passes15/1.75s, exit0. These execute the actual extracted fold/EXPLAIN/budget
functions with finite query/settings doubles, including151 records across all
50-row pages, exact per-currency totals, insufficient budget and every incorrect
actual setting. They do not measure PG performance or capacity.
`python -m pytest --collect-only -q tests/backend/integration/p125_load_cases.py`
collects all6 explicit cases/2.41s, exit0. Ruff and diff checks pass. The peer's
stdlib module was copied only for local validation and is excluded from this
lane's commit; root integrates its independent661c081 before this source.

## 2026-12-08 — bounded-profile investigation checkpoint

Capacity runv6 atbf3b306 used full10000 records, setup batches10 and reference
pages50. It failed with PostgreSQL QueryCanceled/statement timeout; cleanup was
verified. This does not replace the successful8786566 v5 receipt or establish a
passing current capacity/load check. Private pytest traceback collection was
changed from `--tb=no` to `--tb=short` atfc799d7 so closed failure diagnostics can
retain file/line and exception class without exporting SQL or values.

Read-only peer review identified a possible growing-plan risk: the reference
fold applies JOIN/RLS/filters before LIMIT and uses a nullable cursor predicate.
That is a hypothesis until the actual failing statement is located. No SQL,
pool, task or retry timeout was increased. Independent model review also
identified teardown's deletion-event peak, which insertion-only capacity
calibration does not cover. The optional checkpoint model remains a planning
estimate rather than a guaranteed filesystem bound; any1M trial must retain
hard owned-container caps and monitoring through cleanup. Existing review
services and activation flags remain unchanged.

Fresh external metadata verification at2026-12-08T20:51:33Z used the existing
Windows current-user DPAPI Sandbox credential and protected Environment
descriptor, with the current source clients. Actual
`QuilttProfileClient.verify_environment()` and `QuilttClient.verify_schema()`
both returned successfully, exit0: matching Environment, mode SANDBOX, API
version2026-04-01 and selected FinGoal response fields verified. No Profile was
created and no financial record was read. This is fresh metadata/contract-shape
evidence, separate from the accepted P1-15 synthetic transaction experiment; it
does not claim a new transaction/enrichment, delivery, production or rights test.

Full local available-history Gitleaks scan initially reported four historical
generic-api-key findings, exit1. A separate reviewer verified one invented
MockTransport-only fixture and three exact public source SHA256 values against
their recorded baseline Git blobs. Only four exact historical finding
fingerprints were added to `.gitleaksignore`; no file/rule/commit wildcard,
detector or severity threshold changed. Repeat `gitleaks git --redact=100
--no-banner --log-opts=--all --report-format json` at5c7c0a9 exited0 with zero
findings. The adjacent generic-key/synthetic-canary self-test also passed.
Restricted redacted reports stay outside Git; no matched value was published.

Local final repository validation:156 tests, exit0,21 disclosed Windows/tool
omissions; hygiene787 text files, zero errors, one binary/large file outside the
heuristic scan; all31 applied migration fingerprints unchanged. The local
load-support/matrix/CSV selection passed43 tests. An initial invocation without
the current-worktree PYTHONPATH failed collection; repeating with explicit
current API/domain paths passed. These local results do not replace Linux/native
full gates or the pending actual load profiles.

## Rolling-wave planning checkpoint — 2026-12-08

Separate read-only audit at0c7c5db confirms Phase2 is draft/provisional: no
`docs/implementation/phase-02/` pack or Phase2 reconciliation exists. ADR-024
accepts baseline Safe-to-Spend placement in Phase2 and predictive/scenario work
in Phase4; it does not approve formulas, the full pack or execution. Existing
PLAN-02-001 remains the reconciliation/pack proposal. Residual Phase2 specification
fallback text around §2.15.4 still permits deferring the entire estimator; reconcile
that text against the accepted placement decision without reopening it. Phase3
has a draft specification; no new speculative pack was generated.

The mandatory Phase1 denominator remains unknown, so no50/75-percent milestone
is asserted. P1-23 is explicitly selected optional work, outside mandatory closure;
P1-26 remains the separate independent phase review, with no report/acceptance
claimed. No separately approved higher-priority feature was found. Finish actual
P1-23/P1-25 verification before proposing that review; recommended task sequencing
and provider/admin/history research proposals add no artificial execution gate.

Handoff preserves the final0032/manual source and event/privacy compatibility,
unknown balance/history completeness, the exact8-field recipient projection and
default-off publication controls. Current1M geometry is one authorized workspace,
not the proposed future multi-profile analytics load;50 ASGI clients do not
establish network/dashboard P95. Repeated-deletion quarantine remains distinct
from successful repeated-backup recovery. These boundaries must survive Phase2
reconciliation and cannot be converted into claimed current capabilities.

## Full worker and final-unit evidence checkpoint — 2026-12-08

Actual full `verify-workers.py --evidence-dir ...` atfc799d7 completed531 tests
in1069.85s, exit0, zero skips; the strict worker profile accepted all531 identities.
Its sanitized XML and receipt were revalidated while the original checkout was
still clean before staging a later revision. The full backend and worker
functionality gates therefore pass at that source; all81 earlier broker-only
omissions have now actually executed. UI/reference-load/harness-only deltas keep
the API/domain and ordinary PG/broker regression inputs unchanged.

At52b3f5d the new full unit run passed838 tests plus10 unittest subtests in58.90s,
but its strict JUnit validator exited1: pytest reported848 suite tests while
emitting838 testcase records. A focused real XML reproduction confirmed14/4 in
the new capacity-budget module. No successful unit export or final unit-gate pass
is claimed for this run. Only that test module was converted to12 explicit pytest
cases with stable IDs, preserving all assertions and negatives. Focused actual
JUnit now has12 tests/12 records, zero failures/errors/skips. The validator and
minimum counts remain unchanged; a complete final-source rerun is still required.

Migration0032 is now fingerprinted after successful current/golden/clean/legacy
upgrade, genuine privacy restore and full worker checks. All31 applied predecessor
fingerprints remain unchanged. This registry update is not task acceptance.

## Final unit and functional-matrix verification — 2026-12-08

Atfb063a1588f56d5d1b9835583cfc740b90df3231:846 Linux unit tests passed in57.39s,
exit0, zero omissions; strict JUnit validation and source-bound sanitized export
both passed. Repository unittest ran160 tests/7.811s, exit0 with one disclosed
platform omission. Linux mypy passed142 source files; OpenAPI comparison exited0.
The new12-case capacity module fixes evidence representation only; no validator
or financial assertion was relaxed. Final scoped PG task checks also exited0;
browser/load checks remain in progress at this checkpoint.

Actual `p125_matrix_support.py --revision fb063a1...` consumed the retained
unitfb063a1, workersfc799d7 and goldenfc799d7 XML, exit0:40 requirements,49 distinct
selectors,1378 executed source cases, synthetic_only. Before aggregation, root
revalidated current unit evidence, original-source worker/golden receipt snapshots,
their XML/validator hashes and strict counters. `git diff --quiet` verified identical
API/domain, dependency locks, ordinary integration fixtures/harnesses, every
selected matrix test, catalog and source Phase1 requirements between those
revisions. The changed non-default load module was explicitly excluded from that
ordinary-fixture comparison; it is not used by the selected F1 cases. Its own
actual load execution is still required. This preserves each artifact's execution
revision and does not fabricate a single-revision full-suite run.

## First complete load set — fb063a1

Actual isolated receipts retain both passing and failing results; the operator
pipeline exits1 overall and no all-green load claim is made.

- Capacity passes:10000 rows, setup39.96s, DB42964659bytes, projected1M relation
  growth2619801600bytes, exact protected reference/event counts. CPU0.5 actual
  NanoCpus500000000; DB-loss and owned cleanup checks pass. The conservative
  all-WAL-unrecycled estimate9622369619bytes is a model, not resident WAL.
- The actual25000-record writer profile passes both full500-page50-row passes:
  elapsed590.45s/420.23s, per-page P951.391s/1.024s, zero errors, same canonical
  IDs/versions/transaction.created counts and exact totals. It retains unknown
  history coverage. Operations/s are pages/s including full verification time,
  not claimed records/s. DB-loss and owned cleanup checks pass.
- The100-connection case fails its exact aggregate assertion. Source inspection
  proves99 cloned fixture binding references differed from their canonical
  connection external IDs. The actual writer correctly quarantined those rows
  while truthfully completing the runs. The fixture correction preserves the
  expected100 facts and adds actual100 mapping/per-run accepted/created/issues
  assertions; it is not a product bypass or an expectation reduction.
- The webhook case fails its first ACK assertion because the new test expected
  HTTP200 while the accepted receiver returns204 with an empty body. It also
  left a temporary principal reference that caused teardown FK failure. The
  correction checks204/empty body and gives a dependent fixture ownership of
  assignment/restoration before either parent teardown. The original failure is
  retained; actual1000-event delivery still needs the corrected rerun.
- The configured-privacy API burst records2 successful responses/50,48 failures,
  error rate0.96, P952.469s; provider calls remain0. Original evidence does not
  retain individual status codes/stages, so no specific timeout is asserted.
  Source inspection identifies both global journal leases and same-session
  transaction serialization as possible limits. A diagnostic-only retry retains
  the exact workload/guards/targets, adds closed status/stage counters and a
  separately timed post-burst recovery read. No privacy/auth contract changed.

All failed profiles still verify nonce-owned resource cleanup. Their failures
are separate from the passing F1, financial/security, OIDC and P1-23 checks.
Fixture corrections/diagnostics are not passing native evidence until rerun;
the1M reference aggregate remains unexecuted at this checkpoint.

## Corrected load reruns — ca2e4f8

Actual isolated reruns retain the earlier failures. Capacity, connections and
webhooks pass; the operator pipeline exits1 because the API profile still fails.
Private receipts are under `deployment-records/p125-load-receipts/` on the
existing verification VM, named `<profile>-ca2e4f8.json`.

- Capacity:10000 rows, setup33.70s, DB42948275bytes, exact reference/event
  assertions pass. Projected1M relation growth2618163200bytes; the conservative
  all-WAL-unrecycled floor9617752819bytes remains a planning estimate.
- Connections:100 real canonical sources/facts pass with peak3 concurrent
  executions;37.92s elapsed, P951.382s/P991.425s, zero errors. The corrected
  binding identities agree with their real connections; no count was reduced.
- Webhooks:1000 verified events in10 signed requests of100, actual RabbitMQ/CLI
  completion and zero errors. ACK P95/P990.545s meets the proposed2s target.
  Notification completion P9596.11s is not an exact worker-start measurement;
  the30s start and60s incremental targets are not established by this result.
- API:50 simultaneous requests sharing one valid BFF session,10000 records and
 25-item local pages produce2HTTP200/48HTTP503; no401/403/500. P952.618s,
  P993.673s, error rate0.96, zero provider acquisition attempts. Closed counters
  show50 admission attempts,45 denials,5 admissions and20 journal-acquire
  unavailability observations; those categories are not interchangeable with
  proven SQL timeouts. Two requests reach and complete history.page. A separate
  post-burst read returns200 in1.466s, outside the50-request percentiles.

All four runs verify owned resource cleanup; DB-loss/readiness checks pass for
the three successful profiles. The failed API profile does not claim that later
check. Privacy admission, session guards, SQL/pool limits and the original0.5s
API target remain unchanged. This is a real configured-privacy performance
finding, not a successful load gate or evidence of unauthorized disclosure.

A separate explicitly selected50-session control is implemented in d540043:
each client uses its own real fixture login and matching cookie/header pair,
prepared before measurement. Actual selected/distinct counts are validated and
only numeric diagnostics are retained. It does not replace the failed default
one-session case. Local focused verification passes61 tests/247 subtests;
the additional native control and1M aggregate are pending at this checkpoint.

### Independent-session control — d540043

Actual `verify-phase1-load.py --profile api --api-session-count 50` at
`d5400430deb2305ff5cba0a9bf6fff96b441a88e` fails the unchanged load assertion.
The protected `api-50sessions-d540043.json` receipt verifies50 selected and50
distinct sessions of the same fixture actor/tenant, prepared in1.765s before
measurement. This is not50 users or real IdP/browser/network load.

It again returns2HTTP200/48HTTP503, no401/403/500, zero provider calls;
P953.397s/P994.189s, elapsed4.270s. Counters show40 admission denials,10
admissions,22 journal-unavailable observations and2 completed history reads.
The independent post-burst read returns200 in0.958s. Owned cleanup is verified;
the later DB-loss check does not run after the failed load gate.

Separate sessions therefore do not remove the overload. The shared privacy
journal/admission path needs a focused follow-up; these observations alone do
not attribute every503 to a specific lock or establish a safe code change.
The failed shared-session and independent-session receipts are both retained.
No auth/privacy contract, retry policy, target or timeout was changed.

## Maintainer deferral and review handoff — 2026-12-08

The maintainer explicitly instructed: postpone load testing on the current weak
machine. Stop further load runs, cleanup experiments and performance work now.
The1M aggregate was never executed. Its proposed cleanup candidate df4fbca and
any isolated follow-up remain outside the integrated review branch; no native
cleanup proof or1M result is claimed. Existing load harnesses/guards and all
successful and failed receipts are preserved for a later bounded restart.

Resume only on a representative, explicitly selected test environment with fresh
source-bound capacity evidence and agreed measurement geometry. Do not infer
that more hardware alone fixes the observed privacy admission overload; its
precise cause and correction remain open. Keep the0.5s API/2s ACK assertions and
mandatory financial/security checks. This is a documented performance deferral,
not a passed load criterion, task acceptance, phase acceptance or production claim.

Functional handoff: all40 F1 requirements have actual source-qualified evidence;
846 Linux units,531 real PostgreSQL/RabbitMQ cases, exact10k writer replay,
clean/legacy/privacy restore,8 scoped integration cases, actual OIDC,12 browser
preview cases and128 web tests/build pass at their recorded revisions. P1-23 is
separately in review. Final integrated product sources/ordinary regression inputs
remain those tested above; later changes add load diagnostics/documentation only.

After stopping, a read-only native check confirms the verification lock is free,
zero active load operators, zero remaining P1-25 containers, and public HTTPS
`/health`200 plus `/ready`200. Review/synthetic publication4895818/schema0031
remains unchanged; no new provider/worker/privacy activation or deployment.

Documentation impact: update this report, manifest, task spec, F1/load matrix,
phase README, ROADMAP and load runbook together to show review with explicit
load deferral. No accepted ADR or source-phase performance obligation is silently
rewritten. P1-26 remains the independent phase review; no next-task or Phase2
execution is started. No new credentials or user action are required now.

## Maintainer acceptance — 2026-12-08

Status: completed. Closure mode: maintainer_accepted. The maintainer explicitly
accepted P1-23 and P1-25 at source1ac0cfa7f7f51fcda3a6ac5d945008691470f25c,
with further load testing deferred on the current hardware, and authorized push,
main integration and publication to fincopilot.rootnode.cv as review/synthetic.
All earlier failures and source-bound evidence remain intact; API performance
is not reported passed, the1M aggregate is unexecuted, and no security/financial
assertion is waived. P1-26 phase review is separately assigned, not accepted.
