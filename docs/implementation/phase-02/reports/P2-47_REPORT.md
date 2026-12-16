# P2-47 — Facebook internal sign-in

Status: completed, maintainer_accepted on 2026-12-16 after implementer verification for isolated L0/L1 at 90870f06. See the final verification below.

Initial record 2026-12-16 · in_progress · codex/p2-25-plaid-integration · p225-plaid worktree.
Clean source baseline 804b8f4c. The maintainer requested concurrent
P2-45 and P2-47. [P2-39](P2-39_REPORT.md) and [P2-44](P2-44_REPORT.md)
supply the existing configuration and linking contracts. The [previous
520-test baseline](../SOCIAL_INTEGRATION_PREPARATION.md) covers neither
provider. [ADR-034](../../../decisions/ADR-034-isolated-social-brokers.md)
is a proposal for the next issuer and admission changes.

## USR-02, internal protocol only

R2-FACEBOOK-01 uses OAuth codes, app-scoped opaque subjects and a
private token inspection and profile contract. Tests cover cancellation,
partial permission, missing email, invalid app, profile mismatch, revocation,
expiry and single redemption. No ID token is synthesized. Inspection is an
internal test interface. A real broker must still enforce those checks.

See [fixture](../../../../scripts/owned-facebook.py),
[unit cases](../../../../tests/backend/unit/test_owned_facebook.py)
and [shared private HTTP transport](../../../../scripts/identity-social-server.py).
One-time handles and short-lived codes stay in memory. Loopback tests use
synthetic credentials. Identical email and subject strings on the two
fixtures do not make their codes interchangeable. This does not establish
isolation of persisted links. No application, issuer, API, schema, provider
registration, deployment or hosted credentials changed. Stop the disposable
process to discard state. No database rollback required.

## Evidence and outstanding work

Windows PowerShell, repository virtual environment. The first combined
selection passed 552 tests. Adding loopback and progress checks produced
588 passes and one failure (exit 1). Windows lacks fcntl for
test_failed_sync_preserves_last_valid_snapshot_and_shows_staleness.
Two SSH attempts to the test VM timed out. Repeat on Linux. Local snapshot
generation succeeded with 32 completed and checkpoint P2-44. Ruff checks
and formatting passed (exit 0).

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
& C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_social_server.py tests/backend/unit/test_progress_snapshot.py
& C:/Users/admin/FinCopilot/.venv/Scripts/ruff.exe check scripts/owned-google.py scripts/owned-facebook.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py scripts/identity-social-server.py tests/backend/unit/test_identity_social_server.py
& C:/Users/admin/FinCopilot/.venv/Scripts/ruff.exe format --check scripts/owned-google.py scripts/owned-facebook.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py scripts/identity-social-server.py tests/backend/unit/test_identity_social_server.py
```

MR-13 is partial. Rerun TR-12, TR-15, TR-20, TR-22 and MR-15 with
the real isolated issuer, BFF, browser, enrollment and storage checks.
Verify cancellation, explicit linking, repeat sign-in, safe recovery,
revocation, method binding and tenant isolation. No L1 completion,
phase acceptance or hosted evidence is claimed. SOCIAL-FACEBOOK-L2
stays in Phase 3. Direct Plaid and load testing remain deferred.

## ADR-034 approval and integration update, 2026-12-16

The maintainer approved [ADR-034](../../../decisions/ADR-034-isolated-social-brokers.md).
Baseline 93b9e353. Implementation af8aa940bfecc10a92b84e2d3e01a970e8e19649.
Status remains in_progress pending owned Linux evidence.

The private Facebook factory requires the owned realm, instance and client. It checks token activity, app, scope, expiry and matching profile subject. The browser covers partial permission, wrong app, mismatched profile, expiry, revocation and cancellation.

The shared broker keeps opaque IDs and pins the provider per run. The
[admission tests](../../../../tests/backend/unit/test_social_admission.py)
exercise the ASGI callback, signed credentials, one-time encrypted state,
contact and confirmation requirements and changed policy. Transport,
database and workspace operations use test doubles. The
[browser checks](../../../../apps/web/tests/broker-lifecycle.mjs)
and [verifier](../../../../scripts/verify-tenant-identity.py)
include a separate branded login, denial without signed local proof,
explicit join, database receipt and guarded teardown. No migration,
public method, hosted configuration, tenant authority or deployment changed.

Windows regression, exit 0. 657 passed, 30 skipped for POSIX file ownership,
permissions and locking. Counts are shared across P2-45 and P2-47.
Ruff check and formatting, Node syntax, ESLint, Prettier and git diff checks
passed. The Java sources and drivers compiled with Temurin 21.0.13.1+2
and Keycloak 26.8.2 distribution jars using the
[build recipe](../../../../infrastructure/keycloak-revocation/Dockerfile)
with Windows classpath separators. OwnedRevocationTest and PhoneChallengesTest
exited 0. Neither driver tests real social callbacks. Transient build files
filled the disk and were removed. The interrupted browser edit was recovered,
compared and linted again.

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
& C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_social_server.py tests/backend/unit/test_social_admission.py tests/backend/unit/test_settings.py tests/backend/unit/test_customer_enrollment_control.py tests/backend/unit/test_customer_enrollment_config.py tests/backend/unit/test_customer_enrollment_bridge.py tests/backend/unit/test_identity_contact_proof.py tests/backend/unit/test_session_cache_lifecycle.py -rs
node --check apps/web/tests/broker-lifecycle.mjs
```

