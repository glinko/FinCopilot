# Maintainer continuation batch — 2026-12-14

Authority: the maintainer supplied login `Alex` after the offer to configure
separate organization access, then explicitly requested completion of the nearest
plan: focused CI repairs, remaining P2-25 work, and P2-40/41/42. This authorizes
the named implementation batch, not Phase2 acceptance, load testing, paid usage,
external mail/SMS, real banking/customer data, or unrestricted production access.
Existing accepted P0-14 and advisory-dependency policies remain unchanged.

## Baseline and coordination

Integration worktree: `C:/Users/admin/.codex/worktrees/p225-plaid/FinCopilot`, branch
`codex/p2-25-plaid-integration`, initial clean local344d6c1. Main1981ecb adds only
publication documentation over tested/deployed6fe9385; review runtime0055 remains.
Reports, manifest, shared auth/session/app integration and generated client are
owned by the root integrator. File owners must freeze their changes before
checkpoint integration; native jobs on the weak VM are serialized by the existing
verification lock. No source/test evidence is relabeled across revisions.

| Work stream | File ownership / scope | Current evidence |
|---|---|---|
| CI backend + preview | `verify-tenant-identity.py`, `verify-backend.py`, `test_synthetic_demo.py`, new focused compatibility tests | Docker28 inspect flag incompatibility identified; backend activation root cause still unknown, diagnostics first |
| API image audit | Existing immutable approved API image, private fresh Grype report under both operation/resource locks | Historical CVE counts cannot label current failing scan; no threshold relaxation |
| P2-40 + minimal P2-49 prerequisite | New public-brand modules/tests and reserved migration0056 only | Existing protected settings stay protected; no full P2-49 completion implied |
| P2-25 / P2-41 / P2-42 integration | Root owns provider experiment, shared auth/frontend, subsequent migration0057/0058 allocation and reports | Genuine hosted provider flow, explicit verified join and fresh issuer/password/recovery evidence required |

P2-40 can use a minimal publication kernel without waiting for all P2-49. The
later full enrollment and email tasks retain their own acceptance evidence; a
registration toggle is not either task's implementation. Publication policy and
auth intent are version-bound; closed enrollment must not disable legitimate
existing-member login. Enrollment must use fresh validated contact proof, never
a cached non-null `Principal.email`. Reset/contact changes must actually invalidate
old sessions; an action URL/status hint alone is not such proof.

## Alex: completed bounded manual review admission

The genuine live issuer has exactly one enabled username matching the supplied
login and exactly one existing application principal bound by issuer+subject.
Before admission: zero tenant memberships and zero financial memberships. Under
the existing operation lock and one guarded SQL transaction, the operator added
exactly one `tenant_user` membership in the explicit active `fincopilot` tenant.
After admission: one customer membership, zero financial memberships, zero
management grants. No user identity, email verification, password, bank consent,
staff role or existing source access was changed. This explicit maintainer/manual
review admission does not implement public automatic enrollment or use email as
an identity key. The actor may create only their own authorized workspace through
the normal UI. Protected before/after receipts are retained in deployment-records;
no identifiers or credentials are copied here.

## Validation and closure boundaries

CI56 is a real failed baseline: backend activation of the maximum24-month
small_business demo failed before reset (751passed/67skipped/1failure/1error);
frontend preview failed before boot after hosted identity passed; API-image audit
returned2 at the unchanged High gate. A cause is not inferred from a generic
OperationalError or from historical scans. Keep the accepted native receipts and
actual hosted failures distinct. All relevant current-source fixes need actual
checks; no skipped assertion, fake provider callback, capacity increase without
evidence, SQL timeout change or scanner waiver is authorized.

This record is the batch coordination/handoff, not a completed-step report.
Each named task retains its full spec/report and verified closure requirements.
P2-52 remains the independent phase approval carrier. Load testing stays deferred.

## Current CI67 history-scan diagnosis and internal import evidence

CI67/sourcef6be3e3 passed quality (2839Python/624frontend), hosted browser,
876restricted DB cases with81enumerated broker-only skips and957real worker
cases, plus actual protected migration/restore. Security failed specifically at
`gitleaks-history`, before image/dependency scanning; its aggregate stays failed.
Historical64High counts cannot describe that run's unexecuted image audit.

