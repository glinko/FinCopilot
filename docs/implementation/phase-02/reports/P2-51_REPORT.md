# P2-51 — Registration and organization readiness

**Completed, implementer_verified** under the [step policy](../../STEP_ACCEPTANCE_POLICY.md) at 5839bae3 on codex/p251-readiness in p225-plaid, from 455b0c7b.
The maintainer accepted P2-32, P2-33 and P2-34. Dispatch is limited
to P2-51, synthetic L0/L1. No live brokers, mail, SMS, direct Plaid,
load tests, phase acceptance or real delivery. The review publication
is a separate operation pinned before the test changes.

## Baseline and plan

CR-0001 is closed. Reuse approved ADR-014/025/026 and ADR-029 through
ADR-036, P2-22 privacy, P2-38–50 identity and management, P2-15 staff
analysis and P2-31–36 tenant authorization. Ruff on 21 changed Python
files, schema and generated client comparisons, repository syntax and
the 44-step local projection passed before changes. No new role, migration,
service or API is required. The isolated browser covered empty staff results
but lacked populated multi-customer reads with narrower profiles. Add
restricted synthetic fixtures and exercise the existing UI, verify release
refusal and repeat owned issuer tests. Revert test-only files for rollback.

[Registration evidence](P2-51_REGISTRATION.md) and [story ledger](P2-51_STORIES.md)
distinguish earlier evidence from current tests. P2-52 and independent
phase approval remain separate. PLAN-03-001 and PLAN-04-001 retain their
current preparation status.

## Source and evidence boundaries

The [published revision](../../review-environment/P2-34_PUBLICATION.md) b6e951af
contains the web builder memory fix. The readiness work at f8369eb4 and
f1297171 adds only tests, test controls and documentation. No change to
application sources, deployed profile, issuer implementation, schema,
migration p233_0069, client or role contracts. Compare with
`git diff b6e951af f1297171 --stat`. The isolated Linux checkout at
f8369eb4 used the f1297171 test overlay. Application fingerprints matched
the release images. The harness pins Keycloak 26.8.2 and checks its catalog.
Three parallel contributions covered the case ledger, synthetic staff fixture
and offline release guards. [Management checks and recovery](P2-51_MANAGEMENT.md)
map TA-01–20. Threat model and retention guidance now identify the combined
contact, session, staff and test evidence risks.

### Local commands

Run from the checkout with project Python and API and financial-domain source
directories on PYTHONPATH. Exit 0 for all listed checks. Linux file selection
below, Windows used Get-ChildItem and the same expression on test filenames.
Windows passed 1300 and skipped 39. Linux passed 1339 without skips. The
registration guard subset and baseline are in the registration index.

```sh
files=$(find tests/backend/unit -name 'test_*.py' | grep -E '/test_[^/]*(social|broker|phone|email|identity|staff|dashboard|organization|management|navigation|publication|brand|statistics|registry|operations|incident|presentation|enroll|tenan|oidc|capture|privacy|delegation|registration_readiness)[^/]*\.py$')
.venv/bin/python -m pytest -p no:cacheprovider --tb=no -q $files
ruff check --no-cache $(git diff --name-only b6e951af f1297171 -- '*.py')
ruff format --check --no-cache $(git diff --name-only b6e951af f1297171 -- '*.py')
python -X utf8 scripts/export-openapi.py --check
pnpm --filter @fincopilot/api-client run check:generated
python -X utf8 scripts/check_repository.py --syntax
git diff --check b6e951af
cd apps/web
files='tests/management-accessibility.mjs tests/platform-registry.mjs tests/organization-management.mjs tests/staff-readiness.mjs tests/tenant-identity.mjs'
node node_modules/eslint/bin/eslint.js $files
node node_modules/prettier/bin/prettier.cjs --check $files
```

### Isolated issuer and browser

Linux, real owned PostgreSQL, Redis, Keycloak, API, web and browser. Each
row uses `.venv/bin/python -u scripts/verify-tenant-identity.py` and exactly
the indicated flag. As in P2-48 an in-memory launcher set JAVA_OPTS_APPEND
to -XX:TieredStopAtLevel=1 for the disposable issuer only. No deadline,
permission policy or outcome assertion changed. The second group below
records retry outcomes. The VM verification lock serialized runs.

| Flag | Exit | Observed |
|---|---|---|
| --platform-registry | 0 | Bootstrap, admin acceptance, member changes, private settings, approval and publication, dashboard presets, scoped operations, staff and protected statistics. |
| --social-google | 0 | Internal Google broker, verified browser flow and cleanup. |
| --social-apple | 0 | Internal Apple broker and isolated signing fixture, verified browser flow and cleanup. |
| --social-facebook | 0 | Internal Facebook broker, verified browser flow and cleanup. |
| --email-action-expiry | 0 | Expiry mode with native actions and capture checks. |
| --customer-enrollment | 0 | Explicit registration and enrollment, dual organization sessions and legacy financial/identity regression. |
| --capture-delivery | 0 | Internal capture with repeated hosted registration, financial, membership and privacy checks. |