SSH to the owned test VM timed out again. No deployment, browser E2E,
live PostgreSQL, Linux snapshot retry or real provider call in this pass.
Follow the [isolated verification runbook](../../../development/IDENTITY.md#isolated-social-login-checks-p2-45-and-p2-47)
and rerun Linux-only checks before closing the step. No waiver.

## Internal verification on 2026-12-16

Completed under the [step policy](../../STEP_ACCEPTANCE_POLICY.md), implementer_verified.
Tested source `90870f069f8e35aab46140eca02e7d52d7a12578`, branch codex/p2-25-plaid-integration.
Linux amd64, synthetic records, private provider transport, Keycloak 26.8.2,
Chromium, real gateway, BFF, PostgreSQL and Redis. The approved scope is
[ADR-034](../../../decisions/ADR-034-isolated-social-brokers.md).

```sh
export PATH=$HOME/.local/bin:$PATH PYTHONPATH=$PWD/apps/api/src:$PWD/packages/financial-domain/src
.venv/bin/python -u scripts/verify-tenant-identity.py --social-facebook
```

Exit 0, BROKER_VERIFIED, including issuer_storage_verified, method_denied and explicit_join.

- USR-02-AC1, R2-FACEBOOK-01. OAuth with S256 and app-scoped opaque IDs. Wrong app, inconsistent profile, expired and revoked tokens produced no session. Partial permission conferred no automatic link.
- USR-02-AC2, MR-13 and TR-12. Cancellation and equal email did not link.
  Wrong proof and conflicting links failed. A missing-email subject linked
  through explicit local proof. Competing links had exactly one winner.
  SQL verified both final associations and three local identities without
  inferred membership. Repeat login resolved to the same application user.
- USR-02-AC3. Old sessions were denied after linking and unlinking.
  Stale unlink and removal of the only working method failed. The local
  password still worked. Recovery channels remain those of [P2-42](P2-42_REPORT.md)
  and [P2-43](P2-43_REPORT.md).
- TR-20. No retained provider token in federated_identity. Service log checks
  and disposable resource cleanup passed. No browser traces or customer records.
- TR-22. Branded login rejected the linked identity without the required
  local proof. A password login with verified contact still had no membership
  before confirmation. The real join and SQL receipt showed one tenant_user.
- MR-15. [Settings](../../../../tests/backend/unit/test_settings.py),
  [issuer boundaries](../../../../tests/backend/unit/test_social_integration_boundaries.py)
  and [admission](../../../../tests/backend/unit/test_social_admission.py)
  cover fail-closed configuration, untrusted credentials, changed policy,
  missing local contact and separate consent.
- TR-15. [CI on 2d7c9bf3](https://github.com/glinko/FinCopilot/actions/runs/49854492230)
  differs from the tested source only in docs/operations/CI.md. The restricted
  database profile passed 881 and skipped 81. Four separate checks passed.
  The full PostgreSQL and worker profile passed 962, covering RLS, consent,
  cache, privacy/export and scoped staff access. Hosted identity and 57 browser
  tests passed, including stale-tab clearance. See [P2-41](P2-41_REPORT.md)
  for the TAA-01 positive and negative authority baseline. The two provider
  runs separately verified no automatic membership. Neither extends financial
  authority or changes the staff-read rules.

Shared results for both reports, counted once. CI quality passed 3,170 Python
and 626 frontend tests. Dependency checks passed. Overall CI failed on the
API image (77 High, zero Critical). No threshold change or release approval.
The initial [merge run](https://github.com/glinko/FinCopilot/actions/runs/49853142702)
failed before testing due to obsolete signed Debian package pins and backup
script formatting. Both were corrected. Only the test image gained fixture files.

Google on 5336f211 stopped at the upstream proof. The callback check now
requires a Keycloak error page for HTTP 502 and permits it only for explicit
invalid-identity cases. It retains state, response, no-link and no-session checks.
The two separate provider runs and the independent generic regression below
then exited 0 on Linux. All three disposable stacks were removed.
The combined Linux selection passed 733 tests and 12 subtests, including
the POSIX snapshot test unavailable on Windows. Node syntax, ESLint and
Prettier passed for broker-lifecycle.mjs.

```sh
.venv/bin/python -u scripts/verify-tenant-identity.py --broker-lifecycle
nice -n 15 .venv/bin/python -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_social_integration_boundaries.py tests/backend/unit/test_owned_google.py tests/backend/unit/test_owned_facebook.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_identity_social_server.py tests/backend/unit/test_social_admission.py tests/backend/unit/test_settings.py tests/backend/unit/test_customer_enrollment_control.py tests/backend/unit/test_customer_enrollment_config.py tests/backend/unit/test_customer_enrollment_bridge.py tests/backend/unit/test_identity_contact_proof.py tests/backend/unit/test_session_cache_lifecycle.py tests/repository/test_roadmap_publisher.py tests/backend/unit/test_progress_snapshot.py
```

R2-LEVEL-01. Only internal L0/L1 closes. SOCIAL-FACEBOOK-L2 remains in
Phase 3. TR-04/05/06/07/21 and TR-24 need separate hosted or release evidence.
No migration, shared login activation, hosted keys or phase approval.
Rollback consists of disposing of the owned stack and retaining default-off
configuration. Apple, direct Plaid and load testing remain separate.