The exact finding was an invented verify-email JWT vector introduced in
`d0e3f4558783eb92265ca89b1c87c7d9547ee038`, browser lifecycle test line419. Root
independently decoded it and compared it to the previously reviewed capture test
vector: RS256 header, only a typ payload, literal nine-byte signature, no identity,
audience or expiry and no valid RSA signature.15b4b0f adds only that exact
historical fingerprint to the existing reviewed list. Actual pinned8.30.1
Gitleaks scan over293bundled refs subsequently returns0/zero findings. The
unchanged canary test still rejects both neighbouring invented generic key and
synthetic marker. No detector, threshold or broad path/commit exclusion changed.
Private scanner reports remain mode-restricted; no detected values are published.

At the same15b4b0f source, actual restricted Quiltt-origin/import integration
passes106cases/zero skips. The106include36mandatory origin/import cases and70
existing connector/account/lifecycle cases. Exact source-bound receipt/XML and
strict validation are retained privately. Genuine BFF/current Owner, restricted
worker/canonical import, source Money, balance uncertainty, second-read invariants
and consent-revoked-before-commit pass with only vendor HTTPS simulated. This
does not claim a genuine hosted bank/import or broker delivery for the helper.
Stopped-DB readiness503/liveness200 and exact owned-resource cleanup pass.

## Focused checkpoint validation

Windows, 2026-12-14: `C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -X utf8 -m pytest tests/repository/test_ci_runtime_compatibility.py tests/repository/test_api_native_provenance.py tests/repository/test_security_image_summary.py -q`: exit0,36passed,3POSIX-only skips,70subtests. This checks compatibility/diagnostic projections and native-provenance negative cases; it is not actual patched-image or PostgreSQL evidence.

The preview fix removes the unsupported Docker28 inspect flag while still requiring Linux/amd64 and the exact source fingerprint. Backend activation diagnostics retain the original exception and report only closed SQLSTATE/function names and bounded owned PostgreSQL capacity categories. The activation cause remains unknown until a fresh hosted reproduction. Image-scan failures retain the unchanged High gate and emit a bounded validated CVE/package summary, never raw reports.

A fresh scan of the approved old API image found68High matches (21unique High CVEs); the candidate Debian libc6/libc-bin u6 update addresses four matches with an available stable fix. Remaining matches and the patched-image result require actual current-source scanning. The same-feed approved web scan passed with0High/0Critical. Protected reports remain on the server. The exact temporary3.8GB scanner database was removed after scans under ownership/resource locks; application data/images were preserved and free space recovered to5.25GB.

The official mutable Quiltt SDK asset changed, causing the existing SRI pin to fail before a Profile could be created. Only the verified integrity constant changed. An actual Chromium request loaded the new asset with the application CSP; required methods were present, metadata beacons were blocked by the existing connect-src policy, and no Profile/session-management requests occurred.23focused frontend tests passed. This does not claim an actual connected bank/import/cleanup result.

The new P2-40 kernel files remain outside this focused checkpoint pending integration and restricted-database/browser validation. No task-completion state or runtime deployment changes in this checkpoint.

## Hosted CI58: actual result at107fc53