The initial disposable database startup failed with unreadable checkout
mounts. Restored read permissions on tracked fixture inputs behind the
private checkout. The staff seed then failed at role selection and exact
amount validation. Use the existing isolated bootstrap administrator only
to prepare synthetic identities, select the app role for financial work and
supply currency and exponent. A focused disposable migration/seed probe
confirmed SQL success. A further startup failure preceded the successful
registry run with the JVM option above. All these attempts exited 1 except
the SQL success probe and final registry pass.

The verified administrator saw three accounts and their three transactions
from two consenting owners including one later source. Two other owners
without agreement or source rights were excluded from rows and counts.
A participant could access only a delegated account or transaction scope.
Wrong tenant, out-of-period, unrelated customer and different account
requests failed. After withdrawal, focus cleared rows and reads failed.
Statistics-only access returned grouped data without either individual
endpoint. Mobile and keyboard checks include accessible roles and names
and sampled 4.5:1 text contrast. Manual assistive-device testing and
general WCAG certification are outside these automated observations.

[Main CI](https://github.com/glinko/FinCopilot/actions/runs/50224163561)
provides unchanged application, backend integration and hosted frontend
regression evidence. Quality and browser jobs passed. The database job
recorded 944 passing current cases plus 81 dedicated broker skips, golden,
clean, recovery and privacy restore, then cold RabbitMQ readiness.
The aggregate job timed out during workers. The image audit also failed.
Neither is counted as a green CI result.

### Dedicated broker coverage

On the isolated Linux VM, the 81 cases omitted by backend-current passed
in 521.96 seconds, exit 0. This was a **focused** replay, not a complete
second workers job. The in-memory driver used verify-workers.py with test
image 5b4a9e4ae6e4, current API/domain sources and scripts/tests mounted
read-only, the harness source hash checks, real PostgreSQL and RabbitMQ,
the same 1800 second limit and nonce-scoped teardown. Selection and JUnit
validation inside that driver were equivalent to the following.

```python
import runpy
import subprocess
from xml.etree import ElementTree as ET

cases = sorted(runpy.run_path("scripts/ci-pytest-evidence.py")["BROKER_TESTS"])
nodes = [module.replace(".", "/") + ".py::" + name for module, name in cases]
subprocess.run(["python", "-m", "pytest", "-q", "--tb=short", "--maxfail=1",
                "-p", "no:cacheprovider", "--junitxml=/tmp/ci-pytest.xml", *nodes], check=True)
rows = list(ET.parse("/tmp/ci-pytest.xml").getroot().iter("testcase"))
assert len(rows) == 81
assert sorted((r.get("classname"), r.get("name")) for r in rows) == cases
assert not any(t.tag in {"failure", "error", "skipped"} for r in rows for t in r)
```

### Retry outcomes

- --broker-lifecycle passed on repeat, exit 0, with broker assertions and
  resource removal. Earlier startup attempt exited 1 before catalog proof.
- --phone-lifecycle passed at 5839bae3, exit 0, including recovery, contact
  change, negative codes, old session denial, quota, log checks and cleanup.
  First attempt failed with the isolated sink source unreadable by its
  container UID. A second exited 1 at the combined login wrong-challenge
  stage. The exact substage did not reproduce. Added only allowlisted
  diagnostic stages for rejection, session denial, capture denial and
  final checks. No change to the assertions. Also ran ESLint and Prettier
  on tests/phone-lifecycle.mjs and Ruff on scripts/identity-phone-harness.py
  (exit 0). This overlay affects only the phone check.
- A local output filter had a quoting error and exited 1 before collecting
  evidence. Corrected it before the final runs. No result inferred.
- --email-lifecycle first rejected a concurrent refresh as invalid_grant
  without demonstrating overlapped issuance. The second run stopped at an
  issuer state request. Both exited 1. Neither counts as successful proof.
  The third complete run exited 0. It reached the full recovery and contact
  checks, the issuer restart, and the subsequent tenant, finance and privacy
  browser regression. Cleanup succeeded. Scheduling remains variable.

## Disposition

All ten internal modes have successful results at the tested source, with
phone-only diagnostics added in 5839bae3. The browser ran against synthetic
identities and private capture. No external sender, hosted social application,
production rollout or independent Phase 2 approval. No direct Plaid or load
testing. The [registration index](P2-51_REGISTRATION.md) carries the real
TR-04/05/06/07/21 L2 and TR-24 L3 obligations to Phase 3 and Phase 7.
Follow up the combined CI time budget and existing API audit findings
separately. The local checkpoint moves to P2-51. The portal stays at P2-34.

Maintainer accepted P2-51 on 2026-12-18 at 1495809d for the isolated synthetic scope. External provider checks and Phase 2 acceptance remain separate.