[Run58](https://github.com/glinko/FinCopilot/actions/runs/49353071656) completed with quality and isolated hosted identity/browser passing. The earlier Docker28 inspect incompatibility is resolved by actual hosted execution. The complete run is still failed: backend and the unchanged API image High gate failed; the aggregate gate correctly failed as a consequence.

Backend returned751passed/67skipped/1failed/1error in513.34s. Closed owned diagnostics now prove PostgreSQL exited1 without OOM and its bounded logs contain `No space left on device`; counters were unavailable because the process had exited. Activation of the maximum small-business demo still failed before reset. This identifies the test storage failure, rather than a financial authorization defect or SQL deadline. The next candidate replaces only that harness's192MiB PGdata tmpfs with a fresh nonce/project/source-labelled disposable Docker volume. Normal384MiB and Golden768MiB process memory envelopes, CPU and SQL/request deadlines are retained. Exact ownership/consumers/mounts are verified before use and deletion; each profile still starts a fresh database, and cleanup failures preserve original test failures. Local ownership/diagnostic suite:33passed,56subtests,exit0 (Windows); no native storage-fix pass is claimed yet.

Actual changed API image built and its native provenance check passed in hosted CI. Fresh scanner result:0Critical/64High/72Medium/14Low/74Negligible/0Unknown. Four High matches from the old image are removed; all remaining reported High rows have no fixed version in that feed. Scanner exit2 remains a real failure, no suppression or threshold reduction. The previously same-feed web0High/0Critical result applies only to its unchanged approved image, not a skipped hosted web stage.

The independently audited P2-40 kernel and P2-41/42 implementation files remain excluded from this focused CI checkpoint. No main merge, deployment, step or phase acceptance is implied.

## Actual managed run4 / second SDK revision

Frozen source107fc53 reached genuine browser registration/login, explicit fixture
customer enrollment and a UI-created owned empty Personal workspace. The exact
run was durably armed before provider acquisition. Full Chrome then refused the
SDK on SRI: the official CDN returned a second64270-byte body. Its current Chrome-
like and standard-Agent requests match; byte-exact comparison shows only the
40-byte embedded vendor revision changed. This is content drift, not evidence of
an authentication or banking failure.

The owned carrier status proved0Profile intents; explicit cleanup returned clean,
removed its owned directory/containers and exact tunnel, and the separate test
browser/driver was closed. No bank connection, token issuance or canonical import
is claimed. The earlier run3 stopped at PostgreSQL startup before Profile creation:
a public tracked init script inherited0600 from checkout preparation; its exact
Git contents were verified before correcting only that file to0644. That failed
attempt and subsequent cleanup are retained, not relabeled as provider success.

The next compatible SDK candidate retains mandatory SRI with only the two byte-
reviewed hashes. An actual Chromium smoke with the current application CSP passed:
all3required methods exist,0provider-management requests/responses,2blocked
connect-src violations,0Profile creation.48focused UI/SDK/global-login tests pass.
Any third unreviewed body still fails; no unpinned fallback or CSP change exists.
Detailed minimized evidence is in the SDK audit and revision-drift JSON.


## CI59 and actual managed run5 (2026-12-14)

At71eefd0, [CI59](https://github.com/glinko/FinCopilot/actions/runs/49357576353)
passed Python/web quality, actual PostgreSQL/worker invariants and hosted
OIDC/browser. This is current native evidence for the disposable storage fix.
The security job and aggregate gate remain failed at the unchanged64High API
threshold; this is not a green overall run or a security waiver.

Frozen8fd2200 run5 used genuine isolated Chrome signup/login, explicit tenant
membership and a UI-created empty Owner workspace. Mandatory two-hash SRI loaded
and the actual Quiltt hosted modal opened. The five-minute BFF session expired
before bank selection completed. Exactly one committed Profile intent existed;
no connected Plaid bank, account setup or financial import is claimed.

Default stdlib cleanup calls observed403, whereas the same key and fixed endpoint
through httpx2 returned200 with matching Sandbox/environment/API version. The
underlying upstream transport discrimination is not established. The owned
Profile's stable committed UUID was reconciled to its remote creation identity,
sessions were confirmed cleared, deletion and subsequent GET404 were verified
using the same guarded cleanup port with a verified-TLS/no-proxy/no-redirect
httpx2 opener. A second read confirmed404. The stale original operator was
stopped by exact owned process identity before final reconciliation; its
in-memory metadata was not substituted for durable cleanup evidence. Fresh
cleanup-only recovery returned0 and removed only the exact owned directory and
containers; the exact tunnel/test browser/driver were closed. No uncertain
Profile creation or DELETE was repeated. A transport repair now uses the same
application HTTP stack by default, preserving all ownership/version/bounds and
single-mutation fences;29offline tests/32subtests pass. A fresh hosted flow is
still required.

## Subsequent isolated entry/identity verification

Maintainer explicitly approved ADR-031 option A only on the isolated test stand;
the permanent portal retains the existing review/synthetic runtime. The native
805147b carrier reaches actual verified email/password signup, fresh password
login, two independent pre-change SSO/BFF/bearer200 checks and unrelated200, then
fails in reset preparation. No complete reset, all-old revocation, P2-41 admission
or P2-42 closure is claimed. Each failed run's exact resources/private capture
were cleaned with log checks and no findings; detailed failures remain in P2-42.

Current9ea8889 CI passes2687Python units/600web tests/229typed sources and the
hosted identity/browser job with57preview tests. Its security gate remains failed
at0Critical/64High; backend/worker was still running at this checkpoint. A separate
strict35-case entry SQL diagnostic is prepared, with no omitted mandatory cases
or changed SQL/resource/scanner limits. It is not full regression evidence.
New CLASSIC/MODERN branded continuation and private lease/offline carriers retain
their actual local versus still-pending native evidence. No main merge, permanent
deployment, load run or phase acceptance follows from these checkpoints.

The9ea8889 complete DB/worker job subsequently passed865DB cases/81permitted
broker-only skips,946real-broker cases/zero skips, golden/clean/recovery/privacy,
protected nonempty0006→p241_0057 restore and stopped-DB readiness. The ordinary
hosted browser and quality jobs also pass. Security/aggregate stay failed at
0Critical/64High. New native email-reset and branded-mode extensions still need
their actual subsequent source-bound proof; no task state is promoted here.

## CI at659a201: complete current verification

[Run49392385561](https://github.com/glinko/FinCopilot/actions/runs/49392385561), source659a20102964530f1c8667583b7e6e99a927a96f, completed: quality, PostgreSQL/worker invariants and hosted identity/browser passed. Actual quality returned2795 Python tests,600 frontend tests and a production build. Native backend returned865passed/81 strictly enumerated broker-only skips (backend-current946cases), followed by946worker cases/zero skips through real RabbitMQ. Golden/clean/recovery/privacy-restore profiles each passed; protected nonempty upgrade/restore preserved identifiers, history, currency totals and RLS/ACL. Stopped database readiness503/liveness200 passed. Hosted public brand proof contains all11 required true fields, including saved CLASSIC/MODERN preservation, and57 preview cases passed. Resource cleanup passed.

The security job and aggregate gate remain failed: the unchanged High threshold still rejects the API image. This entry does not claim an overall green run, step/phase acceptance, a merge or a runtime deployment. Current harness-only follow-up201960e has separate native verification in progress.

## Authorized working-branch integration and completed CI68

The maintainer explicitly authorized local main-to-working-branch integration and
push. The single Phase02 README conflict retained both the current29 completed
implementation steps and the separate27-step published portal checkpoint.
Merge2c5edf5e794b4146ac61f3ce88ce2d151018a224 is pushed only to the working
branch; main997a46d and permanent portal6fe9385 remain unchanged. Draft PR10 is
open; this approval did not authorize a feature-to-main merge or deployment.

[CI68](https://github.com/glinko/FinCopilot/actions/runs/49421312898) at2c5edf5 is
complete. Quality passes2872 Python unit cases plus120 separately invoked
repository checks,624 frontend cases,8 progress contracts, types/generated
checks/build. PostgreSQL passes878cases/81 strictly enumerated broker-only skips
(backend-current959cases); actual RabbitMQ/worker passes959/zero skips. Golden,
clean, recovery and privacy-restore profiles pass; protected nonempty0006→0058
dump/restore/replay preserves stable IDs/history/exact currency/RLS/ACL, and
stopped-DB readiness503/liveness200 passes. Hosted identity/browser passes all11
public brand booleans, saved CLASSIC/MODERN, explicit refusal→fresh read→acceptance
and withdrawal, and57 preview tests. Owned resource cleanup passes.

Security and aggregate remain failed. Full-history Gitleaks and its unchanged
negative canaries pass; JavaScript/Python High/Critical audits pass. The fresh
API image has0Critical/64High/72Medium/14Low/74Negligible/0Unknown and fails the
unchanged gate (api-image exit2). Web-image scanning is not reached, so no new
web-image result is claimed. No manual dispatch, billing-limit change, threshold
relaxation, load run, phase acceptance or permanent deployment occurred.

## Later owned provider and diagnostic checkpoints

Run11 at e73f782 completes genuine Plaid-through-Quiltt Sandbox callback and14
canonical account metadata records. The private helper serves Next404 through
the web path, then sanitized500 through the existing owned API gateway. No
transaction/balance import action or second-read proof is claimed. One bounded
descriptor is not extended. Its actual stopped-API cleanup retry reconciles
known-created Profile404 without repeating DELETE, returns clean/exit0, removes
exact resources and tunnel/browser; six shared review services remain healthy.
The P2-25 report preserves failed earlier attempts and the concrete cleanup fix.

Atf6100878c61a6900bfc6faeb0792164c3fdbab3a, actual command
`.venv/bin/python scripts/verify-backend.py --isolated-only --quiltt-origin-checks --evidence-dir /srv/fincopilot/deployment-records/p225-helper-f610087-r1`
returns0:106passed/zero skips,115.11s (whole carrier168.01s). This includes genuine
cookie-only HTML/JavaScript GETs before canonical import under real PostgreSQL,
unauthenticated/foreign actor denials and zero provider calls when serving the
page; only upstream acquisition responses are mocked. The managed500 cause is
still unproven. A fixture-only exact-prefix gateway overlay repairs the confirmed
routing gap without modifying the product gateway, ports, networks or authority.

At39f1a3f, the actual revised producer profile passes109 PostgreSQL cases/zero
skips, including all39 mandatory origin identities and the RLS-hidden secondary
scope case. The same source passes clean/recovery/privacy restore and protected
nonempty0006→0059 upgrade/replay, exact facts/history/currency/RLS/ACL, stopped-DB
readiness503/liveness200 and owned cleanup. Commands and pinned private status
receipt are recorded in P2-25_REPORT.md. These are controlled upstream responses,
not a hosted banking pass.

Owned run12 atd762cf7 confirms the new gateway returns unauthenticated helper401,
genuine signup/admission/empty workspace and actual Plaid Sandbox modal/bank
selection. Its unchanged300-second session expires before the bank callback;
no import/replay is claimed. A pre-resource disk refusal was resolved by removing
only two exact unused immutable leaf cache records under both operation locks;
the same prepared intake was retried and image/container/volume inventories were
preserved. One bounded upstream deletion is reconciled with exact Sandbox GET404;
cleanup exits0, exact resources/window/tunnel are gone and six shared review
services remain healthy. P2-25 and full P2-42 remain in progress. The revised
native credential-rejection-marker probe atd762cf7 is running separately, not
reported as passed. No permanent deployment or main merge is authorized here.

## Follow-up on the two parallel work streams

P2-25 run 13 verified a managed Plaid connection through Quiltt, 14 balances
and 275 transactions from 11 pages. Temporary unavailability left the run
incomplete. No replay was attempted. The fixture was cleaned. The balance
completion guard and single delayed page retry now have 73 passing local tests.
P2-42 reached old-password and session denial twice. The held-code outcome
remains unconfirmed. The subsequent timing experiment stopped earlier and its
ordering change was withdrawn. See both task reports for exact sources and
limits. Neither step is closed.

[CI 69](https://github.com/glinko/FinCopilot/actions/runs/49444626742) on
05aa670 predates these local changes. Quality and hosted browser passed.
The database job reported 881 passed and 81 broker-only skips, then later
ended cancelled before complete worker verification. Security failed on
the API image at 0 Critical and 64 High. Aggregate failed. No deployment,
load testing or phase acceptance occurred.

## Parallel follow-up at 0724329

Local branch codex/p2-25-plaid-integration, base 3f29de5. Isolated fixture
and test changes only. No migration or shared configuration change.
Rollback consists of reverting the fixture changes after owned cleanup.
Both tasks retain in_progress. No Phase 3 or 4 scope change.

Windows, repository virtual environment, API and financial-domain src
on PYTHONPATH. The following commands exited 0, with 507 Python tests
and 68 Node contract tests. The Node contracts do not run a real issuer.

```text
python -X utf8 -m pytest tests/repository/test_quiltt_hosted_import.py tests/repository/test_quiltt_hosted_import_carrier.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_identity_capture_harness.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_revocation_lease_harness.py tests/backend/unit/test_identity_revocation_leases.py -q --tb=short
node --test --test-reporter=dot tests/browser-contracts/contact-revocation.test.mjs tests/browser-contracts/credential-revocation.test.mjs tests/browser-contracts/revocation-leases.test.mjs
```

Ruff check and format --check passed for the seven changed Python files
from 8cc890e through 0724329. Prettier checked the browser lease module and
its contract test. ESLint passed on the module. The local helper preflight
covers six owner/group/other permission cases. The hosted checks used earlier
sources specified in each report. No load test, push, merge or deployment.

## Wider regression on e8a20be

`python -X utf8 -m pytest tests/backend/unit -q --tb=short` on Windows with
workers/src also on PYTHONPATH exited 1 with 2853 passed, 41 skipped and two
failures. The blob test requires O_NOFOLLOW and the progress sync uses fcntl.
On the isolated Linux checkout at the same source,
`.venv/bin/python -m pytest -q --tb=short tests/backend/unit/test_portal_content.py tests/backend/unit/test_progress_snapshot.py tests/repository/test_quiltt_hosted_import_carrier.py`
passed 66 tests, exit 0. The full Windows unit command is not green.
`node --test --test-reporter=tap tests/browser-contracts/*.test.mjs`
reported 176 passed and four Linux-only skips on Windows. Linux reported
179 passed, one non-Linux skip. Neither run reported a failure. Counts
overlap with the focused tests above. The full identity check is separate.

## Final focused checks

At d0c9b2c the focused pytest command above with
`tests/repository/test_customer_enrollment_mode.py` added passed 513 tests
and 129 subtests, exit 0. The Windows browser contract command on the same
JavaScript at 7b17f17 reported 179 passed, four Linux-only skips, zero failures.
Ruff and formatting passed on the two budget changes. The full identity
suite and partial hosted integration have separate results in the task reports.

The full isolated run 14 at d0c9b2c passed on 2026-12-15. See
[P2-42 run 14](P2-42_LIFECYCLE_R14_EVIDENCE.json) for the unobserved notice
and open coverage. P2-25 still requires a completed hosted initial read and
repeat, plus separate resolution of the deferred direct path.
